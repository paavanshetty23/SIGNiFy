"""Download a batch of ISLRTC dictionary clips from the public open-data mirror.

Run through tools/convert_next_400.cmd, or directly:
  .venv/Scripts/python.exe tools/fetch_dictionary_batch.py --name everyday-2 --count 400

ISLRTC published its dictionary on the Government of India open data portal:
https://www.data.gov.in/resource/indian-sign-language-dictionary-till-january-2024
The files come from a public copy of that release on Hugging Face. Each download is
checked against the copy's own SHA-256 and re-encoded to 720p H.264, which every browser
plays. Clips stay in the ignored data folder. Resumable: finished clips are skipped.
"""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

import imageio_ffmpeg

from fetch_sign_batch import ROOT, choose, slug

REPOSITORY = 'silentone0725/Indian_Sign_Language_Data.gov_Rencoded'
PORTAL = 'https://www.data.gov.in/resource/indian-sign-language-dictionary-till-january-2024'
LISTING = ROOT / 'data/sources/isl-dictionary-files.json'
FOLDERS = ['Numbers', *'ABCDEFGHIJKLMNOPQRSTUVWXYZ']
# A single sign is about 1 MB. Spoken explanations of the same word are far larger.
MAX_BYTES, MAX_SECONDS = 4_000_000, 20


def get(url, tries=4):
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'SIGNiFy-research/1.0'})
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read(), response.headers
        except urllib.error.HTTPError as error:
            # Only ask again when the server says it is busy, and wait as long as it asks.
            if error.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                raise
            wait = error.headers.get('Retry-After', '')
            time.sleep(min(int(wait), 300) if wait.isdigit() else 10 * 2 ** attempt)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries - 1:
                raise
            time.sleep(5 * 2 ** attempt)


def list_files():
    if LISTING.exists():
        return json.loads(LISTING.read_text(encoding='utf-8'))
    files = []
    for folder in FOLDERS:
        url = f'https://huggingface.co/api/datasets/{REPOSITORY}/tree/main/{folder}'
        while url:
            body, headers = get(url)
            files += [{'path': f['path'], 'size': f['size'], 'sha256': f.get('lfs', {}).get('oid')} for f in json.loads(body) if f['type'] == 'file' and f['path'].lower().endswith('.mp4')]
            following = re.search(r'<([^>]+)>;\s*rel="next"', headers.get('Link') or '')
            url = following.group(1) if following else None
        print(f'  listed {folder}: {len(files)} files so far', flush=True)
    LISTING.parent.mkdir(parents=True, exist_ok=True)
    LISTING.write_text(json.dumps(files), encoding='utf-8')
    return files


def key(title):
    """Compare titles by letters and digits only; 'Sign 1' is the same as no number."""
    return re.sub(r'[^a-z0-9]', '', re.sub(r'\(?\bsign\s*1\b\)?', '', title.lower().replace('_', ' ')))


def match(words, index, files):
    """One file per word: the title the YouTube dictionary lists, else a file named exactly so."""
    by_key = {}
    for file in files:
        if file['size'] <= MAX_BYTES:
            by_key.setdefault(key(Path(file['path']).stem), []).append(file)
    listed = {item['word']: item for item in choose(index, words, set())[0]}
    picked, missing, used = [], [], set()
    for word in dict.fromkeys(words):
        item = listed.get(word)
        names = ([key(item['title'])] if item else []) + [key(word)]
        found = next((min(by_key[n], key=lambda f: f['size']) for n in names if n in by_key), None)
        if not found or found['path'] in used:
            missing.append(word)
            continue
        used.add(found['path'])
        picked.append({'word': word, 'file': found, 'title': Path(found['path']).stem.replace('_', ' '),
                       'video_id': item['video_id'] if item and names[0] == key(Path(found['path']).stem) else None,
                       'variants_listed': item['variants_listed'] if item else 1})
    return picked, missing


def convert(source, target):
    """Re-encode to 720p H.264 without sound, and return the length in seconds."""
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    about = subprocess.run([ffmpeg, '-hide_banner', '-i', str(source)], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
    length = re.search(r'Duration: (\d+):(\d+):([\d.]+)', about)
    if not length:
        raise ValueError('not a readable video; skipped')
    seconds = int(length[1]) * 3600 + int(length[2]) * 60 + float(length[3])
    if seconds > MAX_SECONDS:
        raise ValueError(f'{seconds:.0f} s long, so probably an explanation; skipped')
    result = subprocess.run([ffmpeg, '-y', '-loglevel', 'error', '-i', str(source), '-an', '-vf', "scale=-2:'min(720,ih)',format=yuv420p", '-c:v', 'libx264',
                             '-preset', 'fast', '-crf', '20', '-movflags', '+faststart', str(target)], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if result.returncode:
        raise ValueError('could not be converted; skipped')
    return round(seconds, 2)


def fetch(item, folder):
    path, record = folder / (slug(item['word']) + '.mp4'), folder / (slug(item['word']) + '.source.json')
    if path.exists() and record.exists():
        return path, json.loads(record.read_text(encoding='utf-8')), False
    url = f"https://huggingface.co/datasets/{REPOSITORY}/resolve/main/{urllib.parse.quote(item['file']['path'])}"
    body, _ = get(url)
    if item['file']['sha256'] and hashlib.sha256(body).hexdigest() != item['file']['sha256']:
        raise OSError('download was damaged')
    raw, part = path.with_suffix('.raw.mp4.tmp'), path.with_suffix('.part.mp4')
    raw.write_bytes(body)
    try:
        seconds = convert(raw, part)
        part.replace(path)
    finally:
        raw.unlink(missing_ok=True)
        part.unlink(missing_ok=True)
    details = {'title': item['title'], 'duration': seconds, 'video_id': item['video_id'], 'file_url': url, 'file_sha256': item['file']['sha256']}
    record.write_text(json.dumps(details), encoding='utf-8')
    return path, details, True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--name', required=True, help='reads models/signs/batches/NAME.txt')
    parser.add_argument('--count', type=int, default=400)
    parser.add_argument('--delay', type=float, default=.5, help='seconds between downloads')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    catalog = json.loads((ROOT / 'models/signs/isl_reference_library.json').read_text(encoding='utf-8'))
    batches = ROOT / 'models/signs/batches'
    have = {entry['word'] for entry in catalog['entries']}
    for path in batches.glob('*.json'):
        if path.stem != args.name:
            have |= {entry['word'] for entry in json.loads(path.read_text(encoding='utf-8'))['entries']}
    words = [line.strip() for line in (batches / f'{args.name}.txt').read_text(encoding='utf-8').splitlines() if line.strip() and not line.startswith('#')]
    words = [word for word in words if word not in have]
    print('Listing the dictionary files', flush=True)
    picked, missing = match(words, json.loads((ROOT / 'data/sources/ai4bharat-index.json').read_text(encoding='utf-8')), list_files())
    target = min(args.count, len(picked))
    print(f'{target} clips wanted, {len(picked) - target} spare words' + (f"; no short clip for: {', '.join(missing)}" if missing else ''), flush=True)
    if args.dry_run:
        for item in picked:
            print(f"  {item['word']}: {item['title']} ({item['file']['size'] // 1000} kB)")
        return
    folder = ROOT / 'data/isl_references/batches' / args.name
    folder.mkdir(parents=True, exist_ok=True)
    entries, failures, streak = [], [], 0
    for item in picked:
        if len(entries) >= target:
            break
        label = f"[{len(entries) + 1}/{target}] {item['word']}"
        try:
            path, details, downloaded = fetch(item, folder)
        except Exception as error:  # One bad clip must not stop the batch.
            failures.append({'word': item['word'], 'error': str(error)})
            streak = 0 if isinstance(error, ValueError) else streak + 1
            print(f'{label}: {error}', flush=True)
            if streak >= 5:
                print('Five downloads failed in a row, so stopping. Run this again later to continue.')
                break
            continue
        streak = 0
        reference = {'publisher': 'Indian Sign Language Research and Training Centre', 'publisher_url': 'https://www.youtube.com/@ISLRTC', 'title': details['title'],
                     'url': f"https://www.youtube.com/watch?v={details['video_id']}" if details.get('video_id') else details['file_url'],
                     'metadata_checked_on': date.today().isoformat(), 'local_research_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        if details.get('video_id'):
            reference['video_id'] = details['video_id']
        if details.get('file_url'):
            reference.update(open_data_release=PORTAL, file_url=details['file_url'], file_sha256=details['file_sha256'])
        entries.append({'id': f"islrtc-{slug(item['word'])}-auto", 'word': item['word'], 'variants_listed': item['variants_listed'], 'reference': reference, 'signer_review': 'pending'})
        print(f"{label}: {'downloaded' if downloaded else 'already here'}", flush=True)
        if downloaded:
            time.sleep(args.delay)
    manifest = batches / f'{args.name}.json'
    manifest.write_text(json.dumps({'schema_version': 1, 'name': args.name, 'usage': catalog['usage'], 'attribution': catalog['attribution'],
                                    'entries': entries, 'failures': failures}, indent=1, ensure_ascii=False), encoding='utf-8')
    print(f'{len(entries)} clips ready, {len(failures)} skipped or failed. Sources recorded in {manifest}')
    raise SystemExit(0 if entries else 1)


if __name__ == '__main__':
    main()
