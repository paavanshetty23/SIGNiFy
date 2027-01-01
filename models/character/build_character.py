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
SKIN_COLOR = (0.58, 0.34, 0.22, 1.0)
CLOTHING_COLOR = (0.035, 0.13, 0.22, 1.0)
EYE_WHITE_COLOR = (0.95, 0.95, 0.95, 1.0)
EYE_IRIS_COLOR = (0.18, 0.12, 0.06, 1.0)  # Dark brown iris
EYEBROW_COLOR = (0.12, 0.08, 0.05, 1.0)   # Dark brown
LIP_COLOR = (0.65, 0.35, 0.35, 1.0)        # Muted pinkish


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
    for block in bpy.data.actions:
        if block.users == 0:
            bpy.data.actions.remove(block)


def create_materials():
    """Create materials for the character."""
    if not HAS_BPY:
        return {}, {}

    def _add_subtle_bump(material, scale=24.0, detail=3.0, strength=0.03):
        """Add subtle procedural bump detail for less plastic-looking surfaces."""
        if not material or not material.use_nodes:
            return
        tree = material.node_tree
        nodes = tree.nodes
        links = tree.links

        bsdf = nodes.get("Principled BSDF")
        if bsdf is None:
            return

        tex_coord = nodes.new("ShaderNodeTexCoord")
        mapping = nodes.new("ShaderNodeMapping")
        noise = nodes.new("ShaderNodeTexNoise")
        bump = nodes.new("ShaderNodeBump")

        tex_coord.location = (-700, -260)
        mapping.location = (-520, -260)
        noise.location = (-330, -260)
        bump.location = (-140, -260)

        mapping.inputs["Scale"].default_value = (scale, scale, scale)
        noise.inputs["Scale"].default_value = 6.0
        noise.inputs["Detail"].default_value = detail
        noise.inputs["Roughness"].default_value = 0.5
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = 0.0005

        links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
        links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    def _add_roughness_variation(material, scale=10.0, min_r=0.45, max_r=0.75):
        """Drive roughness with subtle noise variation for more natural shading."""
        if not material or not material.use_nodes:
            return
        tree = material.node_tree
        nodes = tree.nodes
        links = tree.links
        bsdf = nodes.get("Principled BSDF")
        if bsdf is None:
            return

        tex_coord = nodes.new("ShaderNodeTexCoord")
        mapping = nodes.new("ShaderNodeMapping")
        noise = nodes.new("ShaderNodeTexNoise")
        remap = nodes.new("ShaderNodeMapRange")

        tex_coord.location = (-700, -460)
        mapping.location = (-520, -460)
        noise.location = (-330, -460)
        remap.location = (-140, -460)

        mapping.inputs["Scale"].default_value = (scale, scale, scale)
        noise.inputs["Scale"].default_value = 4.0
        noise.inputs["Detail"].default_value = 2.0
        remap.inputs[1].default_value = 0.0  # From Min
        remap.inputs[2].default_value = 1.0  # From Max
        remap.inputs[3].default_value = min_r  # To Min
        remap.inputs[4].default_value = max_r  # To Max

        links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
        links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], remap.inputs["Value"])
        links.new(remap.outputs["Result"], bsdf.inputs["Roughness"])

    def _set_bsdf_input(bsdf, socket_name: str, value):
        """Set a BSDF input if that socket exists in this Blender version."""
        socket = bsdf.inputs.get(socket_name)
        if socket is not None:
            socket.default_value = value

    # Skin material
    skin_mat = bpy.data.materials.new(name="Skin")
    skin_mat.use_nodes = True
    bsdf = skin_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_bsdf_input(bsdf, "Base Color", SKIN_COLOR)
        _set_bsdf_input(bsdf, "Roughness", 0.56)
        _set_bsdf_input(bsdf, "Subsurface Weight", 0.12)
        _set_bsdf_input(bsdf, "Subsurface Radius", (1.0, 0.38, 0.25))
        _set_bsdf_input(bsdf, "Specular IOR Level", 0.22)
    _add_subtle_bump(skin_mat, scale=30.0, detail=4.5, strength=0.028)
    _add_roughness_variation(skin_mat, scale=12.0, min_r=0.45, max_r=0.68)

    # Clothing material
    cloth_mat = bpy.data.materials.new(name="Clothing")
    cloth_mat.use_nodes = True
    bsdf = cloth_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_bsdf_input(bsdf, "Base Color", CLOTHING_COLOR)
        _set_bsdf_input(bsdf, "Roughness", 0.82)
        _set_bsdf_input(bsdf, "Specular IOR Level", 0.06)
    _add_subtle_bump(cloth_mat, scale=55.0, detail=2.0, strength=0.02)
    _add_roughness_variation(cloth_mat, scale=20.0, min_r=0.68, max_r=0.92)

    # Eye white material
    eye_white_mat = bpy.data.materials.new(name="EyeWhite")
    eye_white_mat.use_nodes = True
    bsdf = eye_white_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_bsdf_input(bsdf, "Base Color", EYE_WHITE_COLOR)
        _set_bsdf_input(bsdf, "Roughness", 0.16)

    # Eye iris material
    eye_iris_mat = bpy.data.materials.new(name="EyeIris")
    eye_iris_mat.use_nodes = True
    bsdf = eye_iris_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_bsdf_input(bsdf, "Base Color", EYE_IRIS_COLOR)
        _set_bsdf_input(bsdf, "Roughness", 0.22)

    # Eyebrow material
    eyebrow_mat = bpy.data.materials.new(name="Eyebrow")
    eyebrow_mat.use_nodes = True
    bsdf = eyebrow_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_bsdf_input(bsdf, "Base Color", EYEBROW_COLOR)
        _set_bsdf_input(bsdf, "Roughness", 0.9)

    # Lip material
    lip_mat = bpy.data.materials.new(name="Lip")
    lip_mat.use_nodes = True
    bsdf = lip_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        _set_bsdf_input(bsdf, "Base Color", LIP_COLOR)
        _set_bsdf_input(bsdf, "Roughness", 0.35)
        _set_bsdf_input(bsdf, "Subsurface Weight", 0.15)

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
    Create a simplified humanoid body mesh with facial features.

    Uses basic geometric primitives joined together:
    - Torso: elongated cube/cylinder
    - Head: UV sphere (high-res for shape key deformation)
    - Arms: cylinders
    - Hands: flattened boxes with finger stubs
    - Face: eyes, eyebrows, nose, mouth embedded in the mesh
    """
    if not HAS_BPY:
        return None

    # Fetch the extra materials (already created by create_materials)
    eye_white_mat = bpy.data.materials.get("EyeWhite")
    eye_iris_mat = bpy.data.materials.get("EyeIris")
    eyebrow_mat = bpy.data.materials.get("Eyebrow")
    lip_mat = bpy.data.materials.get("Lip")

    mesh = bpy.data.meshes.new(BODY_MESH_NAME)
    body_obj = bpy.data.objects.new(BODY_MESH_NAME, mesh)
    bpy.context.collection.objects.link(body_obj)
    bpy.context.view_layer.objects.active = body_obj
    body_obj.select_set(True)

    bm = bmesh.new()
    rigid_weights = bm.verts.layers.deform.new()
    arm_groups = {name: body_obj.vertex_groups.new(name=name).index for name in (
        'L_UpperArm', 'L_LowerArm', 'L_Hand', 'R_UpperArm', 'R_LowerArm', 'R_Hand')}

    def rigid_segment(created, name):
        for vertex in created['verts']:
            vertex[rigid_weights][arm_groups[name]] = 1.0

    # ── Torso (elongated box) ──
    torso_w = 0.38   # Width aligned with shoulder joints
    torso_d = 0.18   # Depth
    torso_bottom = 0.90
    torso_top = 1.42

    bmesh.ops.create_cube(bm, size=1.0,
        matrix=Matrix.Translation((0, 0, (torso_bottom + torso_top) / 2)) @
        Matrix.Diagonal((torso_w, torso_d, torso_top - torso_bottom, 1)).to_4x4()
    )

    # ── Head (sphere — larger with more geometry for shape keys) ──
    HC = Vector((0, 0, 1.58))       # head center
    HR = 0.12                        # head radius
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24,
        radius=HR,
        matrix=Matrix.Translation(HC))

    # ── Neck (cylinder approximation) ──
    neck_center = (0, 0, 1.475)
    bmesh.ops.create_cone(bm, segments=8,
        radius1=0.04, radius2=0.04, depth=0.08,
        matrix=Matrix.Translation(neck_center))

    # ── Arms (left and right) ──
    ARM_LEN_APPROX = 0.30
    for side in [1.0, -1.0]:  # 1.0 = left, -1.0 = right
        prefix = 'L' if side > 0 else 'R'
        # Upper arm
        ua_center = (side * 0.37, 0, 1.40)
        rigid_segment(bmesh.ops.create_cone(bm, segments=8, cap_ends=True,
            radius1=0.04, radius2=0.035, depth=ARM_LEN_APPROX,
            matrix=Matrix.Translation(ua_center) @
            Matrix.Rotation(math.pi / 2, 4, 'Y')), prefix + '_UpperArm')

        # Lower arm
        la_center = (side * 0.66, 0, 1.40)
        rigid_segment(bmesh.ops.create_cone(bm, segments=8, cap_ends=True,
            radius1=0.035, radius2=0.03, depth=0.28,
            matrix=Matrix.Translation(la_center) @
            Matrix.Rotation(math.pi / 2, 4, 'Y')), prefix + '_LowerArm')

        # Palm only. Separate articulated finger geometry is added below.
        rigid_segment(bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6,
            radius=0.04,
            matrix=Matrix.Translation((side * 0.84, 0, 1.40)) @
            Matrix.Diagonal((1.0, 1.0, 0.4, 1.0)).to_4x4()
        ), prefix + '_Hand')

    # ── Facial features (embedded in the mesh) ────────────────
    # All positioned relative to head center HC.
    # We track the face index ranges so we can assign materials later.
    face_count_before_features = len(bm.faces)

    # Tag faces for material assignment: store (start_face_idx, end_face_idx, material_name)
    face_material_ranges = []

    # --- Eyes (white spheres, slightly flattened) ---
    eye_y = 0.105    # Front of face (positive Y: after 180° Z armature rotation faces viewer)
    eye_z = 0.02     # Slightly above center
    eye_spacing = 0.04

    for sx in [1, -1]:
        start_f = len(bm.faces)
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8,
            radius=0.018,
            matrix=Matrix.Translation((
                HC.x + sx * eye_spacing,
                HC.y + eye_y,
                HC.z + eye_z,
            )) @ Matrix.Diagonal((1.0, 0.6, 1.0, 1.0)).to_4x4()
        )
        face_material_ranges.append((start_f, len(bm.faces), "EyeWhite"))

    # --- Irises / pupils (smaller, dark) ---
    for sx in [1, -1]:
        start_f = len(bm.faces)
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6,
            radius=0.009,
            matrix=Matrix.Translation((
                HC.x + sx * eye_spacing,
                HC.y + eye_y + 0.012,
                HC.z + eye_z,
            )) @ Matrix.Diagonal((1.0, 0.5, 1.0, 1.0)).to_4x4()
        )
        face_material_ranges.append((start_f, len(bm.faces), "EyeIris"))

    # --- Eyebrows (elongated flat cuboids) ---
    brow_z = 0.055
    brow_y = 0.10

    for sx in [1, -1]:
        start_f = len(bm.faces)
        bmesh.ops.create_cube(bm, size=1.0,
            matrix=Matrix.Translation((
                HC.x + sx * 0.04,
                HC.y + brow_y,
                HC.z + brow_z,
            )) @ Matrix.Diagonal((0.045, 0.008, 0.008, 1)).to_4x4()
        )
        face_material_ranges.append((start_f, len(bm.faces), "Eyebrow"))

    # --- Nose (small cone pointing forward) ---
    start_f = len(bm.faces)
    bmesh.ops.create_cone(bm, segments=8,
        radius1=0.015, radius2=0.004, depth=0.025,
        matrix=Matrix.Translation((HC.x, HC.y + 0.12, HC.z - 0.005)) @
        Matrix.Rotation(-math.pi / 2, 4, 'X')
    )
    face_material_ranges.append((start_f, len(bm.faces), "Skin"))

    # --- Mouth (upper and lower lip ellipses) ---
    for lip_label, z_off in [("upper", -0.045), ("lower", -0.06)]:
        start_f = len(bm.faces)
        bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=6,
            radius=0.018,
            matrix=Matrix.Translation((
                HC.x,
                HC.y + 0.105,
                HC.z + z_off,
            )) @ Matrix.Diagonal((1.6, 0.3, 0.25, 1.0)).to_4x4()
        )
        face_material_ranges.append((start_f, len(bm.faces), "Lip"))

    # ── Finalize mesh ─────────────────────────────────────────
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)

    bm.to_mesh(mesh)
    bm.free()

    mesh.update()

    # Apply smooth shading
    for poly in mesh.polygons:
        poly.use_smooth = True

    # ── Assign materials ──────────────────────────────────────
    # Material slots: 0=Skin, 1=Clothing, 2=EyeWhite, 3=EyeIris, 4=Eyebrow, 5=Lip
    body_obj.data.materials.append(skin_mat)        # 0
    body_obj.data.materials.append(cloth_mat)        # 1
    if eye_white_mat:
        body_obj.data.materials.append(eye_white_mat)  # 2
    if eye_iris_mat:
        body_obj.data.materials.append(eye_iris_mat)   # 3
    if eyebrow_mat:
        body_obj.data.materials.append(eyebrow_mat)    # 4
    if lip_mat:
        body_obj.data.materials.append(lip_mat)        # 5

    mat_name_to_idx = {mat.name: i for i, mat in enumerate(body_obj.data.materials)}

    # Default everything to skin
    for poly in mesh.polygons:
        poly.material_index = 0

    # Assign clothing material to torso faces
    for poly in mesh.polygons:
        center_z = sum(mesh.vertices[v].co.z for v in poly.vertices) / len(poly.vertices)
        center_x_abs = abs(sum(mesh.vertices[v].co.x for v in poly.vertices) / len(poly.vertices))
        if 0.90 < center_z < 1.42 and center_x_abs < 0.20:
            poly.material_index = 1  # Clothing

    # Assign face-feature materials by face index range
    for start_f, end_f, mat_name in face_material_ranges:
        idx = mat_name_to_idx.get(mat_name, 0)
        for fi in range(start_f, min(end_f, len(mesh.polygons))):
            mesh.polygons[fi].material_index = idx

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
    head_radius = 0.14  # Slightly larger than mesh radius to catch all verts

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
    # Scaled for head_radius=0.12 (entries pushed outward on the sphere)
    zone_offsets = {
        "brow_inner_L": Vector((0.025, 0.10, 0.05)),
        "brow_inner_R": Vector((-0.025, 0.10, 0.05)),
        "brow_mid_L": Vector((0.05, 0.09, 0.05)),
        "brow_mid_R": Vector((-0.05, 0.09, 0.05)),
        "brow_outer_L": Vector((0.075, 0.07, 0.04)),
        "brow_outer_R": Vector((-0.075, 0.07, 0.04)),
        "eyelid_upper_L": Vector((0.04, 0.10, 0.025)),
        "eyelid_upper_R": Vector((-0.04, 0.10, 0.025)),
        "eyelid_lower_L": Vector((0.04, 0.10, 0.0)),
        "eyelid_lower_R": Vector((-0.04, 0.10, 0.0)),
        "cheek_L": Vector((0.08, 0.07, -0.02)),
        "cheek_R": Vector((-0.08, 0.07, -0.02)),
        "nose_tip": Vector((0, 0.11, 0.0)),
        "mouth_upper": Vector((0, 0.10, -0.05)),
        "mouth_lower": Vector((0, 0.10, -0.07)),
        "mouth_corner_L": Vector((0.05, 0.09, -0.06)),
        "mouth_corner_R": Vector((-0.05, 0.09, -0.06)),
        "chin": Vector((0, 0.09, -0.10)),
        "jaw": Vector((0, 0.06, -0.11)),
    }

    if zone_name not in zone_offsets:
        return

    zone_center = head_center + zone_offsets[zone_name]
    zone_radius = 0.04  # Zone of influence — wide enough for visible deformation

    displacement = Vector((dx, dy, dz))

    for vi in head_verts:
        vert_co = mesh.vertices[vi].co
        dist = (vert_co - zone_center).length
        if dist < zone_radius:
            # Smooth falloff: full displacement at center, zero at edge
            weight = 1.0 - (dist / zone_radius)
            weight = weight * weight  # Quadratic falloff for smoothness
            shape_key.data[vi].co = vert_co + displacement * weight


def _point_to_segment_dist(p, a, b):
    """Distance from point p to line segment a-b (all Vector)."""
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    proj = a + ab * t
    return (p - proj).length


def parent_mesh_to_armature(body_obj, arm_obj):
    """
    Parent the body mesh to the armature with **manual** vertex weights.

    Blender's ARMATURE_AUTO (heat diffusion) fails on our disconnected
    primitive geometry — arm/hand segments are separate shapes, so heat
    can't flow across gaps, causing vertices to land on wrong bones.

    Instead we assign each vertex to the closest deform-bone segment,
    giving weight 1.0.  For vertices near joints we blend between the
    two adjacent bones so deformation is smooth.
    """
    if not HAS_BPY:
        return

    mesh = body_obj.data

    # ── Gather all deform bones with their rest-pose head/tail ──
    bone_segments = []   # [(bone_name, head_vec, tail_vec), ...]
    for bone in arm_obj.data.bones:
        if bone.use_deform:
            bone_segments.append((
                bone.name,
                Vector(bone.head_local),
                Vector(bone.tail_local),
            ))

    if not bone_segments:
        return

    # ── Create vertex groups for every deform bone ──
    for bname, _, _ in bone_segments:
        if bname not in body_obj.vertex_groups:
            body_obj.vertex_groups.new(name=bname)

    # ── Assign weights ──
    # For each vertex, find the two closest bone segments and blend.
    BLEND_RADIUS = 0.04   # Within this distance of a joint, blend 50/50

    for v in mesh.vertices:
        # Disconnected arm primitives have exact weights authored at creation.
        # Distance blending here would shrink or split wrists during IK poses.
        if any(group.weight > 0 for group in v.groups):
            continue
        vpos = Vector(v.co)

        # Compute distance to every bone segment
        dists = []
        for bname, head, tail in bone_segments:
            d = _point_to_segment_dist(vpos, head, tail)
            dists.append((d, bname))

        dists.sort(key=lambda x: x[0])

        best_d, best_bone = dists[0]

        if len(dists) > 1:
            second_d, second_bone = dists[1]
            gap = second_d - best_d

            if gap < BLEND_RADIUS and second_bone != best_bone:
                # Blend between the two closest bones
                # When gap=0 → equal weight; when gap=BLEND_RADIUS → all on best
                w2 = max(0.0, 1.0 - gap / BLEND_RADIUS) * 0.5
                w1 = 1.0 - w2
                vg1 = body_obj.vertex_groups[best_bone]
                vg2 = body_obj.vertex_groups[second_bone]
                vg1.add([v.index], w1, 'REPLACE')
                vg2.add([v.index], w2, 'REPLACE')
                continue

        # Single bone — full weight
        vg = body_obj.vertex_groups[best_bone]
        vg.add([v.index], 1.0, 'REPLACE')

    # ── Parent mesh to armature (without auto weights) ──
    bpy.ops.object.select_all(action='DESELECT')
    body_obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    # Use ARMATURE parent type without recalculating weights
    body_obj.parent = arm_obj
    modifier = body_obj.modifiers.get("Armature")
    if modifier is None:
        modifier = body_obj.modifiers.new(name="Armature", type='ARMATURE')
    modifier.object = arm_obj


def setup_pose_constraints(arm_obj):
    """
    Set up any necessary pose-mode settings on the armature.

    NOTE: Rotation-limit constraints have been intentionally removed.
    They triggered glTF "Baking animation because of unsupported
    constraints" for every constrained bone, which corrupted the
    exported animation.  The sign data already uses physically
    reasonable rotation values, so the limits are not needed.
    """
    if not HAS_BPY or arm_obj is None:
        return

    # Enter and exit pose mode to ensure the armature is properly
    # initialised for later animation.
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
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
    from character.human_avatar import build_human_body
    body_obj = build_human_body(skin_mat, cloth_mat, arm_obj)
    print("  [4/6] Body mesh created")

    # Step 5: Create facial shape keys
    create_face_shape_keys(body_obj)
    print(f"  [5/6] Shape keys created ({len(ALL_SHAPE_KEY_NAMES)} expressions)")

    # Step 6: Parent mesh to armature and setup constraints
    parent_mesh_to_armature(body_obj, arm_obj)
    create_articulated_fingers(arm_obj, skin_mat)
    setup_pose_constraints(arm_obj)
    print("  [6/6] Mesh parented to armature with auto weights")

    print("[SIGNiFy] Character build complete!")

    return {
        "armature": arm_obj,
        "body": body_obj,
    }


def create_articulated_fingers(armature, material):
    """Rigidly weight visible phalanx capsules to the existing finger bones."""
    mesh = bpy.data.meshes.new("SignerFingersMesh")
    obj = bpy.data.objects.new("SignerFingers", mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    deform = bm.verts.layers.deform.new()
    nails = bpy.data.materials.new('AvatarNails')
    nails.use_nodes = True
    shader = nails.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (.92, .75, .66, 1)
    shader.inputs['Roughness'].default_value = .42
    for bone in armature.data.bones:
        if not any(f"_{name}_" in bone.name for name in ("Thumb", "Index", "Middle", "Ring", "Pinky")):
            continue
        group = obj.vertex_groups.new(name=bone.name)
        axis = bone.tail_local - bone.head_local
        matrix = Matrix.Translation((bone.head_local + bone.tail_local) / 2) @ axis.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        segment = int(bone.name.rsplit('_', 1)[1])
        radius = {1: .0082, 2: .0072, 3: .0062}[segment]
        created = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=radius, radius2=radius * .9, depth=axis.length, matrix=matrix)
        for vertex in created['verts']:
            vertex[deform][group.index] = 1.0
        for point, cap_radius in [(bone.head_local, radius), (bone.tail_local, radius * .9)]:
            cap = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=cap_radius, matrix=Matrix.Translation(point))
            for vertex in cap['verts']:
                vertex[deform][group.index] = 1.0
        if segment == 3:
            before = set(bm.faces)
            center = bone.tail_local - axis.normalized() * .007 + Vector((0, 0, -radius * .88))
            nail = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1,
                matrix=Matrix.Translation(center) @ Matrix.Diagonal((.008, .0048, .0014, 1)))
            for vertex in nail['verts']:
                vertex[deform][group.index] = 1.0
            for face in set(bm.faces) - before:
                face.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    mesh.materials.append(nails)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    obj.parent = armature
    obj.modifiers.new("Armature", 'ARMATURE').object = armature
    return obj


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
