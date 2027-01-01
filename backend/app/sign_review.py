"""Review converted signs: list them, show video and motion, and save decisions."""
from datetime import date
import json
import os
from pathlib import Path
import re
import sys
import threading
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from .blender_service import BlenderService

router = APIRouter(prefix='/signs')
lock = threading.Lock()


class Review(BaseModel):
    decision: Literal['approve', 'fix', 'reject', 'clear']
    note: str = Field(default='', max_length=500)
    reviewer: str = Field(default='', max_length=80)
    signer: bool = False


def model_root() -> Path:
    root = BlenderService().model_root
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    return root


def project_file(*parts) -> Path:
    return model_root().parent.joinpath(*parts)


def read(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def motion(slug: str):
    path = model_root() / 'signs/motions/auto' / f'{slug}.json'
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', slug) or not path.exists():
        raise HTTPException(status_code=404, detail='Unknown sign')
    return read(path)


def clip_path(data):
    """Local research copy of the source video, when this computer has one."""
    name = data['source'].get('clip', '')
    folder = project_file('data', 'isl_references')
    if not re.fullmatch(r'[A-Za-z0-9 _-]+', name):
        return None
    return next((p for p in [folder / f'{name}.mp4', *sorted(folder.glob(f'batches/*/{name}.mp4'))] if p.is_file()), None)


@router.get('')
def list_signs():
    root = model_root()
    from signs.motion_files import decisions, requested_source, review_entry
    reviewed = decisions()
    built_in = {entry['word'] for entry in read(root / 'signs/isl_reference_library.json')['entries']}
    signs = []
    for path in sorted((root / 'signs/motions/auto').glob('*.json')):
        data = read(path)
        signs.append({
            **review_entry(data, path.stem, built_in, reviewed),
            'has_video': clip_path(data) is not None, 'has_motion': project_file('data', 'auto-motion', 'export', f'{path.stem}.motion.json').is_file(),
            'review': reviewed.get(data['word']),
        })
    return {'signs': signs, 'switched_on': requested_source() == 'auto'}


@router.get('/{slug}/video')
def video(slug: str, request: Request):
    path = clip_path(motion(slug))
    if not path:
        raise HTTPException(status_code=404, detail='This video is not on this computer')
    # Browsers can only seek when the server answers byte ranges. Clips are a few MB at most.
    content = path.read_bytes()
    size, headers = len(content), {'Accept-Ranges': 'bytes'}
    wanted = re.fullmatch(r'bytes=(\d*)-(\d*)', request.headers.get('range', ''))
    if not wanted or not any(wanted.groups()):
        return Response(content, media_type='video/mp4', headers=headers)
    first, last = wanted.groups()
    start = int(first) if first else max(0, size - int(last))
    end = min(int(last), size - 1) if first and last else size - 1
    if start > end:
        return Response(status_code=416, headers={'Content-Range': f'bytes */{size}'})
    headers['Content-Range'] = f'bytes {start}-{end}/{size}'
    return Response(content[start:end + 1], status_code=206, media_type='video/mp4', headers=headers)


@router.get('/{slug}/motion')
def avatar_motion(slug: str):
    motion(slug)
    path = project_file('data', 'auto-motion', 'export', f'{slug}.motion.json')
    if not path.is_file():
        raise HTTPException(status_code=404, detail='Run tools/export_motion.py to create this motion')
    return FileResponse(path, media_type='application/json')


@router.get('/{slug}/timeline')
def timeline(slug: str):
    motion(slug)
    path = project_file('data', 'auto-motion', 'export', f'{slug}.metadata.json')
    if not path.is_file():
        raise HTTPException(status_code=404, detail='Run tools/export_motion.py to create this motion')
    return read(path)['timeline']


@router.post('/{slug}/review')
def save_review(slug: str, body: Review):
    word = motion(slug)['word']
    from signs.motion_files import DECISIONS
    with lock:
        saved = read(DECISIONS) if DECISIONS.exists() else {'schema_version': 1, 'signs': {}}
        if body.decision == 'clear':
            saved['signs'].pop(word, None)
        else:
            saved['signs'][word] = {**body.model_dump(), 'date': date.today().isoformat()}
        saved['signs'] = dict(sorted(saved['signs'].items()))
        draft = DECISIONS.with_suffix('.tmp')
        draft.write_text(json.dumps(saved, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        os.replace(draft, DECISIONS)
    return saved['signs'].get(word)
