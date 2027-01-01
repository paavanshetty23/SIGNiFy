"""Regression checks for honest results and partial pipeline failure recovery."""
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "models"))
from pipeline.demo_plan import build_demo_plan, DEMO_VOCABULARY
from backend.app.stt_service import STTService
from backend.app.worker import VideoWorker
from backend.app.utils import get_result, get_job_status
from backend.app.routes import save_upload, media_response
from fastapi import UploadFile, HTTPException, FastAPI, Request
import httpx


class DemoPlanTests(unittest.TestCase):
    def test_supported_phrases_and_unknown_words_preserve_timing(self):
        plan = build_demo_plan("Hello, thank you Ada.", [{"start": 1, "end": 5, "text": "Hello, thank you Ada."}])
        self.assertEqual([w["word"] for w in plan], ["hello", "thank you", "ada"])
        self.assertEqual([(w["source_start"], w["source_end"]) for w in plan], [(1, 2), (2, 4), (4, 5)])
        self.assertEqual([w["unsupported"] for w in plan], [False, False, True])

    def test_vocabulary_has_exact_isl_motions(self):
        from signs import get_registry
        from signs.reference_signs import register_reference_candidates
        registry = get_registry()
        register_reference_candidates(registry)
        for word in DEMO_VOCABULARY:
            sign = registry.lookup(word, "isl")
            self.assertEqual(sign.word, word)
            self.assertTrue(sign.frames)

    def test_rejects_missing_invalid_and_incomplete_timestamps(self):
        for segments in [[], [{"start": 2, "end": 1, "text": "hello"}], [{"start": 0, "end": float("nan"), "text": "hello"}], [{"start": 0, "end": 1, "text": "other"}]]:
            with self.subTest(segments=segments), self.assertRaises(ValueError):
                build_demo_plan("hello", segments)

    def test_non_latin_words_are_visible_and_unsupported(self):
        plan = build_demo_plan("Hello नमस्ते", [{"start": 0, "end": 2, "text": "Hello नमस्ते"}])
        self.assertTrue(plan[-1]["unsupported"])


class PipelineTests(unittest.IsolatedAsyncioTestCase):
    async def test_video_byte_ranges_allow_browser_seeking(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.mp4"
            path.write_bytes(b"0123456789")
            app = FastAPI()

            @app.get('/video')
            async def video(request: Request):
                return media_response(path, request, 'video/mp4')

            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
                for value, expected in [('bytes=2-5', b'2345'), ('bytes=7-', b'789'), ('bytes=-3', b'789')]:
                    response = await client.get('/video', headers={'Range': value})
                    self.assertEqual(response.status_code, 206)
                    self.assertEqual(response.content, expected)
                    self.assertEqual(response.headers['accept-ranges'], 'bytes')
                for value in ['bytes=10-', 'bytes=5-2', 'bytes=-0', 'bytes=bad']:
                    self.assertEqual((await client.get('/video', headers={'Range': value})).status_code, 416)

    async def test_api_failure_never_becomes_demo_data(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key", "STUB_MODE": "false"}):
            service = STTService()
        service._real_transcribe = AsyncMock(side_effect=RuntimeError("API unavailable"))
        with self.assertRaisesRegex(RuntimeError, "API unavailable"):
            await service.transcribe(Path("sample.wav"))

    async def test_stub_is_explicitly_marked(self):
        with patch.dict(os.environ, {"STUB_MODE": "true"}):
            service = STTService()
        self.assertTrue((await service.transcribe(Path("sample.wav")))["is_demo"])

    async def test_empty_real_transcript_is_an_error(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key", "STUB_MODE": "false"}):
            service = STTService()
        service._real_transcribe = AsyncMock(return_value={"text": " "})
        with self.assertRaisesRegex(RuntimeError, "No speech"):
            await service.transcribe(Path("sample.wav"))

    async def test_render_failure_keeps_real_transcript_downloadable(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"STORAGE_DIR": directory}):
            worker = VideoWorker()
            worker._run_core_pipeline = AsyncMock(return_value={"transcript": "Hello", "segments": [], "is_demo": False})
            worker.blender_service.render_text_to_glb = AsyncMock(side_effect=RuntimeError("Blender unavailable"))
            await worker.process_video_glb("test")
            self.assertEqual(get_result("test")["transcript"], "Hello")
            self.assertEqual(get_result("test")["render_status"], "failed")
            self.assertEqual(get_job_status("test")["status"], "done")

    async def test_transcription_failure_marks_job_failed(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"STORAGE_DIR": directory}):
            worker = VideoWorker()
            worker._run_core_pipeline = AsyncMock(side_effect=RuntimeError("No speech"))
            await worker.process_video_glb("test")
            self.assertIsNone(get_result("test"))
            self.assertEqual(get_job_status("test")["status"], "error")

    async def test_upload_rejects_empty_and_unsupported_files(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"STORAGE_DIR": directory}):
            for filename in ["sample.mp4", "sample.exe"]:
                with self.assertRaises(HTTPException):
                    await save_upload(UploadFile(filename=filename, file=io.BytesIO(b"")), "test")
            self.assertEqual(list(Path(directory).iterdir()), [])

    async def test_too_long_transcript_is_not_truncated(self):
        worker = VideoWorker()
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"STORAGE_DIR": directory}):
            with self.assertRaisesRegex(RuntimeError, "shorter clip"):
                await worker.blender_service.render_text_to_glb("test", "hello " * 500)


if __name__ == "__main__":
    unittest.main()
