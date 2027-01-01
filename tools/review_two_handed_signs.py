"""Export all 8 two-handed ISL candidates and 3 multi-word sentences for VRM QA."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))
from pipeline.isl_grammar import build_isl_plan
from pipeline.render_pipeline import render_from_json

CASES = {
    'sorry': ('Sorry.', 'SORRY'),
    'help': ('Help.', 'HELP'),
    'happy': ('Happy.', 'HAPPY'),
    'friend': ('Friend.', 'FRIEND'),
    'home': ('Home.', 'HOME'),
    'school': ('School.', 'SCHOOL'),
    'sleep': ('Sleep.', 'SLEEP'),
    'fine': ('Fine.', 'FINE'),
    's_happy_fine': ('Today I am happy. I am fine.', 'TODAY I HAPPY / I FINE'),
    's_friend_home': ('Friend comes home.', 'FRIEND HOME COME'),
    's_school_sleep': ('Yesterday I went school. Today you sleep.', 'YESTERDAY I SCHOOL GO / TODAY YOU SLEEP'),
}

out = ROOT / 'data/two-handed-review'
out.mkdir(parents=True, exist_ok=True)
selected = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(CASES)
for name in selected:
    text, gloss = CASES[name]
    plan = build_isl_plan(text)
    assert plan['can_render'], (name, plan['issues'])
    assert plan['gloss'] == gloss, (name, plan['gloss'])
    payload = {'demo_isl': True, 'language': 'isl', 'words': plan['units'], 'grammar_plan': plan}
    source = out / f'{name}.render.json'
    source.write_text(json.dumps(payload), encoding='utf-8')
    result = render_from_json(str(source), str(out / f'{name}.glb'))
    (out / f'{name}.metadata.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    assert result['signs_found'] == len(plan['units']) and not result['signs_missing'], result
    assert [entry['word'] for entry in result['timeline']] == [unit['word'] for unit in plan['units']]
    print(f'TWO_HAND_EXPORT_OK {name} {result["frame_count"]}f {gloss}', flush=True)
