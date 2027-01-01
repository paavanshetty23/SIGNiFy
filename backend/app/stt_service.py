"""
Speech-to-Text service using GROQ Whisper Large V3 Turbo.
"""
import os
import logging
from pathlib import Path
from typing import Dict, Any, List
import httpx

logger = logging.getLogger(__name__)


class STTService:
    """Service for transcribing audio using GROQ Whisper API."""
    
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY")
        self.base_url = os.getenv("GROQ_API_BASE_URL", "https://api.groq.com/openai/v1")
        self.stub_mode = os.getenv("STUB_MODE", "false").lower() == "true"
        
        if not self.api_key and not self.stub_mode:
            logger.warning("GROQ_API_KEY not set. Set STUB_MODE=true for testing.")
    
    async def transcribe(self, audio_path: Path) -> Dict[str, Any]:
        """
        Transcribe audio file using GROQ Whisper API.
        
        Returns:
            {
                "text": "Full transcript...",
                "segments": [
                    {"start": 0.0, "end": 3.2, "text": "Hello everyone"},
                    ...
                ],
                "language": "en"
            }
        """
        if self.stub_mode:
            return self._stub_transcribe(audio_path)
        
        if not self.api_key or self.api_key == "your_groq_api_key_here":
            raise RuntimeError("Set GROQ_API_KEY for real transcription, or explicitly enable STUB_MODE for demo data.")
        result = await self._real_transcribe(audio_path)
        if not result["text"].strip():
            raise RuntimeError("No speech was detected in this recording.")
        result["is_demo"] = False
        return result
    
    async def _real_transcribe(self, audio_path: Path) -> Dict[str, Any]:
        """Call real GROQ API for transcription."""
        url = f"{self.base_url}/audio/transcriptions"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        
        with open(audio_path, "rb") as audio_file:
            files = {
                "file": (audio_path.name, audio_file, "audio/wav")
            }
            data = {
                "model": "whisper-large-v3-turbo",
                "response_format": "verbose_json",
                "temperature": 0.0,
                "timestamp_granularities[]": ["segment", "word"],
            }
            
            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.post(url, headers=headers, files=files, data=data)
                response.raise_for_status()
                result = response.json()
        
        # Transform GROQ response to our format
        segments = []
        if "segments" in result:
            segments = [
                {
                    "start": seg.get("start", 0.0),
                    "end": seg.get("end", 0.0),
                    "text": seg.get("text", "")
                }
                for seg in result["segments"]
            ]
        
        return {
            "text": result.get("text", ""),
            "segments": segments,
            "words": result.get("words", []),
            "language": result.get("language", "en")
        }
    
    def _stub_transcribe(self, audio_path: Path) -> Dict[str, Any]:
        """Stub implementation for testing without API key."""
        logger.info(f"Using stub transcription for {audio_path.name}")
        
        # Return a plausible mock transcript
        mock_text = (
            "Hello friend. Please help. Water and food. Thank you. Goodbye."
        )
        
        # Create mock segments
        words = mock_text.split()
        segments = []
        time_per_word = 0.5
        
        current_time = 0.0
        for i in range(0, len(words), 5):
            chunk = " ".join(words[i:i+5])
            duration = len(words[i:i+5]) * time_per_word
            segments.append({
                "start": round(current_time, 2),
                "end": round(current_time + duration, 2),
                "text": chunk
            })
            current_time += duration
        
        return {
            "text": mock_text,
            "is_demo": True,
            "segments": segments,
            "language": "en"
        }
