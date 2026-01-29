"""
Background worker for processing video/audio.
"""
import logging
import subprocess
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Dict, Any
import uuid

from .stt_service import STTService
from .extract_service import ExtractService
from .utils import save_job_status, save_result, get_storage_dir, clean_text

logger = logging.getLogger(__name__)


class VideoWorker:
    """Background worker for video processing pipeline."""
    
    def __init__(self):
        self.stt_service = STTService()
        self.extract_service = ExtractService()
    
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
            storage_dir = get_storage_dir()
            
            # Determine source
            if youtube_url:
                source_type = "youtube"
                original_name = youtube_url
                save_job_status(job_id, "processing", "downloading", "Downloading from YouTube...")
                audio_path = await self._download_youtube_audio(job_id, youtube_url, storage_dir)
            else:
                source_type = "upload"
                original_name = video_path.name
                audio_path = video_path
            
            # Extract and normalize audio
            save_job_status(job_id, "processing", "extracting_audio", "Extracting audio...")
            normalized_audio = await self._normalize_audio(audio_path, storage_dir, job_id)
            
            # Transcribe
            save_job_status(job_id, "processing", "transcribing", "Transcribing audio...")
            transcript_result = await self.stt_service.transcribe(normalized_audio)
            
            # Clean transcript
            cleaned_transcript = clean_text(transcript_result["text"])
            
            # Extract key units
            save_job_status(job_id, "processing", "extracting", "Extracting key phrases...")
            key_units = self.extract_service.extract_key_units(cleaned_transcript)
            
            # Build final result
            result = {
                "job_id": job_id,
                "video_source": {
                    "type": source_type,
                    "original_name": original_name
                },
                "language": transcript_result.get("language", "en"),
                "transcript": cleaned_transcript,
                "segments": transcript_result.get("segments", []),
                "key_units": key_units,
                "generated_at": datetime.utcnow().isoformat()
            }
            
            # Save result
            save_result(job_id, result)
            save_job_status(job_id, "done", "completed", "Processing complete")
            
            logger.info(f"Job {job_id} completed successfully")
            
        except Exception as e:
            logger.error(f"Job {job_id} failed: {e}", exc_info=True)
            save_job_status(job_id, "error", "failed", f"Error: {str(e)}")
    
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
            "ffmpeg",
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
