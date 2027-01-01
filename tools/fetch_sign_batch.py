"""Download a batch of ISLRTC dictionary clips for local research.

Run through tools/convert_new_signs.ps1, or directly:
  .venv/Scripts/python.exe tools/fetch_sign_batch.py --count 100
  .venv/Scripts/python.exe tools/fetch_sign_batch.py --words mango,library --name my-words

Clips stay in the ignored data folder and are not redistributed. Every clip's
channel is checked against ISLRTC's before it is kept. ISLRTC allows research,
teaching and ISL technology use with acknowledgement, and no resale or profiteering:
https://islrtc.nic.in/faq/ (Q23). Resumable: finished clips are skipped.
"""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
CHANNEL = 'UC3AcGIlqVI4nJWCwHgHFXtg'
EVERYDAY = '''tea milk rice bread egg fish sugar salt plate bottle spoon table chair door window room kitchen bathroom
house office shop market bus train car road airport station ticket phone mobile television clock bank job work student
class college exam pen pencil paper bag shirt shoes son wife uncle aunt grandfather grandmother people police driver
farmer cook pain fever cough tired sick strong beautiful big new old hot cold clean easy difficult fast slow open close
sell pay walk run sit write learn teach speak listen ask answer think remember forget call wash wear cut travel win lose
laugh cry angry afraid week month year sunday monday sun tree flower dog cat cow red blue green yellow black white where
who why how please more many same different right wrong make'''.split()


def slug(word):
    return '-'.join(word.lower().split())


def names(title):
    """Words a dictionary title stands for, without variant markers."""
    text = re.sub(r'\([^)]*\)|\b(sign|explanation)\s*\d*(\s+\d+)?\b', '', title.lower())
    return [part.strip() for part in text.split(',') if part.strip()]


def choose(index, words, have):
    """Pick one ISLRTC video per word: its own entry first, then the lowest sign number."""
    options = {}
    for row in index:
        if row['Source'] != 'ISLRTC' or 'explanation' in row['Title'].lower():
            continue
        found = re.search(r'(?:v=|embed/|youtu\.be/)([\w-]{11})', row['URL'])
        if not found:
            continue
        # Number titles carry the digits too: "1,000 thousand".
        listed = names(re.sub(r'^[\d,]+\s+', '', row['Title']) if row['Domain'] == 'Numbers' else row['Title'])
        for position, word in enumerate(listed):
            number = re.search(r'sign\s*(\d+)', row['Title'].lower())
            rank = (position, len(listed), int(number.group(1)) if number else 0)
            options.setdefault(word, []).append((rank, found.group(1), row['Title'], row['Domain']))
    picked, missing = [], []
    for word in dict.fromkeys(words):
        if word in have:
            continue
        if word in options:
            _, video, title, domain = min(options[word])
            picked.append({'word': word, 'video_id': video, 'title': title, 'domain': domain, 'variants_listed': len({o[1] for o in options[word]})})
        else:
            missing.append(word)
    return picked, missing


def ytdlp(arguments):
    return subprocess.run([sys.executable, '-m', 'yt_dlp', '--js-runtimes', 'node', '--no-playlist', '--no-warnings', '--socket-timeout', '20', '--retries', '2', *arguments],
                          capture_output=True, text=True, encoding='utf-8', errors='replace')


def fetch(item, folder):
    url = 'https://www.youtube.com/watch?v=' + item['video_id']
    path, record = folder / (slug(item['word']) + '.mp4'), folder / (slug(item['word']) + '.source.json')
    if path.exists() and record.exists():
        details = json.loads(record.read_text(encoding='utf-8'))
        if details['video_id'] == item['video_id']:
            return path, details, False
    result = ytdlp(['--skip-download', '--print', '%(.{id,title,channel_id,duration})j', url])
    if result.returncode:
        raise RuntimeError((result.stderr.strip().splitlines() or ['yt-dlp failed'])[-1])
    details = json.loads(result.stdout.strip().splitlines()[-1])
    if details['channel_id'] != CHANNEL:
        raise ValueError('not published by ISLRTC; skipped')
    if not details['duration'] or details['duration'] > 20:
        raise ValueError(f"{details['duration']} s long, so probably an explanation; skipped")
    temporary = path.with_suffix('.part.mp4')
    temporary.unlink(missing_ok=True)
    result = ytdlp(['-f', '136/134/bestvideo[ext=mp4]', '-o', str(temporary), url])
    if result.returncode or not temporary.exists():
        raise RuntimeError((result.stderr.strip().splitlines() or ['download failed'])[-1])
    temporary.replace(path)
    details['video_id'] = item['video_id']
    record.write_text(json.dumps(details), encoding='utf-8')
    return path, details, True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--count', type=int, default=100)
    parser.add_argument('--words', help='comma-separated words instead of the everyday list')
    parser.add_argument('--name', default='everyday-1')
    parser.add_argument('--index', type=Path, default=ROOT / 'data/sources/ai4bharat-index.json')
    parser.add_argument('--delay', type=float, default=2.5, help='seconds between downloads')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    catalog = json.loads((ROOT / 'models/signs/isl_reference_library.json').read_text(encoding='utf-8'))
    have = {entry['word'] for entry in catalog['entries']}
    batches, listed = ROOT / 'models/signs/batches', ROOT / 'models/signs/batches' / (args.name + '.txt')
    # Words converted in an earlier batch are never fetched twice.
    for path in batches.glob('*.json'):
        if path.stem != args.name:
            have |= {entry['word'] for entry in json.loads(path.read_text(encoding='utf-8'))['entries']}
    if args.words:
        words = [w.strip().lower() for w in args.words.split(',') if w.strip()]
    elif listed.exists():
        words = [line.strip() for line in listed.read_text(encoding='utf-8').splitlines() if line.strip() and not line.startswith('#')]
    else:
        words = EVERYDAY
    picked, missing = choose(json.loads(args.index.read_text(encoding='utf-8')), words, have)
    target = min(args.count, len(picked))
    print(f'{target} clips wanted, {len(picked) - target} spare words' + (f"; not in the index: {', '.join(missing)}" if missing else ''))
    if args.dry_run:
        for item in picked:
            print(f"  {item['word']}: {item['title']} ({item['variants_listed']} variants listed)")
        return
    folder = ROOT / 'data/isl_references/batches' / args.name
    folder.mkdir(parents=True, exist_ok=True)
    entries, failures, streak = [], [], 0
    for item in picked:
        if len(entries) >= target:
            break
        number = len(entries) + 1
        try:
            path, details, downloaded = fetch(item, folder)
        except Exception as error:  # One bad clip must not stop the batch.
            failures.append({'word': item['word'], 'error': str(error)})
            streak = 0 if isinstance(error, ValueError) else streak + 1
            print(f"[{number}/{target}] {item['word']}: {error}", flush=True)
            if streak >= 5:
                print('Five downloads failed in a row, so stopping. Run the same command later to continue.')
                break
            continue
        streak = 0
        entries.append({'id': f"islrtc-{slug(item['word'])}-auto", 'word': item['word'], 'variants_listed': item['variants_listed'],
                        'reference': {'publisher': 'Indian Sign Language Research and Training Centre', 'publisher_url': 'https://www.youtube.com/@ISLRTC',
                                      'title': details['title'], 'video_id': item['video_id'], 'url': 'https://www.youtube.com/watch?v=' + item['video_id'],
                                      'metadata_checked_on': date.today().isoformat(), 'local_research_sha256': hashlib.sha256(path.read_bytes()).hexdigest()},
                        'signer_review': 'pending'})
        print(f"[{number}/{target}] {item['word']}: {'downloaded' if downloaded else 'already here'}", flush=True)
        if downloaded:
            time.sleep(args.delay)
    manifest = ROOT / 'models/signs/batches' / (args.name + '.json')
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({'schema_version': 1, 'name': args.name, 'usage': catalog['usage'], 'attribution': catalog['attribution'],
                                    'entries': entries, 'failures': failures}, indent=1, ensure_ascii=False), encoding='utf-8')
    print(f'{len(entries)} clips ready, {len(failures)} skipped or failed. Sources recorded in {manifest}')
    raise SystemExit(0 if entries else 1)


if __name__ == '__main__':
    main()
