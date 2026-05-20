"""
API routes for Signify backend.
"""
import logging
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException, Form
from fastapi.responses import JSONResponse, FileResponse, PlainTextResponse
from pydantic import BaseModel

from .worker import VideoWorker
from .utils import get_storage_dir, get_job_status, get_result

logger = logging.getLogger(__name__)
router = APIRouter()


class YouTubeRequest(BaseModel):
    youtube_url: str


@router.post("/process-video")
async def process_video(
    background_tasks: BackgroundTasks,
    file: Optional[UploadFile] = File(None),
    youtube_url: Optional[str] = Form(None)
):
    """
    Process a video file or YouTube URL.
    Returns a job_id for status polling.
    """
    # Check if youtube_url is provided as form field
    if not file and not youtube_url:
        raise HTTPException(status_code=400, detail="Either file or youtube_url must be provided")
    
    if file and youtube_url:
        raise HTTPException(status_code=400, detail="Provide either file or youtube_url, not both")
    
    # Generate job ID
    job_id = str(uuid.uuid4())
    storage_dir = get_storage_dir()
    
    # Handle file upload
    video_path = None
    if file:
        video_path = storage_dir / f"{job_id}_upload{Path(file.filename).suffix}"
        
        # Save uploaded file
        with open(video_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        logger.info(f"Uploaded file saved: {video_path}")
    
    # Start background processing
    worker = VideoWorker()
    background_tasks.add_task(
        worker.process_video,
        job_id=job_id,
        video_path=video_path,
        youtube_url=youtube_url
    )
    
    # Initialize job status
    from .utils import save_job_status
    save_job_status(job_id, "processing", "starting", "Job created")
    
    return JSONResponse(content={"job_id": job_id})


@router.post("/process-video-glb")
async def process_video_glb(
    background_tasks: BackgroundTasks,
    file: Optional[UploadFile] = File(None),
    youtube_url: Optional[str] = Form(None)
):
    """
    Process a video and generate transcript + GLB in one job.
    Returns a job_id for status polling.
    """
    if not file and not youtube_url:
        raise HTTPException(status_code=400, detail="Either file or youtube_url must be provided")

    if file and youtube_url:
        raise HTTPException(status_code=400, detail="Provide either file or youtube_url, not both")

    job_id = str(uuid.uuid4())
    storage_dir = get_storage_dir()

    video_path = None
    if file:
        video_path = storage_dir / f"{job_id}_upload{Path(file.filename).suffix}"
        with open(video_path, "wb") as f:
            content = await file.read()
            f.write(content)
        logger.info("Uploaded file saved for GLB job: %s", video_path)

    worker = VideoWorker()
    background_tasks.add_task(
        worker.process_video_glb,
        job_id=job_id,
        video_path=video_path,
        youtube_url=youtube_url,
    )

    from .utils import save_job_status
    save_job_status(job_id, "processing", "starting", "GLB job created")

    return JSONResponse(content={"job_id": job_id})


@router.get("/job-status/{job_id}")
async def job_status(job_id: str):
    """
    Get the status of a processing job.
    """
    status = get_job_status(job_id)
    return JSONResponse(content=status)


@router.get("/result/{job_id}")
async def get_result_endpoint(job_id: str):
    """
    Get the final result JSON for a completed job.
    """
    result = get_result(job_id)
    
    if result is None:
        raise HTTPException(status_code=404, detail="Result not found. Job may not be complete.")
    
    return JSONResponse(content=result)


@router.get("/download/{job_id}")
async def download_result(job_id: str):
    """
    Download the result JSON as a file.
    """
    storage_dir = get_storage_dir()
    result_file = storage_dir / f"{job_id}.json"
    
    if not result_file.exists():
        raise HTTPException(status_code=404, detail="Result file not found")
    
    return FileResponse(
        result_file,
        media_type="application/json",
        filename=f"signify_result_{job_id}.json"
    )


@router.get("/download-glb/{job_id}")
async def download_glb(job_id: str):
    """Download generated GLB file for a completed GLB job."""
    storage_dir = get_storage_dir()
    glb_file = storage_dir / f"{job_id}.glb"

    if not glb_file.exists():
        raise HTTPException(status_code=404, detail="GLB file not found")

    return FileResponse(
        glb_file,
        media_type="model/gltf-binary",
        filename=f"signify_result_{job_id}.glb",
    )


@router.get("/preview-glb/{job_id}")
async def preview_glb(job_id: str):
    """Stream generated GLB file for in-browser preview (no attachment header)."""
    storage_dir = get_storage_dir()
    glb_file = storage_dir / f"{job_id}.glb"

    if not glb_file.exists():
        raise HTTPException(status_code=404, detail="GLB file not found")

    return FileResponse(
        glb_file,
        media_type="model/gltf-binary",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )
    


@router.get("/download-transcript/{job_id}")
async def download_transcript(job_id: str):
    """Download transcript text for a completed job."""
    result = get_result(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Result not found")

    transcript = (result.get("transcript") or "").strip()
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript not found")

    return PlainTextResponse(
        transcript,
        media_type="text/plain",
        headers={
            "Content-Disposition": f'attachment; filename="signify_transcript_{job_id}.txt"'
        },
    )


@router.get("/preview-video/{job_id}")
async def preview_video(job_id: str):
    """Stream original uploaded video for in-browser preview."""
    storage_dir = get_storage_dir()
    
    # Get result to check source type
    result = get_result(job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Result not found")
    
    video_source = result.get("video_source", {})
    if video_source.get("type") != "upload":
        raise HTTPException(status_code=400, detail="Video preview is only available for uploaded videos")
    
    # Find the uploaded video file (it has pattern: {job_id}_upload{extension})
    storage_path = Path(storage_dir)
    video_files = list(storage_path.glob(f"{job_id}_upload*"))
    
    if not video_files:
        raise HTTPException(status_code=404, detail="Original video file not found")
    
    video_file = video_files[0]
    
    # Determine media type based on file extension
    ext = video_file.suffix.lower()
    media_type_map = {
        ".mp4": "video/mp4",
        ".webm": "video/webm",
        ".mov": "video/quicktime",
        ".avi": "video/x-msvideo",
        ".mkv": "video/x-matroska",
        ".flv": "video/x-flv",
        ".m3u8": "application/vnd.apple.mpegurl",
    }
    media_type = media_type_map.get(ext, "video/mp4")
    
    return FileResponse(
        video_file,
        media_type=media_type,
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
            "Expires": "0",
        },
    )


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
