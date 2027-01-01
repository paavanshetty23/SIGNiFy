"""Add reviews downloaded from the public website to this project.

  python tools/import_reviews.py signify-review-asha.json
  python tools/import_reviews.py *.json --signers-only

A fluent signer's decision replaces any other. Otherwise the newest one wins.
"""
import argparse
import glob
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))
from signs.motion_files import DECISIONS, MOTIONS  # noqa: E402


def clean(review):
    """Files come from visitors, so accept only the expected fields and sizes."""
    if review.get('decision') not in {'approve', 'fix', 'reject'} or not re.fullmatch(r'\d{4}-\d\d-\d\d', str(review.get('date'))):
        return None
    return {'decision': review['decision'], 'note': str(review.get('note', ''))[:500], 'reviewer': str(review.get('reviewer', ''))[:80],
            'signer': review.get('signer') is True, 'date': review['date']}


def merge(saved, incoming, known, signers_only=False):
    changed = []
    for word, review in incoming.items():
        review = clean(review)
        if word not in known or not review or (signers_only and not review['signer']):
            continue
        old = saved.get(word)
        if old and (old.get('signer', False), old['date']) > (review['signer'], review['date']):
            continue
        if old != review:
            saved[word] = review
            changed.append(word)
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('files', nargs='+')
    parser.add_argument('--signers-only', action='store_true', help='skip reviewers who did not say they are fluent signers')
    args = parser.parse_args()
    known = {json.loads(p.read_text(encoding='utf-8'))['word'] for p in (MOTIONS / 'auto').glob('*.json')}
    data = json.loads(DECISIONS.read_text(encoding='utf-8'))
    for path in [f for pattern in args.files for f in (glob.glob(pattern) or [pattern])]:
        changed = merge(data['signs'], json.loads(Path(path).read_text(encoding='utf-8'))['signs'], known, args.signers_only)
        print(f'{path}: {len(changed)} decisions added or updated. {", ".join(changed[:12])}')
    data['signs'] = dict(sorted(data['signs'].items()))
    DECISIONS.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
