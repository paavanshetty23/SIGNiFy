"""
Scene setup — camera, lighting, and world for the sign language scene.

Creates a presentation-ready scene for the character before export.
Designed for glTF rendering in web-based three.js / model-viewer.
"""

from __future__ import annotations

import math
import sys

try:
    import bpy
    from mathutils import Vector
except ImportError:
    bpy = None
    Vector = None


def _ensure_bpy():
    if bpy is None:
        raise RuntimeError("scene_setup must be run inside Blender.")


def setup_camera(
    distance: float = 1.3,
    height: float = 1.50,
    look_at_height: float = 1.45,
):
    """
    Place a camera in front of the character, framing the upper body.

    For sign language, only the face, arms, and hands matter.
    The camera is placed close enough that the torso fills
    the bottom and the head fills the top of frame.

    Args:
        distance: Distance from the character in the Y direction.
        height: Camera height.
        look_at_height: Height of the point the camera aims at.
    """
    _ensure_bpy()

    cam_data = bpy.data.cameras.new("SignCamera")
    cam_data.lens = 35  # 35mm — wider FOV to capture hand movement at sides
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100

    cam_obj = bpy.data.objects.new("SignCamera", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)

    # Character is rotated 180° around Z, so it now faces +Y.
    # Place the camera at +Y looking back toward the character.
    cam_obj.location = (0, distance, height)

    # Point camera at the character's chest/face region
    direction = Vector((0, -distance, look_at_height - height))
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()

    # Set as active camera
    bpy.context.scene.camera = cam_obj

    return cam_obj


def setup_lighting():
    """
    Set up three-point lighting for the character.

    - Key light: Strong light from front-right
    - Fill light: Softer light from front-left
    - Back/rim light: For silhouette separation
    """
    _ensure_bpy()

    lights = []

    # Key light (front-right, slightly above)
    key_data = bpy.data.lights.new("KeyLight", "AREA")
    key_data.energy = 200
    key_data.size = 2.0
    key_data.color = (1.0, 0.98, 0.95)  # Slightly warm
    key_obj = bpy.data.objects.new("KeyLight", key_data)
    # Lights match the character facing +Y (rotated 180° from original)
    key_obj.location = (2.0, 2.5, 2.5)
    key_obj.rotation_euler = (math.radians(50), 0, math.radians(150))
    bpy.context.scene.collection.objects.link(key_obj)
    lights.append(key_obj)

    # Fill light (front-left, softer)
    fill_data = bpy.data.lights.new("FillLight", "AREA")
    fill_data.energy = 80
    fill_data.size = 3.0
    fill_data.color = (0.9, 0.95, 1.0)  # Slightly cool
    fill_obj = bpy.data.objects.new("FillLight", fill_data)
    fill_obj.location = (-2.0, 2.0, 2.0)
    fill_obj.rotation_euler = (math.radians(50), 0, math.radians(-150))
    bpy.context.scene.collection.objects.link(fill_obj)
    lights.append(fill_obj)

    # Rim light (behind, for edge separation)
    rim_data = bpy.data.lights.new("RimLight", "AREA")
    rim_data.energy = 120
    rim_data.size = 1.5
    rim_data.color = (1.0, 1.0, 1.0)
    rim_obj = bpy.data.objects.new("RimLight", rim_data)
    rim_obj.location = (0.5, -2.5, 2.5)
    rim_obj.rotation_euler = (math.radians(-50), 0, math.radians(0))
    bpy.context.scene.collection.objects.link(rim_obj)
    lights.append(rim_obj)

    return lights


def setup_world_background(
    color: tuple = (0.12, 0.12, 0.15),
    strength: float = 0.5,
):
    """
    Set up a neutral world background.

    For glTF export, the background won't be included in the file—
    it's the web renderer's job.  But this is useful for Blender
    viewport preview.
    """
    _ensure_bpy()

    world = bpy.data.worlds.new("SignWorld")
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs["Color"].default_value = (*color, 1.0)
        bg_node.inputs["Strength"].default_value = strength
    bpy.context.scene.world = world

    return world


def setup_scene(fps: int = 30, frame_end: int = 300):
    """
    Full scene setup: camera, lighting, world, render settings.

    Args:
        fps: Frames per second.
        frame_end: Last frame of the animation.
    """
    _ensure_bpy()

    scene = bpy.context.scene

    # Frame range
    scene.frame_start = 1
    scene.frame_end = frame_end
    scene.frame_current = 1

    # Render settings for preview
    scene.render.fps = fps
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720

    # Scene elements
    cam = setup_camera()
    lights = setup_lighting()
    world = setup_world_background()

    return {
        "camera": cam,
        "lights": lights,
        "world": world,
    }
