"""Export a saved validation scene's motion for VRM rig review, inside Blender."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'models'))
import bpy
from export.motion_profile import export_motion_profile

source = ROOT/'data/motion-review/review.blend'
bpy.ops.wm.open_mainfile(filepath=str(source))
armature = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
mesh = bpy.data.objects['SignerBody']
out = ROOT/'data/vrm-review'
out.mkdir(parents=True,exist_ok=True)
result = export_motion_profile(armature,mesh,str(out/'signs.glb'),bpy.context.scene.frame_end,bpy.context.scene.render.fps)
print('MOTION_PROFILE',json.dumps(result))
