"""Export and mechanically inspect an actual grammar-planned sentence sequence.

Run inside Blender with --python-exit-code 1. The checks establish planner/render
integration, not linguistic acceptability. Writes ignored data/grammar-review/.
"""
from pathlib import Path
import json
import math
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'models'))
import bpy
from pipeline.isl_grammar import build_isl_plan
from pipeline.render_pipeline import render_from_json

out = ROOT/'data/grammar-review'
out.mkdir(parents=True, exist_ok=True)
text = 'You go home. Are you happy? You are happy.'
plan = build_isl_plan(text)
assert plan['can_render'], plan['issues']
assert plan['gloss'] == 'YOU HOME GO / YOU HAPPY / YOU HAPPY'
payload = {'demo_isl': True, 'language': 'isl', 'words': plan['units'], 'grammar_plan': plan}
source = out/'sentences.render.json'
source.write_text(json.dumps(payload, indent=2), encoding='utf-8')
result = render_from_json(str(source), str(out/'sentences.glb'))
(out/'sentences.metadata.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
assert result['signs_found'] == 7 and not result['signs_missing']
assert result['timing'] == 'clause_aligned_reordered_estimate'
arm = next(obj for obj in bpy.context.scene.objects if obj.type == 'ARMATURE')
body = bpy.data.objects['SignerBody']
keys = body.data.shape_keys.key_blocks
report = {'scope': 'Mechanical integration only; fluent ISL review pending', 'gloss': plan['gloss'], 'bridges': [], 'question_cues': []}

for index, (unit, entry) in enumerate(zip(plan['units'], result['timeline'])):
    if index and unit['clause_id'] == plan['units'][index-1]['clause_id']:
        bpy.context.scene.frame_set(entry['start_frame'])
        # No obligatory return to wrists at rest between signs in one clause.
        height = max(arm.pose.bones['L_Hand'].head.z, arm.pose.bones['R_Hand'].head.z)
        assert height > 1.1, f'Neutral reset before {unit["gloss"]}'
        report['bridges'].append({'unit': unit['gloss'], 'frame': entry['start_frame'], 'active_wrist_height_m': round(height, 4)})
    if 'polar_question' in unit['nonmanuals']:
        frame = entry['start_frame'] + 2
        bpy.context.scene.frame_set(frame)
        wide = keys['eye_wide'].value
        assert wide >= .349, f'Missing question scope at frame {frame}'
        report['question_cues'].append({'frame': frame, 'eye_wide': round(wide, 4)})

# The final YOU belongs to a declarative clause, with no question-eye overlay.
declarative_you = result['timeline'][5]
bpy.context.scene.frame_set(declarative_you['start_frame'] + 2)
report['following_declarative_eye_wide'] = round(keys['eye_wide'].value, 4)
assert keys['eye_wide'].value < .349, 'Question cue leaked into following clause'

previous, maximum = {}, 0
for frame in range(1, result['frame_count']+1):
    bpy.context.scene.frame_set(frame)
    for name in ['L_UpperArm', 'L_LowerArm', 'L_Hand', 'R_UpperArm', 'R_LowerArm', 'R_Hand']:
        rotation = arm.pose.bones[name].matrix.to_quaternion()
        if name in previous:
            maximum = max(maximum, math.degrees(2*math.acos(min(1, abs(previous[name].dot(rotation))))))
        previous[name] = rotation.copy()
report['max_arm_rotation_degrees_per_frame'] = round(maximum, 3)
(out/'checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
assert maximum < 45, 'Abrupt arm change in clause transition; inspect checks.json'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'sentences.blend'))
print('GRAMMAR_QA_PASS', json.dumps(report))
