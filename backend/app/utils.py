"""
Utility functions for the Signify backend.
"""
import os
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def write_json(path: Path, value):
    """Polling readers always see a complete JSON document."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2), encoding="utf-8")
    temporary.replace(path)


def get_storage_dir() -> Path:
    """Get the storage directory from environment or use default."""
    storage_path = Path(os.getenv("STORAGE_DIR", "./data"))
    storage_path.mkdir(parents=True, exist_ok=True)
    return storage_path


def save_job_status(job_id: str, status: str, step: str = "", message: str = ""):
    """Save job status to filesystem."""
    storage_dir = get_storage_dir()
    status_file = storage_dir / f"{job_id}.status"
    
    status_data = {
        "job_id": job_id,
        "status": status,
        "step": step,
        "message": message,
        "updated_at": datetime.utcnow().isoformat()
    }
    
    write_json(status_file, status_data)
    
    logger.info(f"Job {job_id} status updated: {status} - {step}")


def get_job_status(job_id: str) -> Dict[str, Any]:
    """Read job status from filesystem."""
    storage_dir = get_storage_dir()
    status_file = storage_dir / f"{job_id}.status"
    
    if not status_file.exists():
        return {
            "job_id": job_id,
            "status": "not_found",
            "message": "Job not found"
        }
    
    with open(status_file, "r") as f:
        return json.load(f)


def save_result(job_id: str, result_data: Dict[str, Any]):
    """Save final result JSON."""
    storage_dir = get_storage_dir()
    result_file = storage_dir / f"{job_id}.json"
    
    write_json(result_file, result_data)
    
    logger.info(f"Result saved for job {job_id}")


def get_result(job_id: str) -> Dict[str, Any] | None:
    """Read result JSON."""
    storage_dir = get_storage_dir()
    result_file = storage_dir / f"{job_id}.json"
    
    if not result_file.exists():
        return None
    
    with open(result_file, "r") as f:
        return json.load(f)


def clean_text(text: str) -> str:
    """Clean transcript text - remove filler words and basic normalization."""
    import re
    
    # Convert to lowercase
    text = text.lower()
    
    # Remove filler words
    fillers = [r'\buh\b', r'\bum\b', r'\buhmm\b', r'\blike\b(?= )', r'\byou know\b', r'\bI mean\b']
    for filler in fillers:
        text = re.sub(filler, '', text, flags=re.IGNORECASE)
    
    # Clean up multiple spaces
    text = re.sub(r'\s+', ' ', text)
    
    # Basic punctuation fixes
    text = text.strip()
    
    return text
