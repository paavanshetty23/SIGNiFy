"""Render source-linked dictionary candidates and example clauses in Blender."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))
from pipeline.isl_grammar import build_isl_plan
from pipeline.render_pipeline import render_from_json

CASES = {
    'eat': ('Eat.', 'EAT'),
    'drink': ('Drink.', 'DRINK'),
    'today': ('Today.', 'TODAY'),
    'tomorrow': ('Tomorrow.', 'TOMORROW'),
    'see': ('See.', 'SEE'),
    'love': ('Love.', 'LOVE'),
    'he': ('He.', 'HE'),
    'she': ('She.', 'SHE'),
    'we': ('We.', 'WE'),
    'they': ('They.', 'THEY'),
    'computer': ('Computer.', 'COMPUTER'),
    'play': ('Play.', 'PLAY'),
    'bring': ('Bring.', 'BRING'),
    'my': ('My.', 'MY'),
    'husband': ('Husband.', 'HUSBAND'),
    'home': ('Home.', 'HOME'),
    'bring-sentence': ('You bring food.', 'YOU FOOD BRING'),
    'sentences': (
        'Today you eat food. Tomorrow you drink water.',
        'TODAY YOU FOOD EAT / TOMORROW YOU WATER DRINK',
    ),
}
out = ROOT / 'data/vocabulary-review'
out.mkdir(parents=True, exist_ok=True)
selected = (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv
            else ('eat', 'drink', 'today', 'tomorrow', 'sentences'))
for name in selected:
    text, gloss = CASES[name]
    plan = build_isl_plan(text)
    assert plan['can_render'], plan
    assert plan['gloss'] == gloss, plan['gloss']
    payload = {'demo_isl': True, 'language': 'isl', 'words': plan['units'], 'grammar_plan': plan}
    source = out / f'{name}.render.json'
    source.write_text(json.dumps(payload), encoding='utf-8')
    result = render_from_json(str(source), str(out / f'{name}.glb'))
    (out / f'{name}.metadata.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    assert result['signs_found'] == len(plan['units']) and not result['signs_missing'], result
    assert [entry['word'] for entry in result['timeline']] == [unit['word'] for unit in plan['units']]
    print(f'VOCABULARY_EXPORT_OK {name} {result["frame_count"]} frames {gloss}', flush=True)
