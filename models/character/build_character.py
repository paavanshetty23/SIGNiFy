"""
Build a procedural rigged humanoid character for sign language animation.

This script is executed inside Blender's Python environment. It creates:
1. A simplified humanoid mesh (body, head, arms, hands with fingers)
2. A complete armature with all bones defined in rig_definition.py
3. Facial shape keys for expression animation (from shape_keys.py)
4. Automatic vertex weighting for mesh deformation
5. A neutral skin material

Usage (from Blender command line):
    blender --background --python models/character/build_character.py

Or called programmatically from the pipeline.
"""

import sys
import os
import math

# Ensure the models directory is in the Python path
_script_dir = os.path.dirname(os.path.abspath(__file__))
_models_dir = os.path.dirname(_script_dir)
if _models_dir not in sys.path:
    sys.path.insert(0, _models_dir)

try:
    import bpy
    import bmesh
    from mathutils import Vector, Matrix, Euler
    HAS_BPY = True
except ImportError:
    HAS_BPY = False

from character.rig_definition import build_skeleton_hierarchy, BoneDef, BONE_GROUPS
from character.shape_keys import SHAPE_KEY_DEFS, ALL_SHAPE_KEY_NAMES


# ──────────────────────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────────────────────

CHARACTER_NAME = "SignLanguageSigner"
ARMATURE_NAME = "SignerArmature"
BODY_MESH_NAME = "SignerBody"
HEAD_MESH_NAME = "SignerHead"
SKIN_COLOR = (0.76, 0.60, 0.47, 1.0)   # Warm skin tone
CLOTHING_COLOR = (0.15, 0.25, 0.35, 1.0)  # Dark blue shirt


def clear_scene():
    """Remove all objects from the current scene."""
    if not HAS_BPY:
        return

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    # Clear orphan data
    for block in bpy.data.meshes:
        if block.users == 0:
            bpy.data.meshes.remove(block)
    for block in bpy.data.materials:
        if block.users == 0:
            bpy.data.materials.remove(block)
    for block in bpy.data.armatures:
        if block.users == 0:
            bpy.data.armatures.remove(block)


def create_materials():
    """Create materials for the character."""
    if not HAS_BPY:
        return {}, {}

    # Skin material
    skin_mat = bpy.data.materials.new(name="Skin")
    skin_mat.use_nodes = True
    bsdf = skin_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = SKIN_COLOR
        bsdf.inputs["Roughness"].default_value = 0.6
        bsdf.inputs["Subsurface Weight"].default_value = 0.3

    # Clothing material
    cloth_mat = bpy.data.materials.new(name="Clothing")
    cloth_mat.use_nodes = True
    bsdf = cloth_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = CLOTHING_COLOR
        bsdf.inputs["Roughness"].default_value = 0.8

    return skin_mat, cloth_mat


def create_armature() -> 'bpy.types.Object':
    """
    Create the character armature with all bones from rig_definition.
    Returns the armature object.
    """
    if not HAS_BPY:
        return None

    # Create armature data and object
    arm_data = bpy.data.armatures.new(ARMATURE_NAME)
    arm_obj = bpy.data.objects.new(ARMATURE_NAME, arm_data)
    bpy.context.collection.objects.link(arm_obj)

    # Set as active and enter edit mode
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')

    # Build all bones
    bone_defs = build_skeleton_hierarchy()
    edit_bones = arm_data.edit_bones

    for bone_def in bone_defs:
        bone = edit_bones.new(bone_def.name)
        bone.head = Vector(bone_def.head)
        bone.tail = Vector(bone_def.tail)
        bone.roll = bone_def.roll
        bone.use_deform = bone_def.use_deform

        if bone_def.parent and bone_def.parent in edit_bones:
            bone.parent = edit_bones[bone_def.parent]
            bone.use_connect = bone_def.connected

    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')

    # Set display properties
    arm_data.display_type = 'OCTAHEDRAL'
    arm_obj.show_in_front = True

    return arm_obj


def _create_body_capsule(
    center: tuple,
    radius: float,
    height: float,
    segments: int = 12
) -> list:
    """Helper: generate vertices for a capsule-like body segment."""
    verts = []
    half_h = height / 2.0
    cx, cy, cz = center

    # Top and bottom circles
    for z_off in [-half_h, half_h]:
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            x = cx + radius * math.cos(angle)
            y = cy + radius * math.sin(angle)
            z = cz + z_off
            verts.append((x, y, z))

    return verts


def create_body_mesh(skin_mat, cloth_mat) -> 'bpy.types.Object':
    """
    Create a simplified humanoid body mesh.

    Uses basic geometric primitives joined together:
    - Torso: elongated cube/cylinder
    - Head: UV sphere
    - Arms: cylinders
    - Hands: flattened boxes with finger stubs
    """
    if not HAS_BPY:
        return None

    mesh = bpy.data.meshes.new(BODY_MESH_NAME)
    body_obj = bpy.data.objects.new(BODY_MESH_NAME, mesh)
    bpy.context.collection.objects.link(body_obj)
    bpy.context.view_layer.objects.active = body_obj
    body_obj.select_set(True)

    bm = bmesh.new()

    # ── Torso (elongated box) ──
    torso_w = 0.30   # Width
    torso_d = 0.18   # Depth
    torso_bottom = 0.90
    torso_top = 1.42

    bmesh.ops.create_cube(bm, size=1.0,
        matrix=Matrix.Translation((0, 0, (torso_bottom + torso_top) / 2)) @
        Matrix.Diagonal((torso_w, torso_d, torso_top - torso_bottom, 1)).to_4x4()
    )

    # ── Head (sphere) ──
    head_center = (0, 0, 1.58)
    head_radius = 0.10
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12,
        radius=head_radius,
        matrix=Matrix.Translation(head_center))

    # ── Neck (cylinder approximation) ──
    neck_center = (0, 0, 1.475)
    bmesh.ops.create_cone(bm, segments=8,
        radius1=0.04, radius2=0.04, depth=0.08,
        matrix=Matrix.Translation(neck_center))

    # ── Arms (left and right) ──
    ARM_LEN_APPROX = 0.30
    for side in [1.0, -1.0]:  # 1.0 = left, -1.0 = right
        # Upper arm
        ua_center = (side * 0.33, 0, 1.40)
        bmesh.ops.create_cone(bm, segments=8,
            radius1=0.04, radius2=0.035, depth=ARM_LEN_APPROX,
            matrix=Matrix.Translation(ua_center) @
            Matrix.Rotation(math.pi / 2, 4, 'Y'))

        # Lower arm
        la_center = (side * 0.61, 0, 1.40)
        bmesh.ops.create_cone(bm, segments=8,
            radius1=0.035, radius2=0.03, depth=0.28,
            matrix=Matrix.Translation(la_center) @
            Matrix.Rotation(math.pi / 2, 4, 'Y'))

        # Hand (flattened box)
        hand_center = (side * 0.83, 0, 1.40)
        bmesh.ops.create_cube(bm, size=1.0,
            matrix=Matrix.Translation(hand_center) @
            Matrix.Diagonal((0.08, 0.06, 0.02, 1)).to_4x4()
        )

        # Fingers (5 thin boxes per hand)
        finger_y_positions = [-0.025, -0.012, 0.0, 0.012, 0.025]
        finger_lengths = [0.035, 0.045, 0.05, 0.045, 0.035]  # thumb to pinky

        for fy, fl in zip(finger_y_positions, finger_lengths):
            fx = hand_center[0] + side * (0.04 + fl / 2)
            bmesh.ops.create_cube(bm, size=1.0,
                matrix=Matrix.Translation((fx, fy, 1.40)) @
                Matrix.Diagonal((fl, 0.012, 0.012, 1)).to_4x4()
            )

    # Remove doubles and smooth
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)

    bm.to_mesh(mesh)
    bm.free()

    mesh.update()

    # Apply smooth shading
    for poly in mesh.polygons:
        poly.use_smooth = True

    # Assign materials
    body_obj.data.materials.append(skin_mat)
    body_obj.data.materials.append(cloth_mat)

    # Assign skin to all faces initially
    for poly in mesh.polygons:
        poly.material_index = 0

    # Assign clothing material to torso faces (approximate by Z position)
    for poly in mesh.polygons:
        center_z = sum(mesh.vertices[v].co.z for v in poly.vertices) / len(poly.vertices)
        center_x_abs = abs(sum(mesh.vertices[v].co.x for v in poly.vertices) / len(poly.vertices))
        if 0.90 < center_z < 1.42 and center_x_abs < 0.20:
            poly.material_index = 1  # Clothing

    return body_obj


def create_face_shape_keys(body_obj: 'bpy.types.Object'):
    """
    Add facial shape keys to the body mesh.

    Since our procedural mesh is simple, shape keys are defined by
    displacing head-region vertices according to the ShapeKeyDef zones.
    """
    if not HAS_BPY or body_obj is None:
        return

    mesh = body_obj.data

    # Add basis shape key
    if not mesh.shape_keys:
        body_obj.shape_key_add(name="Basis", from_mix=False)

    # Head center and radius for identifying head vertices
    head_center = Vector((0, 0, 1.58))
    head_radius = 0.12  # Slightly larger than mesh radius to catch all verts

    head_vert_indices = []
    for v in mesh.vertices:
        if (v.co - head_center).length < head_radius:
            head_vert_indices.append(v.index)

    if not head_vert_indices:
        return

    # For each shape key definition, create a shape key with
    # appropriate vertex displacements on the head
    for sk_def in SHAPE_KEY_DEFS:
        sk = body_obj.shape_key_add(name=sk_def.name, from_mix=False)
        sk.value = sk_def.default_value

        # Apply zone-based displacements to head vertices
        # Map face zones to vertex displacement directions
        for zone_name, (dx, dy, dz) in sk_def.zone_displacements.items():
            _apply_zone_displacement(
                sk, mesh, head_vert_indices,
                head_center, zone_name, dx, dy, dz
            )


def _apply_zone_displacement(
    shape_key, mesh, head_verts, head_center,
    zone_name: str, dx: float, dy: float, dz: float
):
    """
    Apply displacement to head vertices that fall within a named face zone.

    Maps zone names to spatial regions on the head sphere.
    """
    if not HAS_BPY:
        return

    # Define zone centers relative to head center (front-facing, Z-up)
    zone_offsets = {
        "brow_inner_L": Vector((0.02, -0.08, 0.04)),
        "brow_inner_R": Vector((-0.02, -0.08, 0.04)),
        "brow_mid_L": Vector((0.04, -0.07, 0.04)),
        "brow_mid_R": Vector((-0.04, -0.07, 0.04)),
        "brow_outer_L": Vector((0.06, -0.06, 0.03)),
        "brow_outer_R": Vector((-0.06, -0.06, 0.03)),
        "eyelid_upper_L": Vector((0.03, -0.08, 0.02)),
        "eyelid_upper_R": Vector((-0.03, -0.08, 0.02)),
        "eyelid_lower_L": Vector((0.03, -0.08, 0.0)),
        "eyelid_lower_R": Vector((-0.03, -0.08, 0.0)),
        "cheek_L": Vector((0.06, -0.06, -0.02)),
        "cheek_R": Vector((-0.06, -0.06, -0.02)),
        "nose_tip": Vector((0, -0.09, 0.0)),
        "mouth_upper": Vector((0, -0.08, -0.04)),
        "mouth_lower": Vector((0, -0.08, -0.06)),
        "mouth_corner_L": Vector((0.04, -0.07, -0.05)),
        "mouth_corner_R": Vector((-0.04, -0.07, -0.05)),
        "chin": Vector((0, -0.07, -0.08)),
        "jaw": Vector((0, -0.05, -0.09)),
    }

    if zone_name not in zone_offsets:
        return

    zone_center = head_center + zone_offsets[zone_name]
    zone_radius = 0.025  # How wide the zone of influence is

    displacement = Vector((dx, dy, dz))

    for vi in head_verts:
        vert_co = mesh.vertices[vi].co
        dist = (vert_co - zone_center).length
        if dist < zone_radius:
            # Smooth falloff: full displacement at center, zero at edge
            weight = 1.0 - (dist / zone_radius)
            weight = weight * weight  # Quadratic falloff for smoothness
            shape_key.data[vi].co = vert_co + displacement * weight


def parent_mesh_to_armature(body_obj, arm_obj):
    """
    Parent the body mesh to the armature with automatic weights.
    """
    if not HAS_BPY:
        return

    # Select body, then armature
    bpy.ops.object.select_all(action='DESELECT')
    body_obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    # Parent with automatic weights
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')


def setup_pose_constraints(arm_obj):
    """
    Add IK constraints and rotation limits for natural movement.
    """
    if not HAS_BPY or arm_obj is None:
        return

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    pose_bones = arm_obj.pose.bones

    # Rotation limits for elbows (only bend in one direction)
    for side in ["L", "R"]:
        lower_arm = pose_bones.get(f"{side}_LowerArm")
        if lower_arm:
            constraint = lower_arm.constraints.new('LIMIT_ROTATION')
            constraint.use_limit_x = True
            constraint.min_x = 0
            constraint.max_x = math.radians(150)
            constraint.owner_space = 'LOCAL'

    # Finger curl limits
    for side in ["L", "R"]:
        for finger in ["Thumb", "Index", "Middle", "Ring", "Pinky"]:
            for seg in range(1, 4):
                bone = pose_bones.get(f"{side}_{finger}_{seg}")
                if bone:
                    constraint = bone.constraints.new('LIMIT_ROTATION')
                    constraint.use_limit_x = True
                    constraint.min_x = math.radians(-10)
                    constraint.max_x = math.radians(90)
                    constraint.owner_space = 'LOCAL'

    bpy.ops.object.mode_set(mode='OBJECT')


def build_character() -> dict:
    """
    Main entry point: build the complete character.

    Returns a dict with references to the created objects:
        {
            "armature": armature_object,
            "body": body_mesh_object,
        }
    """
    if not HAS_BPY:
        print("WARNING: bpy not available. Cannot build character outside Blender.")
        return {}

    print("[SIGNiFy] Building sign language character...")

    # Step 1: Clear scene
    clear_scene()
    print("  [1/6] Scene cleared")

    # Step 2: Create materials
    skin_mat, cloth_mat = create_materials()
    print("  [2/6] Materials created")

    # Step 3: Create armature
    arm_obj = create_armature()
    print(f"  [3/6] Armature created ({len(arm_obj.data.bones)} bones)")

    # Step 4: Create body mesh
    body_obj = create_body_mesh(skin_mat, cloth_mat)
    print("  [4/6] Body mesh created")

    # Step 5: Create facial shape keys
    create_face_shape_keys(body_obj)
    print(f"  [5/6] Shape keys created ({len(ALL_SHAPE_KEY_NAMES)} expressions)")

    # Step 6: Parent mesh to armature and setup constraints
    parent_mesh_to_armature(body_obj, arm_obj)
    setup_pose_constraints(arm_obj)
    print("  [6/6] Mesh parented to armature with auto weights")

    print("[SIGNiFy] Character build complete!")

    return {
        "armature": arm_obj,
        "body": body_obj,
    }


# ──────────────────────────────────────────────────────────────
# Direct execution (from Blender command line)
# ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    result = build_character()

    if result:
        # Optionally save the .blend file
        output_dir = os.path.join(_models_dir, "output")
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, "character.blend")
        bpy.ops.wm.save_as_mainfile(filepath=output_path)
        print(f"[SIGNiFy] Character saved to: {output_path}")
