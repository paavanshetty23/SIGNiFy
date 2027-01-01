"""Background worker for processing video/audio and optional GLB rendering."""
import logging
import asyncio
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

from .stt_service import STTService
from .extract_service import ExtractService
from .utils import save_job_status, save_result, get_storage_dir
from .blender_service import BlenderService, GrammarPlanBlocked
from .speaker_detection import attach_speakers, detect_speakers, short_utterances, uncovered_overlaps

logger = logging.getLogger(__name__)


class VideoWorker:
    """Background worker for video processing pipeline."""
    
    def __init__(self):
        self.stt_service = STTService()
        self.extract_service = ExtractService()
        self.blender_service = BlenderService()
    
    async def process_video(
        self,
        job_id: str,
        video_path: Path = None,
        youtube_url: str = None
    ):
        """
        Main processing pipeline:
        1. Extract/download audio
        2. Normalize audio
        3. Transcribe with GROQ Whisper
        4. Clean transcript
        5. Extract key units
        6. Save result JSON
        """
        try:
            result = await self._run_core_pipeline(job_id, video_path=video_path, youtube_url=youtube_url)
            try:
                segments = result['segments']
                if not segments:
                    raise ValueError('The transcription did not provide timestamps.')
                if (result.get('language') or 'en').lower() not in {'en', 'english'}:
                    raise ValueError('The current ISL planner expects an English transcript.')
                result['grammar_plan'] = self.blender_service.plan_text(result['transcript'], segments)
                result['render_status'] = 'plan_only'
            except (ValueError, KeyError, TypeError) as error:
                result.update(render_status='plan_unavailable', planning_error=str(error))
            save_result(job_id, result)
            save_job_status(job_id, "done", "completed", "Processing complete")
            logger.info("Job %s completed successfully", job_id)
        except Exception as e:
            logger.error("Job %s failed: %s", job_id, e, exc_info=True)
            save_job_status(job_id, "error", "failed", f"Error: {str(e)}")

    async def process_video_glb(
        self,
        job_id: str,
        video_path: Path = None,
        youtube_url: str = None,
    ):
        """Extended pipeline that produces transcript JSON and rendered GLB."""
        try:
            result = await self._run_core_pipeline(job_id, video_path=video_path, youtube_url=youtube_url)

            sign_language = "isl"
            result["sign_language"] = sign_language
            result["render_status"] = "pending"
            save_result(job_id, result)
            save_job_status(job_id, "processing", "rendering_model", "Rendering GLB model...")
            glb_path = await self.blender_service.render_text_to_glb(
                job_id=job_id,
                text=result["transcript"],
                language=sign_language,
                segments=result["segments"],
                allow_reference_preview=True,
            )

            import json
            animation = json.loads(glb_path.with_suffix(".metadata.json").read_text(encoding="utf-8"))
            result["sign_language"] = sign_language
            result["glb_file"] = glb_path.name
            result["glb_url"] = f"/api/download-glb/{job_id}"
            reference_plan = animation.pop('reference_plan', None)
            result["render_status"] = animation.get('preview_scope', 'reference_preview') if reference_plan else "completed"
            if reference_plan:
                result['grammar_plan'] = reference_plan
            result["animation"] = animation

            save_result(job_id, result)
            save_job_status(job_id, "done", "completed", "Processing and GLB rendering complete")
            logger.info("GLB job %s completed successfully", job_id)
        except GrammarPlanBlocked as error:
            result.update(render_status='plan_only', grammar_plan=error.plan)
            save_result(job_id, result)
            save_job_status(job_id, 'done', 'plan_ready', 'Transcript and grammar plan ready; sentence animation needs resources or review')
        except Exception as e:
            logger.error("GLB job %s failed: %s", job_id, e, exc_info=True)
            if "result" in locals():
                result["render_status"] = "failed"
                result["render_error"] = str(e)
                save_result(job_id, result)
                save_job_status(job_id, "done", "completed", "Transcript ready; avatar rendering failed")
            else:
                save_job_status(job_id, "error", "failed", f"Error: {str(e)}")

    async def _run_core_pipeline(
        self,
        job_id: str,
        video_path: Path = None,
        youtube_url: str = None,
    ) -> Dict[str, Any]:
        """Shared STT + extraction pipeline used by both job types."""
        storage_dir = get_storage_dir()

        if youtube_url:
            source_type = "youtube"
            original_name = youtube_url
            save_job_status(job_id, "processing", "downloading", "Downloading from YouTube...")
            audio_path = await self._download_youtube_audio(job_id, youtube_url, storage_dir)
        else:
            source_type = "upload"
            original_name = video_path.name
            audio_path = video_path

        save_job_status(job_id, "processing", "extracting_audio", "Extracting audio...")
        normalized_audio = await self._normalize_audio(audio_path, storage_dir, job_id)

        save_job_status(job_id, "processing", "transcribing", "Transcribing audio...")
        transcript_result = await self.stt_service.transcribe(normalized_audio)
        cleaned_transcript = " ".join(transcript_result["text"].split())
        if not cleaned_transcript:
            raise RuntimeError("No speech was detected in this recording.")
        segments = transcript_result.get('segments', [])
        speaker_detection = {'status': 'demo_skipped', 'turns': []}
        if not transcript_result.get('is_demo'):
            save_job_status(job_id, "processing", "detecting_speakers", "Detecting speaker turns...")
            words = transcript_result.get('words', [])
            speaker_detection = await detect_speakers(normalized_audio, short_utterances(segments, words))
            if speaker_detection['turns']:
                segments = attach_speakers(segments, words, speaker_detection['turns'])
                speaker_detection['uncovered_overlaps'] = uncovered_overlaps(speaker_detection['turns'], segments)

        save_job_status(job_id, "processing", "extracting", "Extracting key phrases...")
        key_units = self.extract_service.extract_key_units(cleaned_transcript)

        return {
            "job_id": job_id,
            "video_source": {
                "type": source_type,
                "original_name": original_name,
            },
            "language": transcript_result.get("language", "en"),
            "transcript": cleaned_transcript,
            "is_demo": transcript_result.get("is_demo", False),
            "segments": segments,
            "speaker_detection": speaker_detection,
            "key_units": key_units,
            "generated_at": datetime.utcnow().isoformat(),
        }
    
    async def _download_youtube_audio(self, job_id: str, url: str, storage_dir: Path) -> Path:
        """Download audio from YouTube URL using yt-dlp."""
        output_path = storage_dir / f"{job_id}_youtube.mp4"
        
        cmd = [
            "yt-dlp",
            "-f", "bestaudio/best",
            "-o", str(output_path),
            url
        ]
        
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"yt-dlp failed: {stderr.decode()}")
            
            logger.info(f"Downloaded YouTube audio to {output_path}")
            return output_path
            
        except FileNotFoundError:
            raise Exception("yt-dlp not found. Please install it: pip install yt-dlp")
    
    async def _normalize_audio(self, input_path: Path, storage_dir: Path, job_id: str) -> Path:
        """Normalize audio to mono 16kHz WAV using ffmpeg."""
        output_path = storage_dir / f"{job_id}_normalized.wav"
        
        cmd = [
            os.getenv("FFMPEG_PATH", "ffmpeg"),
            "-i", str(input_path),
            "-ar", "16000",
            "-ac", "1",
            "-c:a", "pcm_s16le",
            "-y",
            str(output_path)
        ]
        
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"ffmpeg failed: {stderr.decode()}")
            
            logger.info(f"Normalized audio to {output_path}")
            return output_path
            
        except FileNotFoundError:
            raise Exception("ffmpeg not found. Please install ffmpeg.")
