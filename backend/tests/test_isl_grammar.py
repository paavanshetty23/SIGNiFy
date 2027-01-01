"""Semantic, timing and integration contracts for the bounded ISL profile."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'models'))
from pipeline.isl_grammar import build_isl_plan
from animation.clause_motion import prepare_clause_sign
from signs.reference_signs import register_reference_candidates
from signs.sign_library import SignRegistry
from backend.app.main import app
from backend.app.blender_service import BlenderService, GrammarPlanBlocked
from backend.app.worker import VideoWorker
from backend.app.utils import get_result, get_job_status


class GrammarTests(unittest.TestCase):
    def test_explanation_preserves_reason_and_negation_without_flattening(self):
        text = 'You go home because you are not happy.'
        plan = build_isl_plan(text, [{'start': 1, 'end': 9, 'text': text}])
        link, = plan['discourse']['relations']
        self.assertEqual((link['kind'], link['from_clause'], link['to_clause']), ('reason', 0, 1))
        self.assertEqual(text[link['marker']['char_start']:link['marker']['char_end']], 'because')
        self.assertEqual(plan['clauses'][1]['source_text'], 'you are not happy.')
        self.assertEqual(plan['clauses'][1]['features']['polarity'], 'negative')
        self.assertIn('NEG', plan['clauses'][1]['missing_motions'])
        self.assertEqual(plan['discourse']['clock'], 'video_estimate')
        self.assertFalse(plan['can_render'])

    def test_only_supplied_speakers_create_turns(self):
        segments = [
            {'start': 1, 'end': 2, 'text': 'You go home', 'speaker': 'A'},
            {'start': 4, 'end': 5, 'text': 'You drink water', 'speaker': 'B'},
        ]
        plan = build_isl_plan('You go home You drink water', segments)
        self.assertEqual([c['speaker'] for c in plan['clauses']], ['A', 'B'])
        self.assertEqual([c['source_start'] for c in plan['clauses']], [1, 4])
        self.assertEqual(plan['discourse']['relations'][0]['kind'], 'speaker_change')
        self.assertFalse(plan['can_render'])
        for segment in segments:
            del segment['speaker']
        plan = build_isl_plan('You go home You drink water', segments)
        self.assertEqual(len(plan['clauses']), 1)
        self.assertEqual(plan['discourse']['relations'], [])

    def test_basic_roles_are_preserved_in_predicate_final_output(self):
        plan = build_isl_plan('You eat food.')
        self.assertEqual(plan['gloss'], 'YOU FOOD EAT')
        self.assertEqual([u['role'] for u in plan['units']], ['subject', 'object', 'predicate'])
        self.assertEqual(plan['missing_motions'], [])
        self.assertTrue(plan['can_render'])
        self.assertEqual([unit['word'] for unit in plan['units']], ['you', 'food', 'eat'])

    def test_bounded_renderable_examples(self):
        for text, gloss in [('You go home.', 'YOU HOME GO'), ('You come home.', 'YOU HOME COME'),
                            ('You are happy.', 'YOU HAPPY'), ('Food is good.', 'FOOD GOOD'),
                            ('Hello!', 'HELLO'), ('Thank you.', 'THANK YOU'),
                            ('Today you eat food.', 'TODAY YOU FOOD EAT'),
                            ('Tomorrow you drink water.', 'TOMORROW YOU WATER DRINK')]:
            with self.subTest(text=text):
                plan = build_isl_plan(text)
                self.assertTrue(plan['can_render'], plan['issues'])
                self.assertEqual(plan['gloss'], gloss)
                self.assertEqual(plan['signer_review'], 'pending')

    def test_time_adjunct_moves_without_losing_source_provenance(self):
        plan = build_isl_plan('You go home tomorrow.')
        self.assertEqual(plan['gloss'], 'TOMORROW YOU HOME GO')
        first = plan['units'][0]
        self.assertEqual(first['source_spans'][0]['original'], 'tomorrow')
        self.assertGreater(first['source_spans'][0]['source_start'], plan['units'][1]['source_spans'][0]['source_start'])
        self.assertLess(first['source_start'], plan['units'][1]['source_start'])
        self.assertTrue(plan['can_render'])
        self.assertEqual(first['word'], 'tomorrow')

    def test_clause_can_cross_transcription_segment_boundary(self):
        plan = build_isl_plan('You go home.', [{'start': 1, 'end': 2, 'text': 'You go'}, {'start': 3, 'end': 5, 'text': 'home.'}])
        self.assertEqual(len(plan['clauses']), 1)
        self.assertEqual(plan['gloss'], 'YOU HOME GO')
        self.assertEqual(plan['clauses'][0]['source_start'], 1)
        self.assertEqual(plan['clauses'][0]['source_end'], 5)
        intervals = [(u['source_start'], u['source_end']) for u in plan['units']]
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(intervals, intervals[1:])))

    def test_questions_have_clause_scope_and_do_not_borrow_asl_brows(self):
        plan = build_isl_plan('Are you happy?')
        self.assertTrue(plan['can_render'])
        self.assertEqual(plan['gloss'], 'YOU HAPPY')
        cue = plan['clauses'][0]['nonmanuals'][0]
        self.assertEqual((cue['kind'], cue['scope'], cue['head']), ('polar_question', 'clause', 'forward'))
        self.assertEqual(cue['eyebrows'], 'not_prescribed')
        self.assertTrue(all('polar_question' in u['nonmanuals'] for u in plan['units']))
        wh = build_isl_plan('Where do you go?')
        self.assertEqual(wh['gloss'], 'YOU GO PLACE G-WH')
        self.assertFalse(wh['can_render'])
        self.assertIn('G-WH', wh['missing_motions'])
        self.assertNotIn('what', [u['word'] for u in wh['units']])
        self.assertEqual(wh['clauses'][0]['nonmanuals'][0]['head'], 'backward')

    def test_negation_and_contractions_are_not_stopwords(self):
        for text in ["You don't like food.", 'You do not like food.']:
            plan = build_isl_plan(text)
            self.assertEqual(plan['gloss'], 'YOU FOOD LIKE NEG')
            self.assertFalse(plan['can_render'])
            self.assertIn('NEG', plan['missing_motions'])
            self.assertNotIn('no', [u['word'] for u in plan['units']])
            self.assertEqual(plan['clauses'][0]['features']['polarity'], 'negative')

    def test_nonmanual_cues_do_not_leak_into_next_sentence(self):
        plan = build_isl_plan('Are you happy? You go home.')
        self.assertTrue(plan['can_render'])
        self.assertTrue(plan['clauses'][0]['nonmanuals'])
        self.assertEqual(plan['clauses'][1]['nonmanuals'], [])
        self.assertTrue(all(not u['nonmanuals'] for u in plan['units'] if u['clause_id'] == 1))

    def test_past_aspect_modality_and_complex_clauses_are_not_silently_erased(self):
        examples = [('You were happy.', 'tense_context'), ('You are going home.', 'aspect_realization'),
                    ('Can you go home?', 'modality'), ('You go home and I eat food.', 'parse'),
                    ('You go home because you are sad.', 'discourse_realization'), ('You go water.', 'argument_type'),
                    ('You help friend.', 'verb_agreement'), ('Go home.', 'imperative_realization'),
                    ('The friend is happy.', 'reference_context'), ('They are happy.', 'spatial_reference')]
        examples += [('Please you go home.', 'politeness_construction'), ('You go home!', 'utterance_force')]
        for text, code in examples:
            with self.subTest(text=text):
                plan = build_isl_plan(text)
                self.assertFalse(plan['can_render'])
                self.assertIn(code, [i['code'] for i in plan['issues']])

    def test_no_partial_translation_for_unanalyzed_input(self):
        for text in ['hello goodbye food', 'You go home xyz.', 'You go home ₹100.', '你好', 'You go home; eat food.']:
            with self.subTest(text=text):
                plan = build_isl_plan(text)
                self.assertFalse(plan['can_render'])
                self.assertTrue(plan['issues'])
                self.assertTrue(any(c['unresolved_input'] for c in plan['clauses']))

    def test_temporal_comma_is_audited_not_arbitrarily_dropped(self):
        self.assertEqual(build_isl_plan('Tomorrow, you go home.')['gloss'], 'TOMORROW YOU HOME GO')
        self.assertFalse(build_isl_plan('Tomorrow, you, go, home.')['can_render'])

    def test_segment_validation(self):
        for segments in [[], [{'start': 0, 'end': float('nan'), 'text': 'You go home.'}],
                         [{'start': 2, 'end': 1, 'text': 'You go home.'}],
                         [{'start': 0, 'end': 3, 'text': 'You eat food.'}]]:
            with self.assertRaises(ValueError):
                build_isl_plan('You go home.', segments)

    def test_clause_cropping_preserves_dictionary_candidates_and_active_handshape(self):
        registry = SignRegistry()
        register_reference_candidates(registry)
        original = registry.lookup('home', 'isl')
        before = [(f.time, f.left_arm.wrist_target) for f in original.frames]
        cropped = prepare_clause_sign(original, True, True)
        self.assertEqual((cropped.frames[0].time, cropped.frames[-1].time), (0, 1))
        self.assertGreater(cropped.frames[0].left_arm.wrist_target[2], 1.3)
        self.assertGreater(cropped.frames[-1].right_arm.wrist_target[2], 1.3)
        self.assertEqual(before, [(f.time, f.left_arm.wrist_target) for f in original.frames])


class GrammarIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_plan_only_video_persists_timed_explanation_without_rendering(self):
        text = 'You go home. Then you drink water.'
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'STORAGE_DIR': directory}):
            core = AsyncMock(return_value={'transcript': text, 'segments': [
                {'start': 1, 'end': 3, 'text': 'You go home.'},
                {'start': 5, 'end': 8, 'text': 'Then you drink water.'},
            ]})
            with patch.object(VideoWorker, '_run_core_pipeline', core), patch.object(
                BlenderService, 'render_text_to_glb', new_callable=AsyncMock,
            ) as render:
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
                    upload = await client.post('/api/process-video', files={'file': ('review.mp4', b'fixture', 'video/mp4')})
                    self.assertEqual(upload.status_code, 200)
                    response = await client.get('/api/result/' + upload.json()['job_id'])
                    self.assertEqual(response.status_code, 200)
                    result = response.json()
                render.assert_not_awaited()
            self.assertEqual(result['transcript'], text)
            self.assertEqual(result['render_status'], 'plan_only')
            self.assertEqual(result['grammar_plan']['discourse']['relations'][0]['kind'], 'sequence')
            self.assertGreater(result['grammar_plan']['clauses'][1]['source_start'], 5)

    async def test_plan_endpoint_requires_no_key_or_blender(self):
        with patch('backend.app.stt_service.STTService.transcribe', new_callable=AsyncMock) as speech, patch('asyncio.create_subprocess_exec', new_callable=AsyncMock) as render:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
                result = await client.post('/api/plan-isl', json={'text': 'You go home.'})
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.json()['gloss'], 'YOU HOME GO')
                explanation = 'You go home because you are sad.'
                response = await client.post('/api/plan-isl', json={
                    'text': explanation, 'segments': [{'start': 2, 'end': 7, 'text': explanation}],
                })
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()['discourse']['relations'][0]['kind'], 'reason')
                self.assertEqual(response.json()['clauses'][0]['source_start'], 2)
                self.assertEqual((await client.post('/api/plan-isl', json={'text': '   '})).status_code, 400)
                self.assertEqual((await client.post('/api/plan-isl', json={'text': '.'})).status_code, 400)
                self.assertEqual((await client.post('/api/plan-isl', json={'text': 'hello', 'mode': 'invalid'})).status_code, 422)
            speech.assert_not_awaited()
            render.assert_not_awaited()

    async def test_blocked_sentence_returns_reviewable_plan_without_blender(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'STORAGE_DIR': directory}), patch('asyncio.create_subprocess_exec', new_callable=AsyncMock) as render:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
                response = await client.post('/api/preview-text', json={'text': 'You are not happy.'})
                job_id = response.json()['job_id']
                result = (await client.get('/api/result/'+job_id)).json()
                self.assertEqual(result['render_status'], 'plan_only')
                self.assertEqual(result['grammar_plan']['gloss'], 'YOU HAPPY NEG')
                self.assertNotIn('glb_url', result)
                self.assertEqual(get_job_status(job_id)['status'], 'done')
            render.assert_not_awaited()

    async def test_video_keeps_transcript_and_plan_when_resources_are_missing(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'STORAGE_DIR': directory}), patch('asyncio.create_subprocess_exec', new_callable=AsyncMock) as render:
            worker = VideoWorker()
            worker._run_core_pipeline = AsyncMock(return_value={'transcript': 'You are not happy.', 'segments': [{'start': 0, 'end': 3, 'text': 'You are not happy.'}]})
            await worker.process_video_glb('grammar-blocked')
            result = get_result('grammar-blocked')
            self.assertEqual(result['transcript'], 'You are not happy.')
            self.assertEqual(result['render_status'], 'plan_only')
            self.assertEqual(result['grammar_plan']['gloss'], 'YOU HAPPY NEG')
            render.assert_not_awaited()

    async def test_vocabulary_is_an_explicit_different_mode(self):
        service = BlenderService()
        self.assertFalse(service.plan_text('hello goodbye food')['can_render'])
        vocabulary = service.plan_text('hello goodbye food', mode='vocabulary')
        self.assertEqual([u['word'] for u in vocabulary['units']], ['hello', 'goodbye', 'food'])
        self.assertTrue(vocabulary['can_render'])

    def test_verified_senses_and_different_meaning_homographs(self):
        # Departing-from-place LEAVE is supported, while leave-of-absence is blocked.
        depart = build_isl_plan('We leave.')
        self.assertEqual(depart['gloss'], 'WE LEAVE')
        self.assertEqual(depart['missing_motions'], [])
        leave_of_absence = build_isl_plan('I take leave.')
        self.assertFalse(leave_of_absence['can_render'])
        self.assertIn('parse', [i['code'] for i in leave_of_absence['issues']])

        # Residing LIVE is supported, while broadcast "live program" is blocked.
        reside = build_isl_plan('I live in Delhi.')
        self.assertEqual(reside['gloss'], 'I DELHI LIVE')
        self.assertIn('DELHI', reside['missing_motions'])
        self.assertNotIn('LIVE', reside['missing_motions'])

    def test_my_possessor_follows_diarized_speaker_change(self):
        segments = [
            {'start': 0, 'end': 3, 'text': 'My husband leaves.', 'speaker': 'Speaker 1'},
            {'start': 4, 'end': 7, 'text': 'My children study.', 'speaker': 'Speaker 2'},
        ]
        plan = build_isl_plan('My husband leaves. My children study.', segments)
        my_refs = [r for r in plan['discourse']['context']['references'] if r['mention']['text'].lower() == 'my']
        self.assertEqual([r['speaker'] for r in my_refs], ['Speaker 1', 'Speaker 2'])
        self.assertEqual(plan['discourse']['relations'][0]['kind'], 'speaker_change')

    def test_all_afternoon_duration_is_preserved_in_complex_clause(self):
        plan = build_isl_plan("When my husband's home and we're playing, it's in whole afternoon.")
        duration_units = [u for u in plan['units'] if u['role'] == 'duration']
        self.assertEqual(len(duration_units), 1)
        self.assertEqual(duration_units[0]['gloss'], 'ALL AFTERNOON')
        self.assertIn('ALL AFTERNOON', plan['missing_motions'])

    def test_islrtc_introductory_dialogue_two_speakers_and_third_person(self):
        segments = [
            {'start': 0, 'end': 3, 'text': 'My name is Asha.', 'speaker': 'Speaker 1'},
            {'start': 3, 'end': 6, 'text': 'I am from Delhi.', 'speaker': 'Speaker 1'},
            {'start': 6, 'end': 9, 'text': 'I live in Delhi.', 'speaker': 'Speaker 1'},
            {'start': 9, 'end': 12, 'text': 'I study.', 'speaker': 'Speaker 1'},
            {'start': 12, 'end': 15, 'text': 'Name Dev.', 'speaker': 'Speaker 2'},
            {'start': 15, 'end': 18, 'text': 'From Delhi.', 'speaker': 'Speaker 2'},
            {'start': 18, 'end': 21, 'text': 'Maya is a woman.', 'speaker': 'Speaker 2'},
            {'start': 21, 'end': 24, 'text': 'She is from Delhi.', 'speaker': 'Speaker 2'},
        ]
        text = ' '.join(s['text'] for s in segments)
        plan = build_isl_plan(text, segments)
        self.assertEqual(plan['clauses'][0]['gloss'], 'MY NAME ASHA')
        self.assertEqual(plan['clauses'][1]['gloss'], 'I DELHI FROM')
        self.assertEqual(plan['clauses'][2]['gloss'], 'I DELHI LIVE')
        self.assertEqual(plan['clauses'][3]['gloss'], 'I STUDY')
        self.assertEqual(plan['clauses'][4]['gloss'], 'NAME DEV')
        self.assertEqual(plan['clauses'][5]['gloss'], 'DELHI FROM')
        self.assertEqual(plan['clauses'][7]['gloss'], 'SHE DELHI FROM')
        she_ref = next(r for r in plan['discourse']['context']['references'] if r['mention']['text'].lower() == 'she')
        self.assertEqual(she_ref['status'], 'proposed')
        self.assertEqual(she_ref['candidates'][0]['members'], ['Maya'])
        self.assertTrue({'ASHA', 'DELHI', 'DEV'}.issubset(set(plan['missing_motions'])))
        self.assertFalse({'NAME', 'FROM', 'LIVE', 'STUDY', 'MY'}.intersection(set(plan['missing_motions'])))


if __name__ == '__main__':
    unittest.main()
