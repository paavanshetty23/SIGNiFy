"""Bake two-bone wrist placement without exported IK constraints.

Reference motions are manually reconstructed candidates. This solves rig
geometry only and does not verify sign-language correctness.
"""
import math


def apply_reference_arm(armature, pose, side, frame):
    import bpy
    from mathutils import Vector, Matrix

    prefix = "L" if side == "left" else "R"
    shoulder_bone = armature.pose.bones.get(f"{prefix}_Shoulder")
    upper, lower, hand = [armature.pose.bones[f"{prefix}_{part}"] for part in ("UpperArm", "LowerArm", "Hand")]
    target = Vector(pose.wrist_target)

    # Subtle clavicle lift when signing at chest/face/forehead height for natural posture.
    if shoulder_bone is not None:
        lift = max(0.0, min(0.18, (target.z - 1.32) * 0.45))
        sign_dir = 1.0 if side == "left" else -1.0
        shoulder_bone.rotation_mode = "XYZ"
        shoulder_bone.rotation_euler = (0.0, 0.0, sign_dir * lift)
        shoulder_bone.keyframe_insert(data_path="rotation_euler", frame=frame)

    bpy.context.view_layer.update()
    shoulder = upper.head.copy()
    direction = target - shoulder
    distance = max(direction.length, 0.001)
    direction.normalize()
    first, second = upper.bone.length, lower.bone.length
    distance = min(max(distance, abs(first - second) + 0.001), first + second - 0.001)
    target = shoulder + direction * distance
    along = (first * first - second * second + distance * distance) / (2 * distance)
    height = math.sqrt(max(0.0, first * first - along * along))
    # Elbows bend down and slightly outward, avoiding inward elbow flips.
    pole = Vector(pose.elbow_pole or (0.7 if side == "left" else -0.7, 0.5, -0.8))
    perpendicular = pole - direction * pole.dot(direction)
    if perpendicular.length < 0.001:
        perpendicular = Vector((0, 1, 0)).cross(direction)
    elbow = shoulder + direction * along + perpendicular.normalized() * height

    def orient(bone, head, tail, normal):
        y_axis = (tail - head).normalized()
        z_axis = Vector(normal)
        z_axis -= y_axis * z_axis.dot(y_axis)
        if z_axis.length < 0.001:
            z_axis = y_axis.cross(Vector((1, 0, 0)))
            if z_axis.length < 0.001:
                z_axis = y_axis.cross(Vector((0, 1, 0)))
        z_axis.normalize()
        x_axis = y_axis.cross(z_axis).normalized()
        matrix = Matrix((x_axis, y_axis, z_axis)).transposed().to_4x4()
        matrix.translation = head
        bone.rotation_mode = "QUATERNION"
        previous = bone.rotation_quaternion.copy()
        bone.matrix = matrix
        bpy.context.view_layer.update()
        # q and -q describe the same rotation, but interpolating their components
        # across opposite hemispheres can collapse through zero and visibly snap.
        if bone.rotation_quaternion.dot(previous) < 0:
            bone.rotation_quaternion.negate()
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)

    # Use the elbow bend plane for roll. A fixed world normal becomes parallel
    # to a raised arm and causes a sudden 180-degree roll through that alignment.
    bend_normal = direction.cross(perpendicular).normalized()
    orient(upper, shoulder, elbow, bend_normal)
    orient(lower, elbow, target, bend_normal)
    orient(hand, target, target + Vector(pose.finger_direction or (0, 0, 1)), pose.palm_normal or (0, 1, 0))
    error = (hand.head - target).length
    if error > .005:
        raise RuntimeError(f"Wrist placement error for {side}: {error:.4f} m")
    return error
