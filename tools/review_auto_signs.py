"""Export motion-file signs through the normal pipeline and render review frames.

Inside Blender, one process for the whole batch:
  blender --background --python-exit-code 1 --python tools/review_auto_signs.py -- --source auto hello my
Then build side-by-side sheets with tools/make_review_sheets.py.
"""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))

parser = argparse.ArgumentParser()
parser.add_argument('names', nargs='*')
parser.add_argument('--source', default='auto', choices=['auto', 'authored', 'builtin'])
parser.add_argument('--stills', type=int, default=4, help='frames per sign; 0 exports motion only')
parser.add_argument('--size', type=int, default=320)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
args = parser.parse_args(argv)
os.environ['SIGNIFY_MOTION_SOURCE'] = '' if args.source == 'builtin' else args.source

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from pipeline.render_pipeline import render_from_json  # noqa: E402
from signs.motion_files import MOTIONS, load, slug  # noqa: E402

folder = MOTIONS / ('authored' if args.source == 'builtin' else args.source)
out = ROOT / 'data/auto-motion/review' / args.source
out.mkdir(parents=True, exist_ok=True)
names = [slug(n) for n in args.names] or [p.stem for p in sorted(folder.glob('*.json'))]


def render_stills(name, data, timeline):
    scene = bpy.context.scene
    for obj in list(scene.objects):
        if obj.type in {'CAMERA', 'LIGHT'}:
            bpy.data.objects.remove(obj, do_unlink=True)
    camera = bpy.data.objects.new('ReviewCamera', bpy.data.cameras.new('ReviewCamera'))
    scene.collection.objects.link(camera)
    # After the export turn the character faces -Y.
    camera.location, target = (0, -3, 1.42), Vector((0, 0, 1.38))
    camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type, camera.data.ortho_scale = 'ORTHO', 1.35
    scene.camera = camera
    light = bpy.data.objects.new('Key', bpy.data.lights.new('Key', 'SUN'))
    scene.collection.objects.link(light)
    light.data.energy = 3
    light.rotation_euler = (Vector((0, 0, 1.3)) - Vector((-1, -2.5, 3))).to_track_quat('-Z', 'Y').to_euler()
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 6
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    unit = timeline[0]
    end = unit.get('motion_end_frame') or unit['start_frame'] + int(30 * data['duration_seconds'])
    lo, hi = data['active']
    phases = [lo + (hi - lo) * (i + .5) / args.stills for i in range(args.stills)]
    for number, phase in enumerate(phases):
        scene.frame_set(round(unit['start_frame'] + phase * (end - unit['start_frame'])))
        scene.render.filepath = str(out / f'{name}-{number}.png')
        bpy.ops.render.render(write_still=True)
    return phases


for name in names:
    data = load(folder / (name + '.json'))
    if data.get('quality', {}).get('grade') == 'red':
        print('AUTO_REVIEW_SKIPPED', name, 'graded red')
        continue
    source = out / (name + '.render.json')
    source.write_text(json.dumps({'demo_isl': True, 'language': 'isl', 'words': [{'word': data['word'], 'source_start': 0, 'source_end': data['duration_seconds']}]}), encoding='utf-8')
    result = render_from_json(str(source), str(out / (name + '.glb')))
    if result['signs_missing']:
        raise SystemExit(f'{name}: sign was not registered')
    result['still_phases'] = render_stills(name, data, result['timeline']) if args.stills else []
    (out / (name + '.metadata.json')).write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('AUTO_REVIEW_OK', name, result['frame_count'], f"wrist error {result['max_wrist_placement_error_m']:.4f} m", flush=True)
