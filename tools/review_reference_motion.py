"""Blender QA: export all catalog candidates and measure evaluated finger geometry.

Run: blender --background --python tools/review_reference_motion.py
Artifacts are local in data/motion-review/. No linguistic approval is inferred.
"""
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))
import bpy
from mathutils import Vector
from pipeline.reference_catalog import load_catalog
from pipeline.render_pipeline import render_from_json
from config.settings import get_config

out = ROOT / 'data/motion-review'
out.mkdir(parents=True, exist_ok=True)
words = [entry['word'] for entry in load_catalog()['entries']] + ['unknown']
source = out / 'review.render.json'
source.write_text(json.dumps({'demo_isl': True, 'language': 'isl', 'words': [
    {'word': word, 'source_start': i*4, 'source_end': (i+1)*4, 'unsupported': word == 'unknown'}
    for i, word in enumerate(words)]}), encoding='utf-8')
if any(option in sys.argv for option in ['--reuse', '--reanimate', '--export-only']):
    bpy.ops.wm.open_mainfile(filepath=str(out / 'review.blend'))
    metadata = json.loads((out / 'review.metadata.json').read_text(encoding='utf-8'))
else:
    metadata = render_from_json(str(source), str(out / 'review.glb'))
    (out / 'review.metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
armature = next(obj for obj in bpy.context.scene.objects if obj.type == 'ARMATURE')
config = get_config()

def discard_unused_actions():
    # Repeated authoring in a saved scene must not export obsolete motions as
    # the first clip (the browser would otherwise select the old animation).
    active = set()
    for obj in bpy.context.scene.objects:
        if obj.animation_data and obj.animation_data.action:
            active.add(obj.animation_data.action)
        keys = getattr(obj.data, 'shape_keys', None)
        if keys and keys.animation_data and keys.animation_data.action:
            active.add(keys.animation_data.action)
    for action in list(bpy.data.actions):
        if action not in active:
            bpy.data.actions.remove(action)

if '--export-only' in sys.argv:
    from export.gltf_exporter import export_glb
    discard_unused_actions()
    export_glb(str(out / 'review.glb'))
    print('Exported only current animation actions')
    raise SystemExit(0)

if '--reanimate' in sys.argv:
    from config.settings import update_config
    from signs import get_registry
    from signs.reference_signs import register_reference_candidates
    from animation.animator import SignAnimator
    from export.gltf_exporter import export_glb
    update_config({'language': {'demo_mode': True, 'primary': 'isl', 'enable_fingerspelling': False, 'enable_approximate_fallbacks': False}})
    register_reference_candidates(get_registry())
    body = bpy.data.objects['SignerBody']
    armature.animation_data_clear()
    if body.data.shape_keys:
        body.data.shape_keys.animation_data_clear()
    for bone in armature.pose.bones:
        bone.matrix_basis.identity()
    animator = SignAnimator(armature, body, get_config())
    tokens = json.loads(source.read_text())['words']
    end = animator.animate_sequence(tokens)
    bpy.context.scene.frame_end = end
    metadata.update(frame_count=end, duration_seconds=round(end/metadata['fps'], 2),
                    max_wrist_placement_error_m=animator.max_wrist_error,
                    timeline=[dict(item, source_start=token['source_start'], source_end=token['source_end'], unsupported=token['unsupported']) for item, token in zip(animator.timeline, tokens)])
    discard_unused_actions()
    export_glb(str(out / 'review.glb'))
    (out / 'review.metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
timeline = {item['word']: item for item in metadata['timeline']}

def sign_frame(word, fraction):
    item = timeline[word]
    duration = item['end_frame'] - item['start_frame'] - config.render.hold_frames - config.render.transition_frames
    return item['start_frame'] + round(duration * fraction)

report = {'scope': 'Mechanical and geometric checks only; fluent ISL review pending', 'signs': {}}
for word in words[:-1]:
    item = timeline[word]
    previous = {}
    maximum = 0
    jumps = []
    for frame in range(item['start_frame'] + 1, item['end_frame'] - config.render.hold_frames - config.render.transition_frames):
        bpy.context.scene.frame_set(frame)
        for name in ['L_UpperArm', 'L_LowerArm', 'L_Hand', 'R_UpperArm', 'R_LowerArm', 'R_Hand']:
            rotation = armature.pose.bones[name].matrix.to_quaternion()
            if name in previous:
                cosine = min(1, abs(previous[name].dot(rotation)))
                angle = math.degrees(2*math.acos(cosine))
                maximum = max(maximum, angle)
                if angle > 30:
                    jumps.append({'frame': frame, 'bone': name, 'degrees': round(angle, 2)})
            previous[name] = rotation.copy()
    report['signs'][word] = {'max_arm_rotation_degrees_per_frame': round(maximum, 3), 'jumps': jumps}

for word, fraction in [('please', .33), ('food', .38), ('sorry', .21), ('water', .48), ('hello', .35), ('yes', .50)]:
    bpy.context.scene.frame_set(sign_frame(word, fraction))
    tips = {name: armature.pose.bones[f'L_{name}_3'].tail.copy() for name in ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']}
    if word in {'please', 'food', 'sorry'}:
        report['signs'][word]['fingertip_cluster_diameter_m'] = round(max((a-b).length for a in tips.values() for b in tips.values()), 5)
        assert report['signs'][word]['fingertip_cluster_diameter_m'] <= .025, f'{word}: fingertips do not gather'
    if word == 'sorry':
        other = [armature.pose.bones[f'R_{name}_3'].tail.copy() for name in tips]
        diameter = max((a-b).length for a in other for b in other)
        report['signs'][word]['opposite_fingertip_cluster_diameter_m'] = round(diameter, 5)
        assert diameter <= .025, 'Mirrored gathered hand failed'
    if word == 'water':
        gap = (tips['Thumb'] - Vector((0, .103, 1.527))).length
        report['signs'][word]['thumb_to_mouth_anchor_m'] = round(gap, 5)
        assert gap < .035, 'Water thumb misses avatar mouth anchor'
    if word == 'hello':
        assert (tips['Index'] - Vector((.065, .075, 1.65))).length < .025, 'Hello misses forehead anchor'
    if word == 'yes':
        local_thumb = armature.pose.bones['L_Hand'].matrix.inverted() @ tips['Thumb']
        report['signs'][word]['thumb_in_hand_frame_m'] = [round(v, 4) for v in local_thumb]
        assert 0.04 < local_thumb.y < .10 and .02 < local_thumb.z < .07, 'Yes thumb is not wrapped over the fist'
    report['signs'][word]['fingertips_armature_coordinates'] = {name: [round(v, 4) for v in tip] for name, tip in tips.items()}

(out / 'geometry.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
assert all(item['max_arm_rotation_degrees_per_frame'] < 35 for item in report['signs'].values()), 'Abrupt evaluated arm rotation; inspect geometry.json'
bpy.ops.wm.save_as_mainfile(filepath=str(out / 'review.blend'))
if '--geometry-only' in sys.argv:
    print('MOTION_REVIEW', json.dumps(report))
    raise SystemExit(0)

scene = bpy.context.scene
for obj in list(scene.objects):
    if obj.type in {'CAMERA', 'LIGHT'}:
        bpy.data.objects.remove(obj, do_unlink=True)

def point_at(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z', 'Y').to_euler()

camera_data = bpy.data.cameras.new('ReviewCamera')
camera = bpy.data.objects.new('ReviewCamera', camera_data)
scene.collection.objects.link(camera)
camera.location = (.15, -3, 1.50)
point_at(camera, (0, 0, 1.36))
camera_data.type = 'ORTHO'
camera_data.ortho_scale = 1.0
scene.camera = camera
for name, position, energy in [('Key', (-1.4, -2, 2.6), 170), ('Fill', (1.4, -1.5, 1.8), 100)]:
    data = bpy.data.lights.new(name, 'AREA')
    data.energy, data.size = energy, 2
    light = bpy.data.objects.new(name, data)
    scene.collection.objects.link(light)
    light.location = position
    point_at(light, (0, 0, 1.4))
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.eevee.taa_render_samples = 16
scene.render.resolution_x = scene.render.resolution_y = 400
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
for word in ['hello', 'goodbye', 'please', 'sorry', 'yes', 'water', 'food']:
    for number, fraction in enumerate([.32, .48, .62]):
        scene.frame_set(sign_frame(word, fraction))
        scene.render.filepath = str(out / f'{word}-{number}.png')
        bpy.ops.render.render(write_still=True)
print('MOTION_REVIEW', json.dumps(report))
