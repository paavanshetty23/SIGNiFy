"""Run a real video through the worker with local Whisper for repeatable QA.

Run from the repository root in the backend Python environment.
Pass a video path and a local faster-whisper model directory. No speaker labels
are supplied. The generated review job and media stay under ignored data/.
"""
import argparse
import asyncio
import json
import os
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def transcribe_local(audio, model_dir):
    from faster_whisper import WhisperModel
    model = WhisperModel(str(model_dir), device='cpu', compute_type='int8', cpu_threads=4)
    segments, _ = model.transcribe(str(audio), language='en', word_timestamps=True, beam_size=3)
    segments = list(segments)
    return {
        'text': ' '.join(s.text.strip() for s in segments),
        'segments': [{'start': s.start, 'end': s.end, 'text': s.text} for s in segments],
        'words': [{'word': w.word, 'start': w.start, 'end': w.end} for s in segments for w in s.words or []],
        'language': 'en',
    }


async def review(video, model_dir, ffmpeg, model_python, job, asr_cache=None, render=False):
    from backend.app.worker import VideoWorker
    from backend.app.utils import get_result

    output = ROOT / 'data/speaker-review'
    output.mkdir(parents=True, exist_ok=True)
    os.environ['STORAGE_DIR'] = str(output)
    os.environ['FFMPEG_PATH'] = ffmpeg
    os.environ['SPEAKER_PYTHON'] = model_python
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', job):
        raise ValueError('Use a simple job identifier')
    upload = output / (job + '_upload.mp4')
    shutil.copyfile(video, upload)
    async def transcribe(audio):
        if asr_cache and asr_cache.is_file():
            return json.loads(asr_cache.read_text(encoding='utf-8-sig'))
        process = await asyncio.create_subprocess_exec(
            model_python, str(Path(__file__).resolve()), str(audio), str(model_dir), '--transcribe-audio',
            stdout=asyncio.subprocess.PIPE,
        )
        stdout, _ = await process.communicate()
        if process.returncode:
            raise RuntimeError('Offline test transcription failed')
        result = json.loads(stdout)
        if asr_cache:
            asr_cache.write_bytes(stdout)
        return result

    worker = VideoWorker()
    worker.stt_service.transcribe = transcribe
    await (worker.process_video_glb if render else worker.process_video)(job, video_path=upload)
    result = get_result(job)
    if not result or result.get('speaker_detection', {}).get('status') != 'detected' or not result.get('grammar_plan'):
        raise RuntimeError('Expected detected turns and an aligned grammar plan')
    print(f'{job}: {len(result["speaker_detection"]["turns"])} turns, '
          f'{len(result["grammar_plan"]["clauses"])} clauses')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('video', type=Path)
    parser.add_argument('whisper_model', type=Path)
    parser.add_argument('--ffmpeg', default=os.getenv('FFMPEG_PATH', 'ffmpeg'))
    parser.add_argument('--model-python', default=str(ROOT / '.tools/motion-env/Scripts/python.exe'))
    parser.add_argument('--job', default='speaker-conversation')
    parser.add_argument('--asr-cache', type=Path, help='Reuse machine transcription for the same video during QA')
    parser.add_argument('--render', action='store_true', help='Exercise Video Studio avatar rendering as well as planning')
    parser.add_argument('--transcribe-audio', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.transcribe_audio:
        print(json.dumps(transcribe_local(args.video, args.whisper_model)))
    else:
        asyncio.run(review(args.video, args.whisper_model, args.ffmpeg, args.model_python, args.job, args.asr_cache, args.render))
