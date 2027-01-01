"""Render the three-speaker signing-space fixture through the video worker."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.utils import get_result
from backend.app.worker import VideoWorker


async def review(ffmpeg):
    fixture = ROOT / 'backend/tests/fixtures/signing_space.json'
    segments = json.loads(fixture.read_text(encoding='utf-8'))
    output = ROOT / 'data/signing-space-review'
    output.mkdir(parents=True, exist_ok=True)
    os.environ['STORAGE_DIR'] = str(output)
    job = 'three-speaker-signing-space'
    video = output / f'{job}_upload.mp4'
    subtitles = output / 'dialogue.srt'
    subtitles.write_text(''.join(
        f'{i}\n00:00:{s["start"]:02d},000 --> 00:00:{s["end"]:02d},000\n{s["speaker"]}: {s["text"]}\n\n'
        for i, s in enumerate(segments, 1)), encoding='utf-8')
    subprocess.run([ffmpeg, '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'color=c=0x194454:s=800x450:r=30',
                    '-vf', 'subtitles=dialogue.srt', '-t', str(segments[-1]['end']), '-pix_fmt', 'yuv420p',
                    video.name], cwd=output, check=True)

    class FixtureWorker(VideoWorker):
        async def _run_core_pipeline(self, job_id, *, video_path, youtube_url):
            return {'job_id': job_id, 'video_source': {'type': 'upload', 'original_name': video_path.name},
                    'language': 'en', 'transcript': ' '.join(s['text'] for s in segments), 'segments': segments}

    await FixtureWorker().process_video_glb(job, video_path=video)
    result = get_result(job)
    assert result['render_status'] == 'sentence_preview', result.get('render_error', result['render_status'])
    timeline = result['animation']['timeline']
    points = [unit for unit in timeline if unit.get('signing_target')]
    assert [unit['word'] for unit in points] == ['they', 'he', 'she', 'we', 'they', 'we']
    assert [unit['word'] for unit in timeline] == (
        [word for pronoun in ('they', 'he', 'she', 'we') for word in (pronoun, 'water', 'drink')]
        + [word for pronoun in ('they', 'we') for word in (pronoun, 'home', 'go')])
    assert all(unit['grammar_clause_id'] is not None for unit in timeline)
    print(f'{job}: rendered six full sentences with {len(points)} synchronized reference motions in {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    asyncio.run(review(parser.parse_args().ffmpeg))
