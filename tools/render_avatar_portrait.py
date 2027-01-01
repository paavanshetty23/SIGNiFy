"""Render a local portrait for visual QA, run inside portable Blender.

blender --background --python tools/render_avatar_portrait.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))

import bpy
from mathutils import Vector
from pipeline.render_pipeline import render_from_json

render_from_json(str(ROOT / 'data/reference-test.render.json'), str(ROOT / 'data/avatar-portrait.glb'))
scene = bpy.context.scene
scene.frame_set(40)
for obj in list(scene.objects):
    if obj.type in {'LIGHT', 'CAMERA'}:
        bpy.data.objects.remove(obj, do_unlink=True)

def point_at(obj, position):
    obj.rotation_euler = (Vector(position) - obj.location).to_track_quat('-Z', 'Y').to_euler()

camera_data = bpy.data.cameras.new('PortraitCamera')
camera = bpy.data.objects.new('PortraitCamera', camera_data)
scene.collection.objects.link(camera)
camera.location = (.40, -2.8, 1.51)
point_at(camera, (0, 0, 1.30))
camera_data.type = 'ORTHO'
camera_data.ortho_scale = 1.17
scene.camera = camera

for name, position, energy, size in [
    ('Key', (-1.4, -2.0, 2.6), 160, 2.0),
    ('Fill', (1.4, -1.5, 1.8), 80, 2.0),
    ('Rim', (.7, 1.0, 2.3), 200, 1.5),
]:
    data = bpy.data.lights.new(name, 'AREA'); data.energy = energy; data.shape = 'DISK'; data.size = size
    light = bpy.data.objects.new(name, data); scene.collection.objects.link(light)
    light.location = position; point_at(light, (0, 0, 1.35))

scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.82, .88, .90, 1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .45
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 900; scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(ROOT / 'data/human-avatar-portrait.png')
scene.view_settings.view_transform = 'AgX'
bpy.ops.render.render(write_still=True)
print('Avatar portrait saved:', scene.render.filepath)
