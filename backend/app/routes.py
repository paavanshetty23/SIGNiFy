"""
API routes for Signify backend.
"""
import logging
import uuid
import re
from pathlib import Path
from typing import Optional, Literal

from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException, Form, Request
from fastapi.responses import JSONResponse, FileResponse, PlainTextResponse, StreamingResponse, Response
from pydantic import BaseModel, Field

from .worker import VideoWorker
from .utils import get_storage_dir, get_job_status, get_result

logger = logging.getLogger(__name__)
router = APIRouter()


class YouTubeRequest(BaseModel):
    youtube_url: str


class TextPreviewRequest(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    mode: Literal['grammar', 'vocabulary'] = 'grammar'
    tone: Literal['auto', 'neutral', 'happy', 'playful', 'sad', 'angry', 'worried', 'surprised'] = 'auto'


class TranscriptSegment(BaseModel):
    start: float
    end: float
    text: str = Field(max_length=12000)
    speaker: str | None = Field(default=None, max_length=120)


class TranscriptPlanRequest(BaseModel):
    text: str = Field(min_length=1, max_length=12000)
    mode: Literal['grammar', 'vocabulary'] = 'grammar'
    segments: list[TranscriptSegment] | None = Field(default=None, max_length=400)


@router.post('/plan-isl')
async def plan_isl(body: TranscriptPlanRequest):
    from .blender_service import BlenderService
    text = ' '.join(body.text.split())
    if not text:
        raise HTTPException(status_code=400, detail='Enter a sentence or isolated sign')
    try:
        segments = [segment.model_dump() for segment in body.segments] if body.segments is not None else None
        return BlenderService().plan_text(text, segments=segments, mode=body.mode)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/isl-library")
async def isl_library():
    import json
    from .blender_service import BlenderService
    return json.loads((BlenderService().model_root / "signs/isl_reference_library.json").read_text(encoding="utf-8"))


@router.post("/preview-text")
async def preview_text(body: TextPreviewRequest, background_tasks: BackgroundTasks):
    text = " ".join(body.text.split())
    if not text:
        raise HTTPException(status_code=400, detail="Enter a sign or short phrase")
    job_id = str(uuid.uuid4())
    from .utils import save_job_status
    save_job_status(job_id, "processing", "rendering_model", "Building reference-based preview")
    background_tasks.add_task(render_text_preview, job_id, text, body.mode, body.tone)
    return {"job_id": job_id}


async def render_text_preview(job_id: str, text: str, mode='grammar', tone='auto'):
    """Authoring preview never instantiates or calls a speech service."""
    import json
    from .blender_service import BlenderService, GrammarPlanBlocked
    from .utils import save_result, save_job_status
    try:
        path = await BlenderService().render_text_to_glb(job_id, text, segments=[{"start": 0, "end": max(1, len(text.split()) * 3), "text": text}], mode=mode, tone=None if tone == 'auto' else tone)
        animation = json.loads(path.with_suffix('.metadata.json').read_text(encoding='utf-8'))
        animation["timing"] = "authored_preview_not_speech_aligned"
        save_result(job_id, {"job_id": job_id, "text": text, "source_type": "text", "sign_language": "isl", "render_status": "completed", "glb_url": f"/api/preview-glb/{job_id}", "animation": animation})
        save_job_status(job_id, "done", "completed", "Reference preview ready")
    except GrammarPlanBlocked as error:
        save_result(job_id, {'job_id': job_id, 'text': text, 'source_type': 'text', 'sign_language': 'isl',
                             'render_status': 'plan_only', 'grammar_plan': error.plan})
        save_job_status(job_id, 'done', 'plan_ready', 'Grammar plan ready; animation needs resources or review')
    except Exception as error:
        logger.exception("Text preview %s failed", job_id)
        save_job_status(job_id, "error", "failed", str(error))


async def save_upload(file: UploadFile, job_id: str) -> Path:
    """Bound memory use and reject empty/oversized demo uploads."""
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".mp4", ".webm", ".mov", ".avi", ".mkv", ".mp3", ".wav", ".m4a"}:
        raise HTTPException(status_code=400, detail="Unsupported media format")
    path = get_storage_dir() / f"{job_id}_upload{suffix}"
    size = 0
    try:
        with path.open("wb") as output:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > 100 * 1024 * 1024:
                    raise HTTPException(status_code=413, detail="Demo upload limit is 100 MB")
                output.write(chunk)
        if not size:
            raise HTTPException(status_code=400, detail="The uploaded file is empty")
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path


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
        video_path = await save_upload(file, job_id)
        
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
        video_path = await save_upload(file, job_id)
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


@router.get('/preview-motion/{job_id}')
async def preview_motion(job_id: str):
    if not re.fullmatch(r'[A-Za-z0-9_-]+', job_id):
        raise HTTPException(status_code=400, detail='Invalid job ID')
    path = get_storage_dir() / f'{job_id}.motion.json'
    if not path.exists():
        raise HTTPException(status_code=404, detail='This preview has no motion profile. Build a fresh preview.')
    return FileResponse(path, media_type='application/json', headers={'Cache-Control': 'no-store'})
    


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
async def preview_video(job_id: str, request: Request):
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
    
    return media_response(video_file, request, media_type)


def media_response(path: Path, request: Request, media_type: str):
    """Single HTTP byte ranges enable seeking with older Starlette versions."""
    size = path.stat().st_size
    headers = {"Accept-Ranges": "bytes", "Cache-Control": "no-store"}
    range_header = request.headers.get("range")
    if not range_header:
        return FileResponse(path, media_type=media_type, headers=headers)
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header.strip())
    if not match or not any(match.groups()) or not size:
        return Response(status_code=416, headers={**headers, "Content-Range": f"bytes */{size}"})
    first, last = match.groups()
    if first:
        start, end = int(first), min(int(last), size - 1) if last else size - 1
    else:
        start, end = max(0, size - int(last)), size - 1
        if int(last) == 0:
            start = size
    if start >= size or start > end:
        return Response(status_code=416, headers={**headers, "Content-Range": f"bytes */{size}"})

    def chunks():
        with path.open("rb") as source:
            source.seek(start)
            remaining = end - start + 1
            while remaining:
                chunk = source.read(min(65536, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    return StreamingResponse(chunks(), status_code=206, media_type=media_type, headers={
        **headers, "Content-Range": f"bytes {start}-{end}/{size}", "Content-Length": str(end - start + 1),
    })


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
