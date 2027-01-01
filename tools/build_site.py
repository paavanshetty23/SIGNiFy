"""Build the public website: static files only, so it can be hosted for free.

  python tools/build_site.py --base /SIGNiFy/     # GitHub Pages
  python tools/build_site.py --base /             # a site with its own address

Needs numpy, Node, and `npm ci` in frontend/. The result is frontend/dist.
Sentences are planned and animated in the visitor's browser by models/web_engine.py.
Source videos are never copied; the site plays them from their publishers.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'models'), str(ROOT / 'tools')]
from export_motion import export  # noqa: E402
from signs.motion_files import MOTIONS, decisions, load, review_entry  # noqa: E402

FRONTEND, DIST = ROOT / 'frontend', ROOT / 'frontend/dist'
ENGINE = ['models/web_engine.py', 'models/character/__init__.py', 'models/character/rig_definition.py', 'models/config/*.py', 'models/signs/*.py', 'models/signs/*.json', 'models/animation/*.py',
          'models/export/__init__.py', 'models/export/direct_motion.py', 'models/export/motion_profile.py', 'models/pipeline/__init__.py',
          *(f'models/pipeline/{n}.py' for n in ('planner', 'isl_grammar', 'complex_clauses', 'demo_plan', 'discourse_context', 'reference_catalog',
                                                'sentence_tone', 'signing_space', 'render_pipeline', 'sentiment_adapter'))]
PYODIDE = ('pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.js', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json')


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--base', default='/', help='path the site is served from, with slashes')
    args = parser.parse_args()
    subprocess.run([shutil.which('npx') or 'npx', 'vite', 'build', '--base', args.base], cwd=FRONTEND, check=True, env={**os.environ, 'VITE_SITE': '1'})
    data_dir = DIST / 'data'

    library = json.loads((ROOT / 'models/signs/isl_reference_library.json').read_text(encoding='utf-8'))
    write(data_dir / 'library.json', library)
    rest = json.loads((ROOT / 'models/signs/rig_rest.json').read_text(encoding='utf-8'))['rest']
    built_in, held, signs, words = {e['word'] for e in library['entries']}, decisions(), [], []
    for path in sorted((MOTIONS / 'auto').glob('*.json')):
        data = load(path)
        entry = {**review_entry(data, path.stem, built_in, held), 'has_video': False, 'has_motion': data['quality'].get('grade') != 'red', 'review': None}
        signs.append(entry)
        if entry['has_motion']:
            profile, metadata = export(data, rest)
            write(data_dir / f'signs/{path.stem}.motion.json', profile)
            write(data_dir / f'signs/{path.stem}.timeline.json', metadata['timeline'])
        if entry['in_use']:
            words.append(data['word'])
            shutil.copyfile(path, data_dir / f'signs/{path.stem}.sign.json')
    write(data_dir / 'signs.json', {'signs': signs, 'switched_on': True})
    write(data_dir / 'words.json', words)

    with zipfile.ZipFile(data_dir / 'engine.zip', 'w', zipfile.ZIP_DEFLATED) as bundle:
        for pattern in ENGINE:
            files = sorted(ROOT.glob(pattern))
            assert files, pattern
            for file in files:
                bundle.write(file, file.relative_to(ROOT / 'models'))
    runtime = FRONTEND / 'node_modules/pyodide'
    (DIST / 'pyodide').mkdir(exist_ok=True)
    for name in PYODIDE:
        if (runtime / name).exists():
            shutil.copyfile(runtime / name, DIST / 'pyodide' / name)
    # Static hosts answer unknown paths with 404.html, so /review and /library open directly.
    for page in ('library', 'review'):
        (DIST / page).mkdir(exist_ok=True)
        shutil.copyfile(DIST / 'index.html', DIST / page / 'index.html')
    shutil.copyfile(DIST / 'index.html', DIST / '404.html')
    (DIST / '.nojekyll').write_text('')
    size = sum(f.stat().st_size for f in DIST.rglob('*') if f.is_file())
    print(f'{len(signs)} signs, {len(words)} usable in sentences, {size / 1e6:.0f} MB in {DIST}')


if __name__ == '__main__':
    main()
