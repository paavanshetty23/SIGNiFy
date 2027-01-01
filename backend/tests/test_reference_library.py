"""Provenance and no-STT contracts for the reference authoring workflow."""
import json
import os
from pathlib import Path
import sys
import tempfile
import math
import unittest
from unittest.mock import AsyncMock, patch

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'models'))
from pipeline.reference_catalog import load_catalog
from signs.reference_signs import register_reference_candidates
from signs.sign_library import SignRegistry
from animation.orientation import dot, quaternion
from animation.transitions import interpolate_arm_pose
from signs.sign_library import ArmPose
from backend.app.main import app


class ReferenceCatalogTests(unittest.TestCase):
    def test_full_clip_tracking_matches_sources_and_has_valid_estimates(self):
        path = Path(__file__).resolve().parents[2] / 'models/signs/isl_reference_tracks.json'
        tracks = json.loads(path.read_text(encoding='utf-8'))['entries']
        total_frames = 0
        for entry in load_catalog()['entries']:
            track = tracks[entry['word']]
            self.assertEqual(track['source_sha256'], entry['reference']['local_research_sha256'])
            self.assertEqual(len(track['frames']), track['quality']['source_frames'])
            total_frames += len(track['frames'])
            for frame in track['frames']:
                for side in ['right', 'left']:
                    sample = frame.get(side)
                    if sample is None:
                        continue
                    self.assertTrue(all(math.isfinite(v) for v in sample['xz']))
                    self.assertTrue(0 <= sample['weight'] <= 1)
                    self.assertTrue(all(0 <= bend <= 1.55 for bends in sample['curls'].values() for bend in bends))
        self.assertGreater(total_frames, 847)

    def test_single_handed_reference_does_not_raise_the_inactive_hand(self):
        registry = SignRegistry()
        register_reference_candidates(registry)
        for word in ['hello', 'goodbye', 'thank you', 'please', 'yes', 'no', 'water', 'food', 'good', 'bad', 'sad', 'come', 'go', 'you', 'what', 'eat', 'drink', 'today', 'tomorrow', 'yesterday', 'i', 'name', 'like', 'see', 'give', 'apple', 'mother', 'now', 'my', 'leave', 'all', 'afternoon', 'from', 'woman', 'man', 'girl', 'tonight', 'understand', 'stop', 'know', 'boy', 'father', 'hungry', 'thirsty', 'brother', 'sister', 'evening', 'morning', 'night', 'wait', 'because', 'child']:
            for frame in registry.lookup(word, 'isl').frames:
                self.assertEqual(frame.right_arm.wrist_target, (-.30, .08, .91))

    def test_authored_contact_keys_survive_reference_resampling(self):
        registry = SignRegistry()
        register_reference_candidates(registry)
        frames = registry.lookup('hello', 'isl').frames
        self.assertGreater(len(frames), 10)
        self.assertTrue({.30, .40}.issubset({frame.time for frame in frames}))
        self.assertTrue(all(frame.left_hand_pose is not None for frame in frames))

    def test_hand_frame_stays_rigid_during_opposite_direction_transition(self):
        # Independent axis lerps previously collapsed/rolled near this transition.
        first = ArmPose(finger_direction=(0, 0, -1), palm_normal=(-1, 0, 0))
        last = ArmPose(finger_direction=(0, .1, .99), palm_normal=(0, -1, 0))
        previous = None
        for i in range(101):
            pose = interpolate_arm_pose(first, last, i/100)
            self.assertAlmostEqual(dot(pose.finger_direction, pose.finger_direction), 1)
            self.assertAlmostEqual(dot(pose.palm_normal, pose.palm_normal), 1)
            self.assertAlmostEqual(dot(pose.finger_direction, pose.palm_normal), 0)
            rotation = quaternion(pose.finger_direction, pose.palm_normal)
            if previous:
                angle = 2 * math.acos(min(1, abs(dot(previous, rotation))))
                self.assertLess(angle, math.radians(2))
            previous = rotation

    def test_entries_have_traceable_original_sources(self):
        entries = load_catalog()['entries']
        words = {entry['word'] for entry in entries}
        self.assertEqual(len(words), len(entries))
        self.assertTrue({'eat', 'drink', 'today', 'tomorrow', 'bring'} <= words)
        for entry in entries:
            reference = entry['reference']
            if reference.get('format') == 'mp4':
                self.assertTrue(reference['url'].startswith(reference['publisher_url']))
                self.assertTrue(reference['url'].endswith('.mp4'))
            else:
                self.assertEqual(reference['publisher_url'], 'https://www.youtube.com/@ISLRTC')
                self.assertIn(reference['video_id'], reference['url'])
            self.assertEqual(len(reference['local_research_sha256']), 64)
            self.assertGreater(entry['motion_review']['reference_end_seconds'], entry['motion_review']['reference_start_seconds'])
            self.assertEqual(len(entry['motion_review']['sample_times_seconds']), 8)
            self.assertEqual(entry['animation']['signer_review'], 'pending')
            self.assertIsNone(entry['animation']['reviewer'])

    def test_candidates_are_unreviewed_and_have_complete_position_tracks(self):
        registry = SignRegistry()
        register_reference_candidates(registry)
        for entry in load_catalog()['entries']:
            sign = registry.lookup(entry['word'], 'isl')
            self.assertEqual(sign.review_status, 'unreviewed')
            self.assertEqual(sign.frames[0].time, 0)
            self.assertEqual(sign.frames[-1].time, 1)
            self.assertTrue(all(b.time > a.time for a, b in zip(sign.frames, sign.frames[1:])))
            self.assertTrue(all(frame.left_arm.wrist_target is not None and frame.right_arm.wrist_target is not None for frame in sign.frames))
            self.assertIn('source: ' + entry['reference']['url'], sign.notes)

    def test_hello_uses_single_hand_and_sorry_uses_two_hands(self):
        registry = SignRegistry()
        register_reference_candidates(registry)
        hello, sorry = registry.lookup('hello', 'isl'), registry.lookup('sorry', 'isl')
        self.assertFalse(hello.is_two_handed)
        self.assertTrue(sorry.is_two_handed)
        self.assertGreater(max(frame.left_arm.wrist_target[2] for frame in hello.frames), 1.45)
        self.assertTrue(any(frame.right_arm.wrist_target[2] > 1.40 for frame in sorry.frames))


class TextPreviewTests(unittest.IsolatedAsyncioTestCase):
    async def test_library_endpoint_returns_attribution_and_pending_review(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            response = await client.get('/api/isl-library')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(response.json()['entries']), len(load_catalog()['entries']))
            self.assertIn('Indian Sign Language Research', response.json()['attribution'])

    async def test_text_preview_never_calls_speech_service(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'STORAGE_DIR': directory, 'STUB_MODE': 'false', 'GROQ_API_KEY': ''}):
            path = Path(directory) / 'fixture.glb'
            path.write_bytes(b'glTF')
            path.with_suffix('.metadata.json').write_text(json.dumps({'duration_seconds': 3, 'references': []}))
            with patch('backend.app.blender_service.BlenderService.render_text_to_glb', new_callable=AsyncMock, return_value=path) as render, patch('backend.app.stt_service.STTService.transcribe', new_callable=AsyncMock) as speech:
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
                    response = await client.post('/api/preview-text', json={'text': 'hello'})
                    self.assertEqual(response.status_code, 200)
                    job_id = response.json()['job_id']
                    result = (await client.get('/api/result/' + job_id)).json()
                    self.assertEqual(result['source_type'], 'text')
                    self.assertEqual(result['text'], 'hello')
                    self.assertEqual(result['animation']['timing'], 'authored_preview_not_speech_aligned')
                    speech.assert_not_awaited()
                    render.assert_awaited_once()

    async def test_empty_and_oversized_text_is_rejected(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            self.assertEqual((await client.post('/api/preview-text', json={'text': ' '})).status_code, 400)
            self.assertEqual((await client.post('/api/preview-text', json={'text': 'a' * 301})).status_code, 422)
