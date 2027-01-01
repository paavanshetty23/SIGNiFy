"""List a batch's grades, worst first, and write them to a CSV for review."""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default='everyday-1')
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'models/signs/batches' / (args.name + '.json')).read_text(encoding='utf-8'))
    rows = []
    for entry in manifest['entries']:
        path = ROOT / 'models/signs/motions/auto' / ('-'.join(entry['word'].split()) + '.json')
        quality = json.loads(path.read_text(encoding='utf-8'))['quality'] if path.exists() else {'grade': 'not converted', 'reasons': []}
        rows.append({'word': entry['word'], 'grade': quality['grade'], 'reasons': '; '.join(quality['reasons']),
                     'dictionary_title': entry['reference']['title'], 'source': entry['reference']['url'], 'other_variants': entry['variants_listed'] - 1, 'reviewer_decision': '', 'reviewer_notes': ''})
    order = ['not converted', 'red', 'amber', 'green']
    rows.sort(key=lambda r: (order.index(r['grade']), r['word']))
    target = ROOT / 'data/auto-motion' / f'batch-{args.name}.csv'
    with target.open('w', newline='', encoding='utf-8-sig') as handle:
        writer = csv.DictWriter(handle, fieldnames=['word', 'grade', 'reasons', 'dictionary_title', 'source', 'other_variants', 'reviewer_decision', 'reviewer_notes'])
        writer.writeheader()
        writer.writerows(rows)
    for grade in reversed(order):
        words = [r['word'] for r in rows if r['grade'] == grade]
        if words:
            print(f"{grade} ({len(words)}): {', '.join(words)}")
    print('Review list:', target)


if __name__ == '__main__':
    main()
