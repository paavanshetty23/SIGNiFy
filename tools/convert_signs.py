"""Convert tracked clips into sign motion files, with no per-sign code.

  python tools/convert_signs.py              # every track
  python tools/convert_signs.py hello my     # selected clips

Reads data/auto-motion/tracks, writes models/signs/motions/auto. Needs numpy only.
Depth comes from a single camera and is an estimate. Output is always marked
unreviewed: a good score means the motion matches the video, not that the sign
is correct ISL.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'models'))
sys.path.insert(0, str(ROOT / 'tools'))
from signs.motion_files import MOTIONS, SCHEMA, slug, validate  # noqa: E402
from face_expressions import expressions, load_faces  # noqa: E402
from track_signs import load_track  # noqa: E402

VERSION = 'auto-v5'
SAMPLE_HZ = 15
# Rig measurements (rig_definition.py and the calibrated face anchors in reference_signs.py).
SHOULDER_Z, SHOULDER_SPAN, SHOULDER_X = 1.40, .44, .22
REACH = .30 + .28 - .01
# The avatar has broad shoulders but a short torso and small hands. Across the 87 reference
# clips, matching hand length needs 0.64 and matching shoulder-to-hip needs 0.71.
SIGNING_SPACE = .68
# Fixes chosen by comparing a sign with its video, listed by clip name.
CORRECTIONS = json.loads((MOTIONS / 'corrections.json').read_text(encoding='utf-8'))['clips']
# Chin and face width follow the displayed avatar, measured from its face mesh.
FACE_Z = {'chin': 1.49, 'mouth': 1.527, 'eyes': 1.586, 'forehead': 1.65}
FACE_HALF_WIDTH = .105
FACE_SURFACE_Y, CHEST_SURFACE_Y = .105, .13
PALM_LENGTH, FINGER_LENGTH = .081, .07
# Wrist to wrist when two flat palms touch on the displayed avatar.
PALM_GAP = .042
REST = {'right': {'wrist': (.30, .08, .91), 'direction': (0, .18, -.98), 'palm': (-1, 0, 0), 'elbow': (.55, -.45, -.7)},
        'left': {'wrist': (-.30, .08, .91), 'direction': (0, .18, -.98), 'palm': (1, 0, 0), 'elbow': (-.55, -.45, -.7)}}
RELAXED = np.array([(.15, 0, .2), (.2, 0, 0), (.1, 0, 0)] + [(.4, 0, 0), (.3, 0, 0), (.2, 0, 0)] * 4)
CHAINS = [(1, 2, 3, 4), (5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20)]


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def gaussian(values, sigma):
    """Smooth along time with edge renormalisation."""
    radius = max(1, int(3 * sigma))
    kernel = np.exp(-.5 * (np.arange(-radius, radius + 1) / sigma) ** 2)
    flat = values.reshape(len(values), -1)
    weight = np.convolve(np.ones(len(flat)), kernel, 'same') if len(flat) >= len(kernel) else None
    if weight is None:
        return values
    return np.stack([np.convolve(flat[:, i], kernel, 'same') / weight for i in range(flat.shape[1])], 1).reshape(values.shape)


def fill(values, present):
    """Interpolate missing frames linearly; hold the ends."""
    index = np.arange(len(values))
    flat = values.reshape(len(values), -1)
    return np.stack([np.interp(index, index[present], flat[present, i]) for i in range(flat.shape[1])], 1).reshape(values.shape)


def drop_spikes(values, present, limit):
    """Withhold single samples that leap away and straight back."""
    present = present.copy()
    good = np.flatnonzero(present)
    for a, b, c in zip(good, good[1:], good[2:]):
        if c - a <= 6 and min(np.linalg.norm(values[b] - values[a]), np.linalg.norm(values[c] - values[b])) > limit > np.linalg.norm(values[c] - values[a]):
            present[b] = False
    return present


def drop_turns(direction, palm, present, reach=4, limit=55):
    """Withhold brief whole-hand flips that disagree with the frames around them."""
    present = present.copy()
    frames = np.stack([np.cross(direction, palm), direction, palm], -1)
    for _ in range(2):
        good = np.flatnonzero(present)
        bad = []
        for i in good:
            near = good[(np.abs(good - i) <= reach) & (good != i)]
            if len(near) < 3:
                continue
            u, _, vt = np.linalg.svd(frames[near].sum(0))
            mean = u @ np.diag([1, 1, np.linalg.det(u @ vt)]) @ vt
            turn = np.degrees(np.arccos(np.clip((np.trace(mean.T @ frames[i]) - 1) / 2, -1, 1)))
            if turn > limit:
                bad.append(i)
        # A long disagreement is real movement; only short bursts are errors.
        bursts = np.split(np.array(bad, int), np.flatnonzero(np.diff(bad) > 1) + 1) if bad else []
        for burst in bursts:
            if len(burst) <= 3:
                present[burst] = False
    return present


def smooth_axes(direction, palm, fps, limit=22):
    """Smooth hand orientation, widening the filter only where the turn is too fast."""
    frames = np.stack([np.cross(direction, palm), direction, palm], -1)

    def average(sigma):
        u, _, vt = np.linalg.svd(gaussian(frames, sigma))
        sign = np.linalg.det(u @ vt)
        u[:, :, 2] *= sign[:, None]
        return u @ vt
    result = average(1.2)
    for sigma in (1.8, 2.6, 3.6):
        turn = np.zeros(len(frames))
        cosine = (np.einsum('fij,fij->f', result[1:], result[:-1]) - 1) / 2
        turn[1:] = np.degrees(np.arccos(np.clip(cosine, -1, 1))) * fps / 30
        fast = np.convolve(turn > limit, np.ones(7), 'same') > 0
        if not fast.any():
            break
        weight = gaussian(fast.astype(float), 1.5)[:, None, None]
        u, _, vt = np.linalg.svd(result * (1 - weight) + average(sigma) * weight)
        u[:, :, 2] *= np.linalg.det(u @ vt)[:, None]
        result = u @ vt
    return unit(result[..., 1]), unit(result[..., 2])


def hand_axes(world, side):
    """Finger direction and outward palm normal in rig coordinates."""
    points = np.stack([-world[..., 0], -world[..., 2], -world[..., 1]], -1)
    direction = unit(points[:, 9] - points[:, 0])
    across = points[:, 17] - points[:, 5]
    palm = np.cross(direction, across) * (1 if side == 'right' else -1)
    return points, direction, unit(palm - direction * (palm * direction).sum(-1, keepdims=True))


def to_bone_axes(direction, palm):
    """Turn the wrist-to-knuckle direction into the rig's hand bone direction.

    The rig's middle knuckle sits 15 mm toward the palm from the bone, so using the
    tracked direction directly tips every hand about 10 degrees toward its palm.
    """
    tilt = np.arctan2(BASES[2][2], BASES[2][1])
    return unit(direction * np.cos(tilt) - palm * np.sin(tilt)), unit(palm * np.cos(tilt) + direction * np.sin(tilt))


def drop_doubtful(frames, side, present, direction, palm, reach=6, limit=45):
    """Withhold low-confidence detections that contradict confident ones close by.

    Hands seen edge-on or partly hidden can come back flipped, with a low score.
    """
    score = np.array([f[side]['score'] if f[side] and f[side]['handedness_agrees'] else .3 for f in frames])
    sure = np.flatnonzero(present & (score >= .85))
    present = present.copy()
    axes = np.stack([np.cross(direction, palm), direction, palm], -1)
    for i in np.flatnonzero(present & (score < .8)):
        near = sure[np.abs(sure - i) <= reach]
        if len(near) < 2:
            continue
        turns = np.degrees(np.arccos(np.clip((np.einsum('nij,ij->n', axes[near], axes[i]) - 1) / 2, -1, 1)))
        present[i] = turns.min() <= limit
    return present


def finger_angles(points, direction, palm, side):
    """Joint angles for the rig's X-flexion / Z-lateral finger convention."""
    lateral = np.cross(direction, palm)
    basis = np.stack([lateral, direction, palm], -1)
    local = np.einsum('fji,fpj->fpi', basis, points - points[:, :1])
    if side == 'left':
        local[..., 0] *= -1  # The animator mirrors the opposite hand.
    result = np.zeros((len(points), 15, 3))
    for finger, chain in enumerate(CHAINS):
        previous = np.repeat(np.eye(3)[None], len(points), 0)
        # Long fingers start at the knuckle; the thumb starts at its wrist-side joint.
        for joint, (a, b) in enumerate(zip(chain, chain[1:])):
            segment = np.einsum('fji,fj->fi', previous, unit(local[:, b] - local[:, a]))
            hinge = finger > 0 and joint > 0
            x, y, z = segment.T
            if hinge:
                flex, side_angle = np.arctan2(z, y), np.zeros(len(x))
            else:
                flex = np.arctan2(z, np.hypot(x, y))
                side_angle = np.arctan2(-x, y)
                folded = y < 0
                if finger > 0:  # A knuckle past 90 degrees is flexion, not a sideways turn.
                    flex = np.where(folded, np.where(z >= 0, np.pi - flex, flex), flex)
                    side_angle = np.where(folded | (np.abs(flex) > 1.2), 0, side_angle)
            low, high = (-.9, 1.6) if finger == 0 else (-.25, 1.75)
            flex = np.clip(flex, low, high)
            side_angle = np.clip(side_angle, -1.2 if finger == 0 else -.4, 1.2 if finger == 0 else .4)
            result[:, 3 * finger + joint, 0], result[:, 3 * finger + joint, 2] = flex, side_angle
            cx, sx, cz, sz = np.cos(flex), np.sin(flex), np.cos(side_angle), np.sin(side_angle)
            zero, one = np.zeros(len(x)), np.ones(len(x))
            rx = np.stack([np.stack([one, zero, zero], -1), np.stack([zero, cx, -sx], -1), np.stack([zero, sx, cx], -1)], -2)
            rz = np.stack([np.stack([cz, -sz, zero], -1), np.stack([sz, cz, zero], -1), np.stack([zero, zero, one], -1)], -2)
            previous = previous @ rz @ rx
    return result


def close_fists(angles, points):
    """Complete folds the tracker leaves half open, and wrap the thumb when it rests on the fingers."""
    angles = angles.copy()
    bends = angles[:, 3:, 0].reshape(len(angles), 4, 3)
    folded = np.clip((bends[:, :, 1] - .75) / .5, 0, 1)
    # In a fist some fingers are hidden and tracked half open. When every finger is
    # strongly bent overall, treat the hand as one fist instead of four guesses.
    curl = np.clip((bends.sum(2) - 1.6) / .5, 0, 1) * np.clip((bends[:, :, 1] - .3) / .3, 0, 1)
    # Flat fingers folded only at the knuckle (MEET) are not a fist.
    fist = curl.min(1, keepdims=True) * np.clip((bends[:, :, 1].mean(1, keepdims=True) - .70) / .12, 0, 1)
    folded = np.maximum(folded, fist)
    bends[:, :, 0] += fist * np.maximum(1.15 - bends[:, :, 0], 0) * .8
    bends[:, :, 1] += folded * np.maximum(1.45 - bends[:, :, 1], 0) * .8
    bends[:, :, 2] += folded * np.maximum(.95 - bends[:, :, 2], 0) * .8
    angles[:, 3:, 0] = bends.reshape(len(angles), 12)
    # Distance from the thumb tip to the folded index and middle fingers, in metres.
    pads = points[:, [6, 7, 10, 11]]
    gap = np.linalg.norm(pads - points[:, 4:5], axis=-1).min(1)
    wrap = np.clip((.045 + .015 * fist[:, 0] - gap) / .02, 0, 1) * folded[:, :2].min(1)
    fist_thumb = np.array([(-.35, 0, .54), (2.0, 0, 0), (0, 0, 0)])
    angles[:, :3] = angles[:, :3] * (1 - wrap[:, None, None]) + fist_thumb * wrap[:, None, None]
    return angles


# Rig finger bases in the hand frame: lateral, along the fingers, toward the palm.
BASES = np.array([(.04, .055, 0), (.03, .081, .01), (.01, .081, .015), (-.01, .081, .01), (-.03, .081, .005)])


def rig_joints(direction, palm, angles, side):
    """The avatar's 21 hand joints relative to its wrist, for every frame."""
    direction = unit(direction)
    palm = unit(palm - direction * (palm * direction).sum(-1, keepdims=True))
    basis = np.stack([np.cross(direction, palm), direction, palm], -1)
    mirror = np.array([1 if side == 'right' else -1, 1, 1])
    count = len(direction)
    joints = np.zeros((count, 21, 3))
    c, s = np.cos(angles), np.sin(angles)
    zero, one = np.zeros(count), np.ones(count)
    for finger, chain in enumerate(CHAINS):
        point, rotation = np.repeat(BASES[finger][None], count, 0), np.repeat(np.eye(3)[None], count, 0)
        joints[:, chain[0]] = point * mirror
        length = (.09 if finger == 0 else .07) / 3
        for joint in range(3):
            (cx, cy, cz), (sx, sy, sz) = c[:, 3 * finger + joint].T, s[:, 3 * finger + joint].T
            x = np.stack([np.stack([one, zero, zero], -1), np.stack([zero, cx, -sx], -1), np.stack([zero, sx, cx], -1)], -2)
            y = np.stack([np.stack([cy, zero, sy], -1), np.stack([zero, one, zero], -1), np.stack([-sy, zero, cy], -1)], -2)
            z = np.stack([np.stack([cz, -sz, zero], -1), np.stack([sz, cz, zero], -1), np.stack([zero, zero, one], -1)], -2)
            rotation = rotation @ z @ y @ x
            point = point + rotation[:, :, 1] * length
            joints[:, chain[joint + 1]] = point * mirror
    return np.einsum('fij,fpj->fpi', basis, joints)


def calm(direction, palm, angles, fps, hand_limit=28, finger_limit=36):
    """Spread any remaining sudden turn over neighbouring frames. Limits are degrees per 1/30 s."""
    def blend(values, fast, sigma):
        weight = gaussian(fast.astype(float), sigma / 2)
        weight = np.clip(weight * 1.5, 0, 1).reshape(-1, *[1] * (values.ndim - 1))
        return values * (1 - weight) + gaussian(values, sigma) * weight

    def spread(fast):
        return np.convolve(fast, np.ones(7), 'same') > 0
    for sigma in (1.5, 2, 2.5, 3, 3.5, 4):
        frames = np.stack([np.cross(direction, palm), direction, palm], -1)
        cosine = (np.einsum('fij,fij->f', frames[1:], frames[:-1]) - 1) / 2
        turn = np.concatenate([[0], np.degrees(np.arccos(np.clip(cosine, -1, 1)))]) * fps / 30
        # A fingertip turns by the sum of the bends along its finger.
        bend = np.abs(np.diff(angles[..., 0].reshape(len(angles), 5, 3), axis=0, prepend=angles[:1, :, 0].reshape(1, 5, 3)))
        curl = np.degrees(bend.sum(2).max(1)) * fps / 30
        if turn.max() <= hand_limit and curl.max() + turn.max() * .5 <= finger_limit + hand_limit * .5:
            break
        if turn.max() > hand_limit:
            u, _, vt = np.linalg.svd(blend(frames, spread(turn > hand_limit), sigma))
            u[:, :, 2] *= np.linalg.det(u @ vt)[:, None]
            frames = u @ vt
            direction, palm = unit(frames[..., 1]), unit(frames[..., 2])
        angles = blend(angles, spread(curl + turn * .5 > finger_limit), sigma)
    return direction, palm, angles


class Body:
    """Per-clip camera to rig mapping, anchored on shoulders and face."""

    def __init__(self, track):
        self.size = np.array([track['width'], track['height']], float)
        frames = track['frames']
        self.count = len(frames)
        ok = np.array([bool(f['pose']) and min(f['pose'][11][3], f['pose'][12][3]) > .6 for f in frames])
        if ok.mean() < .6:
            raise ValueError('Shoulders are not visible in enough frames')
        self.pose = fill(np.array([f['pose'] if f['pose'] else np.zeros((33, 4)) for f in frames], float), ok)
        self.world = fill(np.array([f['pose_world'] if f['pose_world'] else np.zeros((33, 4)) for f in frames], float),
                          np.array([bool(f['pose_world']) for f in frames]))
        self.pixels = gaussian(self.pose[..., :2] * self.size, 1.0)
        shoulders = self.pixels[:, [12, 11]]
        self.span = np.median(np.linalg.norm(shoulders[:, 0] - shoulders[:, 1], axis=1))
        self.scale = SHOULDER_SPAN / self.span
        self.centre = gaussian(shoulders.mean(1), 4.0)
        seen = np.array([f['face'] is not None for f in frames])
        self.has_face = seen.mean() > .3
        if self.has_face:
            names = list(next(f['face'] for f in frames if f['face']))
            raw = np.array([[f['face'][n][:2] for n in names] if f['face'] else np.zeros((len(names), 2)) for f in frames], float)
            face = gaussian(fill(raw, seen) * self.size, 1.0)
            self.face = {n: face[:, i] for i, n in enumerate(names)}
        else:
            nose, eyes, mouth = self.pixels[:, 0], self.pixels[:, [2, 5]].mean(1), self.pixels[:, [9, 10]].mean(1)
            self.face = {'nose': nose, 'lip_top': mouth, 'lip_bottom': mouth, 'eye_right': self.pixels[:, 5], 'eye_left': self.pixels[:, 2],
                         'chin': mouth + (mouth - nose), 'forehead': eyes - (mouth - eyes) * .9,
                         'side_right': self.pixels[:, 8], 'side_left': self.pixels[:, 7]}
        f = self.face
        rows = [f['chin'], (f['lip_top'] + f['lip_bottom']) / 2, (f['eye_right'] + f['eye_left']) / 2, f['forehead']]
        self.anchors_y = np.stack([r[:, 1] for r in rows], 1)
        self.anchors_x = np.stack([r[:, 0] for r in rows], 1)

    def to_rig(self, pixels):
        """Image points (frames, 2) to rig X and Z. Face heights land on the avatar's own face."""
        x = -(pixels[:, 0] - self.centre[:, 0]) * self.scale
        # Compress inside the shoulders so hands can meet; keep full reach outside them.
        x = np.sign(x) * (np.minimum(np.abs(x), SHOULDER_X) * SIGNING_SPACE + np.maximum(np.abs(x) - SHOULDER_X, 0))
        z = SHOULDER_Z - (pixels[:, 1] - self.centre[:, 1]) * self.scale * SIGNING_SPACE
        # Beside the head, measure from the face itself so ears, cheeks and temples stay distinct.
        middle = (self.face['side_left'][:, 0] + self.face['side_right'][:, 0]) / 2
        half = np.maximum(np.abs(self.face['side_left'][:, 0] - self.face['side_right'][:, 0]) / 2, self.span * .12)
        across = -(pixels[:, 0] - middle) / half
        level = np.clip((self.centre[:, 1] - pixels[:, 1]) / np.maximum(self.centre[:, 1] - self.anchors_y[:, 0], 1), 0, 1)
        beside = level * np.clip((2.6 - np.abs(across)) / 1.2, 0, 1)
        x = x * (1 - beside) + across * FACE_HALF_WIDTH * beside
        targets = np.array(list(FACE_Z.values()))
        for i in range(len(pixels)):
            rows, y = self.anchors_y[i], pixels[i, 1]
            if y < self.centre[i, 1] and np.all(np.diff(rows) < 0) and rows[0] < self.centre[i, 1]:
                heights = np.concatenate([[self.centre[i, 1]], rows])
                if y >= rows[-1]:
                    z[i] = np.interp(-y, -heights, np.concatenate([[SHOULDER_Z], targets]))
                else:
                    z[i] = targets[-1] + (rows[-1] - y) * self.scale * SIGNING_SPACE
        return np.stack([x, z], 1)

    def face_distance(self, pixels):
        """Distance to the face oval in face-half-widths; 1 is its edge."""
        width = np.maximum(np.abs(self.face['side_left'][:, 0] - self.face['side_right'][:, 0]) / 2, self.span * .12)
        middle = (self.face['forehead'] + self.face['chin']) / 2
        height = np.maximum(np.linalg.norm(self.face['forehead'] - self.face['chin'], axis=1) / 2, width)
        return np.hypot((pixels[:, 0] - middle[:, 0]) / width, (pixels[:, 1] - middle[:, 1]) / height)

    def head(self):
        """Bow, yaw and roll relative to the clip's own neutral pose."""
        eyes = self.face['eye_left'] - self.face['eye_right']
        roll = np.arctan2(eyes[:, 1], eyes[:, 0])
        width = np.maximum(np.linalg.norm(self.face['side_left'] - self.face['side_right'], axis=1), 1)
        middle = (self.face['side_left'] + self.face['side_right']) / 2
        yaw = (self.face['nose'][:, 0] - middle[:, 0]) / width * 1.8
        bow = (self.face['nose'][:, 1] - middle[:, 1]) / width * 1.4
        quiet = np.arange(self.count)
        quiet = (quiet < self.count * .15) | (quiet > self.count * .85)
        # Positive roll tips the head toward the performer's left, as in SLEEP.
        values = np.stack([np.clip(bow - np.median(bow[quiet]), -.25, .25), np.clip(yaw - np.median(yaw[quiet]), -.35, .35),
                           np.clip(roll - np.median(roll[quiet]), -.45, .45)], 1)
        return gaussian(values, 1.5)


def point_at_camera(direction, palm, angles):
    """One camera cannot measure a finger aimed at it, so listed signs get it straightened."""
    direction = np.broadcast_to([0., 1., 0.], direction.shape).copy()
    angles = angles.copy()
    angles[:, 3:6] = 0
    return direction, unit(palm - direction * (palm * direction).sum(-1, keepdims=True)), angles


def convert_hand(track, body, side):
    frames, n = track['frames'], body.count
    present = np.array([f[side] is not None for f in frames])
    pose_wrist = body.pixels[:, 16 if side == 'right' else 15]
    visible = body.pose[:, 16 if side == 'right' else 15, 3] > .5
    if present.sum() < 4:
        return None
    image = np.array([f[side]['image'] if f[side] else np.zeros((21, 2)) for f in frames], float) * body.size
    world = np.array([f[side]['world'] if f[side] else np.zeros((21, 3)) for f in frames], float)
    # A right hand read as a left hand (or the reverse) comes back mirrored in depth.
    mirrored = np.array([f[side] is not None and not f[side]['handedness_agrees'] for f in frames])
    world[mirrored, :, 2] *= -1
    present = drop_spikes(image[:, 0], present, body.span * .3)
    points, direction, palm = hand_axes(world, side)
    direction, palm = to_bone_axes(direction, palm)
    present = drop_doubtful(frames, side, present, direction, palm)
    present = drop_turns(direction, palm, present)
    if present.sum() < 4:
        return None
    angles = finger_angles(points, direction, palm, side)
    detected = present.copy()
    # When the hand detector drops out, the body tracker still knows the wrist.
    offset = fill(image[:, 0] - pose_wrist, present)
    wrist_pixels = np.where(present[:, None], image[:, 0], pose_wrist + offset * .5)
    usable = present | (visible & (pose_wrist[:, 1] < body.size[1] * .98))
    wrist_pixels = gaussian(fill(wrist_pixels, usable), 1.0)
    tip = image[:, [8, 12]].mean(1)
    reach = image[:, [4, 8, 12, 16, 20]]
    distance = np.stack([body.face_distance(reach[:, k]) for k in range(5)], 1)
    nearest = np.where(present, distance.argmin(1), 0)
    direction, palm = fill(direction, present), fill(palm, present)
    direction = unit(direction)
    palm = unit(palm - direction * (palm * direction).sum(-1, keepdims=True))
    direction, palm = smooth_axes(direction, palm, track['fps'])
    angles = fill(close_fists(angles, points), present)
    # Drop single-frame glitches first, so that quick finger movement needs little smoothing.
    around = np.pad(angles, ((1, 1), (0, 0), (0, 0)), 'edge')
    angles = gaussian(np.median([around[:-2], around[1:-1], around[2:]], 0), .8)
    if 'point_at_camera' in CORRECTIONS.get(track['clip'], []):
        direction, palm, angles = point_at_camera(direction, palm, angles)
    # Remove tracker bias near straight so flat hands look flat.
    flex = angles[:, 3:, 0]
    angles[:, 3:, 0] = np.sign(flex) * np.maximum(np.abs(flex) - .08, 0) * 1.05

    xz = body.to_rig(wrist_pixels)
    # Depth: follow the tracked arm in 3D using the avatar's own arm lengths.
    s, e, w = (12, 14, 16) if side == 'right' else (11, 13, 15)
    arm = np.stack([-body.world[..., 0], -body.world[..., 2], -body.world[..., 1]], -1)
    upper, lower = unit(arm[:, e] - arm[:, s]), unit(arm[:, w] - arm[:, e])
    # The tracker's own depth pushes arms too far forward. How short each arm segment looks
    # is better evidence: a forearm seen at full length is not pointing at the camera.
    joints = [body.pixels[:, k] for k in (s, e, w)]
    seen = [np.linalg.norm(q - p, axis=1) * body.scale for p, q in zip(joints, joints[1:])]
    shown = body.pose[:, w, 3] > .5
    longest = [np.percentile(v[shown] if shown.any() else v, 95) for v in seen]
    longest[0] = max(.34, longest[0])
    longest[1] = np.clip(longest[1], .8 * longest[0], longest[0])
    # The last 5% of apparent length is measurement noise, not a turn toward the camera.
    ahead = [np.sqrt(np.clip(1 - np.clip(v / (.95 * f), 0, 1) ** 2, 0, 1)) * np.tanh(part[:, 1] / .15) for v, f, part in zip(seen, longest, (upper, lower))]
    depth = gaussian(ahead[0] * .30 + ahead[1] * .28, 2.0)
    depth = np.clip(depth, .08, .50)
    # Where the signer's elbow points, away from the shoulder-to-wrist line.
    reach_line = unit(arm[:, w] - arm[:, s])
    bend = arm[:, e] - arm[:, s]
    bend = bend - reach_line * (bend * reach_line).sum(-1, keepdims=True)
    size = np.linalg.norm(bend, axis=1, keepdims=True)
    side_sign = 1 if side == 'right' else -1
    usual = unit(np.array([.7 * side_sign, .3, -.9]))
    # A nearly straight arm says little about the elbow, so lean on the usual pose there.
    trust = np.clip((size - .03) / .07, 0, 1) * np.clip(body.pose[:, e, 3:4] * 1.5 - .5, 0, 1)
    elbow = unit(bend) * trust + usual * (1 - trust * .75)
    # Elbows do not point inward across the body or far above the arm.
    elbow[:, 0] = side_sign * np.maximum(elbow[:, 0] * side_sign, .12)
    elbow[:, 2] = np.minimum(elbow[:, 2], .15)
    elbow = unit(gaussian(elbow, 2.5))
    # The body tracker shortens arms that point at the camera; the hand's own direction does not.
    forward = np.clip((direction[:, 1] - .6) / .35, 0, 1) * np.clip((ahead[1] - .6) / .3, 0, 1)
    depth = gaussian(np.clip(depth + .10 * forward, .10, .52), 2.0)

    # Contact: put the nearest fingertip, not the wrist, on the matching part of the face.
    contact = np.zeros(n)
    basis = np.stack([np.cross(direction, palm), direction, palm], -1)
    closest = fill(distance.min(1), present)
    head_front = -body.world[:, 0, 2]
    wrist_front = -body.world[:, w, 2]
    tip_reach = gaussian(np.stack([fill(tip[:, 0], present), fill(tip[:, 1], present)], 1), 1.0)
    chosen = fill(reach[np.arange(n), nearest], present)
    target = body.to_rig(chosen)
    # Exact position of that same fingertip on the avatar's hand, relative to its wrist.
    tips = rig_joints(direction, palm, angles, side)[:, [4, 8, 12, 16, 20]]
    vector = tips[np.arange(n), nearest]
    near = np.clip((1.45 - closest) / .45, 0, 1)
    # A fingertip aimed at the camera is pointing, not touching the face.
    aim = fill(unit(points[np.arange(n), np.array([4, 8, 12, 16, 20])[nearest]] - points[:, 0])[:, 1:2], present)[:, 0]
    near *= 1 - np.clip((aim - .48) / .17, 0, 1)
    contact = gaussian(near * present.astype(float), 1.5)
    aligned = np.stack([target[:, 0] - vector[:, 0], FACE_SURFACE_Y + .015 - vector[:, 1], target[:, 1] - vector[:, 2]], 1)
    # The side of the head curves away from the camera.
    aligned[:, 1] -= .06 * np.clip((np.abs(target[:, 0]) - .06) / .05, 0, 1)
    aligned[:, 1] = np.clip(aligned[:, 1], .05, .32)
    aligned = gaussian(aligned, 1.2)
    wrist = np.stack([xz[:, 0], depth, xz[:, 1]], 1)
    wrist = wrist * (1 - contact[:, None]) + aligned * contact[:, None]
    # Keep hands in front of the torso surface.
    over_torso = (np.abs(wrist[:, 0]) < .20) & (wrist[:, 2] < 1.42)
    tip_y = wrist[:, 1] + tips[..., 1].min(1).clip(max=0)
    wrist[:, 1] += np.where(over_torso, np.maximum(CHEST_SURFACE_Y + .02 - np.minimum(tip_y, wrist[:, 1]), 0), 0)
    raised = xz[:, 1] > 1.05
    return {'wrist': wrist, 'direction': direction, 'palm': palm, 'angles': angles, 'raised': raised & usable, 'detected': detected,
            'hidden': np.array([bool(f.get(side + '_hidden')) for f in frames]),
            'seen': detected & np.array([bool(f[side]) and not f[side].get('guessed') for f in frames]),
            'contact': contact, 'pixels': wrist_pixels, 'image': image, 'chosen': chosen, 'tip': tip_reach, 'basis': basis, 'elbow': elbow,
            'front': wrist_front - head_front}


def join_hands(hands, body):
    """When the hands meet in the image, bring them to a shared depth without overlap."""
    right, left = hands['right'], hands['left']
    gap = np.full(body.count, 9.0)
    both = right['detected'] & left['detected']
    for i in np.flatnonzero(both):
        gap[i] = np.linalg.norm(right['image'][i][:, None] - left['image'][i][None], axis=-1).min() / body.span
    if both.sum() < 3:
        return np.zeros(body.count)
    gap = fill(gap, both)
    together = np.clip((.16 - gap) / .10, 0, 1)
    # Never pull hands together in frames where the video shows them well apart.
    together = np.minimum(gaussian(together, 1.5), np.clip((.30 - gap) / .12, 0, 1)) * (right['raised'] & left['raised'])
    # Find which joints touch in the image, then close the same gap on the avatar.
    joints = [rig_joints(h['direction'], h['palm'], h['angles'], side) + h['wrist'][:, None] for h, side in ((right, 'right'), (left, 'left'))]
    shift = np.zeros((body.count, 3))
    for i in np.flatnonzero(both & (together > .05)):
        distance = np.linalg.norm(right['image'][i][:, None] - left['image'][i][None], axis=-1) / body.span
        weight = np.exp(-((distance - distance.min()) / .05) ** 2)
        weight /= weight.sum()
        shift[i] = (weight[..., None] * (joints[1][i][None] - joints[0][i][:, None])).sum((0, 1))
    usable = both & (together > .05)
    if usable.sum() < 3:
        return np.zeros(body.count)
    shift = gaussian(fill(shift, usable), 2.0)
    length = np.linalg.norm(shift, axis=1, keepdims=True)
    # Stop one finger-thickness short so the hands meet instead of merging.
    shift *= np.clip(1 - .014 / np.maximum(length, 1e-6), 0, 1) * together[:, None]
    # The camera measures the gap across the picture well; only the depth is uncertain.
    shift = np.clip(shift, (-.10, -.16, -.06), (.10, .16, .06))
    right['wrist'] += shift / 2
    left['wrist'] -= shift / 2
    press_palms(right, left, together, body.count, body.span)
    return together


def press_palms(right, left, together, count, span):
    """Square up palms the video shows pressed together, so they meet flat.

    Seen edge-on, each hand is read with its own small error and the pair would open into a V.
    """
    both = right['detected'] & left['detected']
    if both.sum() < 3:
        return
    facing = np.clip((-(right['palm'] * left['palm']).sum(1) - .05) / .35, 0, 1)
    parallel = np.clip(((right['direction'] * left['direction']).sum(1) - .25) / .3, 0, 1)
    apart = fill(np.linalg.norm(right['image'] - left['image'], axis=-1).mean(1) / span, both)
    # A roof or a tent touches only at the fingertips: the wrists stay apart.
    wrists = np.linalg.norm(right['pixels'] - left['pixels'], axis=1) / span
    flat = [np.clip((2.0 - hand['angles'][:, 3:, 0].reshape(count, 4, 3).sum(2).max(1)) / .5, 0, 1) for hand in (right, left)]
    weight = gaussian(facing * parallel * np.clip((.42 - apart) / .14, 0, 1) * np.clip((.42 - wrists) / .12, 0, 1)
                      * together * flat[0] * flat[1], 1.5)[:, None]
    if weight.max() < .05:
        return
    along = unit(gaussian(unit(right['direction'] + left['direction']), 1.5))
    across = left['palm'] - right['palm']
    across = unit(gaussian(unit(across - along * (across * along).sum(1, keepdims=True)), 1.5))
    across = unit(across - along * (across * along).sum(1, keepdims=True))
    middle = (right['wrist'] + left['wrist']) / 2
    offset = right['wrist'] - left['wrist']
    # Keep how far one palm has slid along the other; only close the gap between them.
    slide = offset - across * (offset * across).sum(1, keepdims=True)
    slide *= np.minimum(1, .05 / np.maximum(np.linalg.norm(slide, axis=1, keepdims=True), 1e-6))
    for hand, sign in ((right, 1), (left, -1)):
        # The knuckles, not the hand bones, have to be parallel.
        flat_direction, flat_palm = to_bone_axes(along, -sign * across)
        hand['direction'] = unit(hand['direction'] * (1 - weight) + flat_direction * weight)
        palm = hand['palm'] * (1 - weight) + flat_palm * weight
        hand['palm'] = unit(palm - hand['direction'] * (palm * hand['direction']).sum(1, keepdims=True))
        # A thumb read as sticking into the other palm really lies beside the index finger.
        hand['angles'][:, :3] = hand['angles'][:, :3] * (1 - weight[..., None]) + np.array([(-.55, 0, .25), (0, 0, 0), (0, 0, 0)]) * weight[..., None]
        hand['angles'][:, 3:, 0] *= 1 - .85 * weight
        hand['wrist'] = hand['wrist'] * (1 - weight) + (middle + sign * (across * PALM_GAP + slide) / 2) * weight


def limit_reach(wrist, side):
    shoulder = np.array([SHOULDER_X if side == 'right' else -SHOULDER_X, 0, SHOULDER_Z])
    offset = wrist - shoulder
    length = np.linalg.norm(offset, axis=1, keepdims=True)
    return shoulder + offset * np.minimum(1, REACH / np.maximum(length, 1e-6))


def active_window(hands, fps, count):
    """Find the meaningful movement: after the lift settles, before the hands drop."""
    raised = np.zeros(count, bool)
    speed, height = np.zeros(count), np.zeros(count)
    for hand in hands.values():
        raised |= hand['raised']
        velocity = np.linalg.norm(np.gradient(gaussian(hand['wrist'], 1.0), axis=0), axis=1) * fps
        speed = np.maximum(speed, velocity * hand['raised'])
        height = np.maximum(height, np.where(hand['raised'], hand['wrist'][:, 2], 0))
    index = np.flatnonzero(raised)
    if len(index) < 5:
        raise ValueError('No raised hand found')
    # Use the longest raised stretch, bridging short detector gaps.
    groups = np.split(index, np.flatnonzero(np.diff(index) > max(3, fps * .2)) + 1)
    first, last = max(groups, key=len)[[0, -1]]
    peak = np.percentile(speed[first:last + 1], 95)
    climb = np.gradient(gaussian(height, 1.0)) * fps
    start = first
    while start < first + (last - first) * .4 and climb[start] > max(.25, .3 * peak):
        start += 1
    end = last
    while end > start + 3 and end > last - (last - first) * .4 and climb[end] < -max(.25, .3 * peak):
        end -= 1
    return int(first), int(start), int(end), int(last)


def split_shared_hand(track, close=.07, longest=10):
    """Undo frames where the tracker reported one visible hand as both hands.

    When hands meet, one often hides the other and both detections land on the same one.
    Keep it for the arm it belongs to. A short gap is bridged from the frames around it; in a
    longer one the hidden hand mirrors the visible hand, as in palms pressed together.
    """
    frames = [dict(f) for f in track['frames']]
    size = np.array([track['width'], track['height']], float)
    spans = [np.linalg.norm((np.array(f['pose'][11][:2]) - f['pose'][12][:2]) * size) for f in frames if f['pose']]
    if not spans:
        return track
    span, shared = np.median(spans), []
    for i, f in enumerate(frames):
        if f['right'] and f['left'] and f['pose']:
            gap = (np.array(f['right']['image'])[:, :2] - np.array(f['left']['image'])[:, :2]) * size
            if np.linalg.norm(gap, axis=1).mean() < close * span:
                shared.append(i)
    for run in np.split(np.array(shared, int), np.flatnonzero(np.diff(shared) > 2) + 1) if shared else []:
        owner = {}
        for i in run:
            f = frames[i]
            wrists = {'right': np.array(f['pose'][16][:2]), 'left': np.array(f['pose'][15][:2])}
            away = {k: np.linalg.norm((np.array(f[k]['image'][0][:2]) - wrists[k]) * size) for k in wrists}
            owner[i] = away['right'] - away['left']
        keep = 'right' if sum(owner.values()) <= 0 else 'left'
        hide = 'left' if keep == 'right' else 'right'
        for i in run:
            f = frames[i]
            f[hide], f[hide + '_hidden'] = None, True
            if len(run) > longest:
                seen = f[keep]
                image, world = np.array(seen['image'], float), np.array(seen['world'], float)
                shift = image[0, :2] - np.array(f['pose'][16 if keep == 'right' else 15][:2])
                start = np.array(f['pose'][16 if hide == 'right' else 15][:2]) + shift * [-1, 1]
                # It is hidden because it is close, whatever the body tracker guesses.
                apart = (start - image[0, :2]) * size
                start = image[0, :2] + apart * min(1, .14 * span / max(np.linalg.norm(apart), 1e-6)) / size
                offset = image[:, :2] - image[0, :2]
                image[:, :2] = start + offset * [-1, 1]
                world[:, 0] *= -1
                f[hide] = {**seen, 'image': image.tolist(), 'world': world.tolist(), 'score': .5, 'guessed': True}
    return {**track, 'frames': frames}


def convert(track, word=None, entry=None):
    track = split_shared_hand(track)
    fps, count = track['fps'], len(track['frames'])
    body = Body(track)
    hands = {side: convert_hand(track, body, side) for side in ('right', 'left')}
    moving = {}
    for side, hand in hands.items():
        if hand is not None and hand['raised'].sum() >= max(4, fps * .2):
            moving[side] = hand
    if not moving:
        raise ValueError('No raised hand found')
    if len(moving) == 2:
        # The second hand must stay up for a good part of the sign.
        counts = {side: hand['raised'].sum() for side, hand in moving.items()}
        weaker = min(counts, key=counts.get)
        if counts[weaker] < .35 * max(counts.values()):
            moving.pop(weaker)
    together = join_hands(moving, body) if len(moving) == 2 else np.zeros(count)
    first, start, end, last = active_window(moving, fps, count)
    ramp = max(3, round(fps * .28))
    # Give the lift and drop room even when the clip starts with the hands up.
    lead = max(0, ramp - first)
    tail = max(0, last + ramp - (count - 1))
    total = count + lead + tail
    time = np.arange(total)
    source = np.clip(time - lead, 0, count - 1)
    blend = np.clip((time - lead - (first - ramp)) / ramp, 0, 1) * np.clip((last + ramp - (time - lead)) / ramp, 0, 1)
    blend = blend * blend * (3 - 2 * blend)
    source = np.clip(source, first, last)
    head = body.head()[np.clip(time - lead, 0, count - 1)]
    faces = load_faces(track['clip'], track['source_sha256'])
    face = expressions(faces, (start, end)) if faces else None

    rig = {}
    for side in ('right', 'left'):
        rest = REST[side]
        wrist, direction, palm = (np.repeat(np.array(rest[k], float)[None], total, 0) for k in ('wrist', 'direction', 'palm'))
        direction = unit(direction)
        elbow = np.repeat(unit(np.array(rest['elbow'], float))[None], total, 0)
        angles = np.repeat(RELAXED[None], total, 0)
        if side in moving:
            hand = moving[side]
            hand['wrist'] = limit_reach(hand['wrist'], side)
            path = hand['wrist'][source]
            b = blend[:, None]
            wrist = wrist * (1 - b) + path * b
            wrist[:, 1] += .10 * np.sin(np.pi * blend) * (blend < 1)  # Arc forward around the body.
            wrist = limit_reach(wrist, side)
            elbow = unit(elbow * (1 - b) + hand['elbow'][source] * b)
            direction, palm = slerp_axes(direction, palm, hand['direction'][source], hand['palm'][source], blend)
            angles = angles * (1 - b[..., None]) + hand['angles'][source] * b[..., None]
            direction, palm, angles = calm(direction, palm, angles, fps)
        rig[side] = (wrist, direction, palm, angles, elbow)

    step = max(1, round(fps / SAMPLE_HZ))
    keep = sorted(set(range(0, total, step)) | {total - 1})
    frames = []
    for i in keep:
        frame = {'t': round(i / (total - 1), 5), 'head': np.round(head[i], 4).tolist()}
        for side in ('right', 'left'):
            wrist, direction, palm, angles, elbow = (value[i] for value in rig[side])
            frame[side] = {'wrist': np.round(wrist, 4).tolist(), 'direction': np.round(direction, 5).tolist(),
                           'palm': np.round(palm, 5).tolist(), 'elbow': np.round(elbow, 4).tolist(), 'fingers': np.round(angles, 3).tolist()}
        if face is not None:
            at = int(np.clip(i - lead, 0, len(face['blink']) - 1))
            frame['face'] = {name: round(float(values[at]), 3) for name, values in face.items() if values[at] >= .02}
        frames.append(frame)
    window = slice(start, end + 1)
    contacts = []
    for side, hand in moving.items():
        share = float((hand['contact'][window] > .5).mean())
        if share > .1:
            contacts.append({'type': 'face', 'side': side, 'share_of_active': round(share, 2)})
    if (together[window] > .5).mean() > .1:
        contacts.append({'type': 'hands', 'share_of_active': round(float((together[window] > .5).mean()), 2)})
    reference = (entry or {}).get('reference', {})
    data = {'schema': SCHEMA, 'word': word or track['clip'].replace('-', ' '), 'language': 'isl', 'method': VERSION,
            'review_status': 'unreviewed', 'duration_seconds': round(total / fps, 3),
            'active': [round((start + lead) / (total - 1), 4), round((end + lead) / (total - 1), 4)],
            'two_handed': len(moving) == 2, 'hands': sorted(moving), 'contacts': contacts,
            'source': {'clip': track['clip'], 'sha256': track['source_sha256'], 'fps': fps, 'lead_frames': lead, 'tracker': track['tracker'],
                       **{k: reference[k] for k in ('url', 'publisher', 'title') if k in reference}, 'reference_id': (entry or {}).get('id')},
            'quality': {'hand_detected_in_active': {side: round(float(hand['seen'][window].mean()), 3) for side, hand in moving.items()},
                        'hidden_by_other_hand': {side: round(float(hand['hidden'][window].mean()), 3) for side, hand in moving.items() if hand['hidden'][window].any()}},
            'frames': frames}
    return validate(data)


def slerp_axes(direction_a, palm_a, direction_b, palm_b, blend):
    from animation.orientation import interpolate_orientation
    directions, palms = [], []
    for values in zip(direction_a, palm_a, direction_b, palm_b, blend):
        d, p = interpolate_orientation(*(tuple(v) for v in values[:4]), float(values[4]))
        directions.append(d)
        palms.append(p)
    return unit(directions), unit(palms)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('names', nargs='*')
    parser.add_argument('--tracks', type=Path, default=ROOT / 'data/auto-motion/tracks')
    parser.add_argument('--out', type=Path, default=MOTIONS / 'auto')
    parser.add_argument('--manifest', type=Path, action='append', default=[], help='extra source records from fetch_sign_batch.py')
    args = parser.parse_args()
    catalog = json.loads((ROOT / 'models/signs/isl_reference_library.json').read_text(encoding='utf-8'))
    entries = {slug(entry['word']): entry for entry in catalog['entries']}
    for manifest in args.manifest or sorted((ROOT / 'models/signs/batches').glob('*.json')):
        for entry in json.loads(manifest.read_text(encoding='utf-8'))['entries']:
            entries.setdefault(slug(entry['word']), entry)
    paths = [args.tracks / (slug(name) + '.json.gz') for name in args.names] or sorted(args.tracks.glob('*.json.gz'))
    args.out.mkdir(parents=True, exist_ok=True)
    failed = 0
    for path in paths:
        track = load_track(path)
        entry = entries.get(track['clip'])
        try:
            data = convert(track, entry and entry['word'], entry)
        except ValueError as error:
            failed += 1
            print(f"FAILED {track['clip']}: {error}")
            continue
        (args.out / (slug(data['word']) + '.json')).write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')
    print(f'{len(paths) - failed} converted, {failed} failed')
    raise SystemExit(bool(failed))


if __name__ == '__main__':
    main()
