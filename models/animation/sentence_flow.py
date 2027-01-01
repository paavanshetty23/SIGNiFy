"""Join signs into one continuous movement with one shared tone.

Dictionary clips start and end at rest and hold each sign for the learner. Played one
after another they look like separate videos. Here a run of signs becomes a single
stream of frames: holds are trimmed, hands travel straight on to the next sign without
stopping, an unused hand lowers on its own, and the face follows the sentence.

No Blender imports, so this can be tested and measured directly.
"""
from dataclasses import replace
import math

from animation.facial_expressions import interpolate_face
from animation.transitions import interpolate_arm_pose, interpolate_body_pose
from signs.hand_poses import interpolate_hand_pose

FPS = 30
# Signs in running signing are shorter than the same signs in a dictionary.
TEMPO = .85
MIN_SIGN, CLAUSE_HOLD = .30, 5
LONGEST_HOLD = 6  # Frames a held sign may stand still, a fifth of a second.
ARMS = (('left_arm', 'left_hand_pose'), ('right_arm', 'right_hand_pose'))

POSITIVE, NEGATIVE = ('smile', 'smile_closed'), ('mouth_frown', 'brow_sad', 'brow_lower', 'mouth_teeth')
# Presentation values for this avatar, not ISL rules. A fluent signer should review them.
TONES = {
    'happy': {'face': {'smile_closed': .85, 'brow_raise': .2, 'eye_squint': .12}, 'tempo': .95},
    'playful': {'face': {'smile': .55, 'smile_closed': .45, 'brow_raise': .35, 'eye_squint': .25}, 'tempo': .95, 'sway': .07},
    'sad': {'face': {'mouth_frown': .75, 'brow_sad': .85, 'eye_squint': .25}, 'tempo': 1.15, 'bow': .08},
    'angry': {'face': {'brow_lower': .95, 'mouth_frown': .5, 'eye_squint': .3}, 'tempo': .88, 'bow': .04},
    'worried': {'face': {'brow_sad': .85, 'eye_wide': .25, 'mouth_teeth': .15}, 'tempo': 1.0},
    'surprised': {'face': {'brow_raise': .95, 'eye_wide': .7, 'mouth_open': .3}, 'tempo': .95, 'bow': -.03},
}
BRIGHT = {'happy', 'playful'}


def can_flow(sign):
    return bool(sign and len(sign.frames) > 1 and all(
        arm.wrist_target is not None and arm.finger_direction is not None and arm.palm_normal is not None
        for frame in sign.frames for arm in (frame.left_arm, frame.right_arm)) and all(
        frame.left_hand_pose is not None and frame.right_hand_pose is not None for frame in sign.frames))


def ease(t):
    """Minimum-jerk curve: starts and stops with no speed and no jolt."""
    t = min(1, max(0, t))
    return t * t * t * (10 - 15 * t + 6 * t * t)


def blend(a, b, t):
    return replace(a, left_arm=interpolate_arm_pose(a.left_arm, b.left_arm, t), right_arm=interpolate_arm_pose(a.right_arm, b.right_arm, t),
                   body=interpolate_body_pose(a.body, b.body, t), face=interpolate_face(a.face, b.face, t),
                   left_hand_pose=interpolate_hand_pose(a.left_hand_pose, b.left_hand_pose, t),
                   right_hand_pose=interpolate_hand_pose(a.right_hand_pose, b.right_hand_pose, t))


def sample(sign, time):
    """Pose at a time from 0 to 1."""
    frames = sign.frames
    if time <= frames[0].time:
        return frames[0]
    for a, b in zip(frames, frames[1:]):
        if time <= b.time:
            return blend(a, b, (time - a.time) / (b.time - a.time)) if b.time > a.time else b
    return frames[-1]


def gap(a, b):
    """How far two poses are apart, in metres of hand travel."""
    return max(math.dist(getattr(a, arm).wrist_target, getattr(b, arm).wrist_target) for arm, _ in ARMS)


def turn(a, b):
    """Hand turning between two poses, in radians."""
    def angle(u, v):
        return math.acos(max(-1, min(1, sum(x * y for x, y in zip(u, v)))))
    return max(max(angle(getattr(a, arm).finger_direction, getattr(b, arm).finger_direction),
                   angle(getattr(a, arm).palm_normal, getattr(b, arm).palm_normal)) for arm, _ in ARMS)


def activity(poses):
    """Movement per second at each pose, counting hand travel and turning."""
    steps = [(gap(a, b) + .08 * turn(a, b)) * FPS for a, b in zip(poses, poses[1:])]
    return [max(steps[max(0, i - 1):i + 1]) for i in range(len(poses))]


def trim(sign, lo, hi, first, last):
    """Cut waiting at both ends of a sign, and keep only the lift and the drop that are needed."""
    seconds = sign.duration_scale
    count = max(4, round((hi - lo) * seconds * FPS))
    times = [lo + (hi - lo) * i / count for i in range(count + 1)]
    moving = activity([sample(sign, t) for t in times])
    threshold = max(.05, .15 * max(moving))
    busy = [i for i, v in enumerate(moving) if v > threshold]
    start, end = (max(0, busy[0] - 2), min(count, busy[-1] + 2)) if busy else (0, count)
    need = min(count, math.ceil(MIN_SIGN * FPS / TEMPO))
    while end - start < need:
        start, end = max(0, start - 1), min(count, end + 1)
    start, end = times[start], times[end]
    if first:
        start = _edge(sign, start, -1)
    if last:
        end = _edge(sign, end, 1)
    return start, end


def _shorten_holds(poses):
    kept, still = [poses[0]], 0
    for pose, moving in zip(poses[1:], activity(poses)[1:]):
        still = still + 1 if moving < .10 else 0
        if still <= LONGEST_HOLD or pose is poses[-1]:
            kept.append(pose)
    return kept


def _edge(sign, time, direction):
    """Follow the hands to rest and drop the stillness after it."""
    step, goal = direction / (sign.duration_scale * FPS), 0 if direction < 0 else 1
    final = sample(sign, goal)
    while 0 < time < 1 and gap(sample(sign, time), final) > .012:
        time += step
    return min(1, max(0, time))


def used(poses, arm, rest):
    """Whether a hand takes part in a sign, rather than hanging at the side."""
    return any(getattr(p, arm).wrist_target[2] > getattr(rest, arm).wrist_target[2] + .12 for p in poses)


def compose(items):
    """Build the stream.

    items: dicts with sign, active (start, end), and optionally tone, tone_strength and
    clause_end. Returns (frames, words): one pose per video frame, and for each word its
    first and last frame and the part of the sign they cover.
    """
    rest = items[0]['sign'].frames[0]
    parts = []
    for index, item in enumerate(items):
        sign, (lo, hi) = item['sign'], item['active']
        first, last = index == 0, index == len(items) - 1
        start, end = trim(sign, lo, hi, first, last)
        tone = TONES.get(item.get('tone'), {})
        tempo = TEMPO * (1 + (tone.get('tempo', 1) - 1) * item.get('tone_strength', 1))
        count = max(4, round((end - start) * sign.duration_scale * FPS * tempo))
        parts.append({'sign': sign, 'start': start, 'end': end, 'count': count, 'active': (lo, hi),
                      'poses': _shorten_holds([sample(sign, start + (end - start) * i / count) for i in range(count + 1)]), 'item': item})

    frames, words = [], []
    for index, part in enumerate(parts):
        begin = len(frames)
        frames += part['poses']
        words.append({'start': begin, 'end': len(frames) - 1, 'phase': (part['start'], part['end'])})
        if index + 1 == len(parts):
            break
        following = parts[index + 1]
        if part['item'].get('clause_end'):
            frames += [frames[-1]] * CLAUSE_HOLD
        a, b = part['poses'][-1], following['poses'][0]
        steps = round(FPS * (.11 + gap(a, b) / 1.9 + .025 * turn(a, b)))
        steps = min(14, max(5, steps))
        # Both signs keep moving into the bridge and slow down there, so nothing stops dead.
        carry = .5 * steps / FPS / TEMPO
        for i in range(1, steps):
            s = i / steps
            onward = part['end'] + carry * (s - s * s / 2) / part['sign'].duration_scale
            before = following['start'] - carry * ((1 - s) - (1 - s) ** 2 / 2) / following['sign'].duration_scale
            leave = a if part['item'].get('clause_end') else sample(part['sign'], min(1, onward))
            frames.append(blend(leave, sample(following['sign'], max(0, before)), ease(s)))
    _free_hands(frames, words, parts, rest)
    _steady(frames)
    _apply_tone(frames, words, [p['item'] for p in parts])
    return frames, words


def _steady(frames):
    """A light smoothing of hand travel that removes corners but keeps the path."""
    for arm, _ in ARMS:
        path = [getattr(f, arm).wrist_target for f in frames]
        for i in range(1, len(frames) - 1):
            point = tuple(.25 * a + .5 * b + .25 * c for a, b, c in zip(path[i - 1], path[i], path[i + 1]))
            frames[i] = replace(frames[i], **{arm: replace(getattr(frames[i], arm), wrist_target=point)})


def _free_hands(frames, words, parts, rest):
    """Let a hand that the current sign does not use lower, wait or lift on its own."""
    for arm, hand in ARMS:
        active = [used(part['poses'], arm, rest) for part in parts]
        index = 0
        while index < len(parts):
            if active[index]:
                index += 1
                continue
            stop = index
            while stop < len(parts) and not active[stop]:
                stop += 1
            begin = words[index - 1]['end'] if index else None
            finish = words[stop]['start'] if stop < len(parts) else None
            if begin is None and finish is None:
                break
            low = rest
            if begin is not None and finish is not None and finish - begin < 1.6 * FPS:
                # Needed again soon, so wait half lowered instead of dropping fully.
                low = blend(frames[begin], rest, .55)
            out = frames[begin] if begin is not None else None
            back = frames[finish] if finish is not None else None
            first = begin if begin is not None else 0
            final = finish if finish is not None else len(frames) - 1
            span = final - first
            fall = min(round(.55 * FPS), span // 2 if back else span) if out else 0
            lift = min(round(.45 * FPS), span - fall) if back else 0
            for i in range(first + (out is not None), final + (back is None)):
                pose = low
                if out and i - first < fall:
                    pose = blend(out, low, ease((i - first) / fall))
                elif back and final - i < lift:
                    pose = blend(low, back, ease(1 - (final - i) / lift))
                frames[i] = replace(frames[i], **{arm: getattr(pose, arm), hand: getattr(pose, hand)})
            index = stop


def _envelope(frame, first, last, rise, fall):
    return ease((frame - first + 1) / rise) * ease((last - frame + 1) / fall)


def _apply_tone(frames, words, items):
    """Give neighbouring words with the same tone one continuous expression."""
    groups, index = [], 0
    while index < len(items):
        stop = index
        key = (items[index].get('tone'), items[index].get('tone_strength', 1))
        while stop + 1 < len(items) and (items[stop + 1].get('tone'), items[stop + 1].get('tone_strength', 1)) == key:
            stop += 1
        last = words[stop + 1]['start'] - 1 if stop + 1 < len(items) else len(frames) - 1
        groups.append((key, words[index]['start'], last))
        index = stop + 1
    source = [f.face or {} for f in frames]
    for (name, strength), first, last in groups:
        tone = TONES.get(name)
        for i in range(first, last + 1):
            # Without a clear tone the words keep their own faces, without popping in and out.
            reach = range(max(first, i - 3), min(last, i + 3) + 1)
            face = dict(source[i])
            for channel in (*POSITIVE, 'mouth_frown', 'brow_sad', 'brow_lower'):
                face[channel] = sum(source[j].get(channel, 0) for j in reach) / len(reach)
            body = frames[i].body
            if tone:
                amount = strength * _envelope(i, first, last, .3 * FPS, .45 * FPS)
                against = NEGATIVE if name in BRIGHT else POSITIVE
                if name == 'surprised':
                    against = (*POSITIVE, 'mouth_frown', 'brow_lower')
                clash = max([source[i].get(c, 0) for c in against] + [0])
                for channel in against:
                    face[channel] = face.get(channel, 0) * (1 - .95 * strength)
                # Closed or narrowed eyes belong to the word's own mood when it clashes.
                for channel in ('blink', 'eye_squint'):
                    face[channel] = face.get(channel, 0) * (1 - .8 * strength * min(1, clash * 2))
                for channel, value in tone['face'].items():
                    face[channel] = max(face.get(channel, 0), value * amount)
                if face.get('mouth_open', 0) > .3 and name in BRIGHT:
                    face['smile'] = max(face['smile'], .5 * amount)
                    face['mouth_open'] *= .6
                head = [v * (1 - .6 * strength * min(1, clash * 2)) for v in body.head_rotation]
                head[0] += tone.get('bow', 0) * amount
                head[2] += tone.get('sway', 0) * amount * math.sin(2 * math.pi * 1.1 * (i - first) / FPS)
                body = replace(body, head_rotation=tuple(head))
            frames[i] = replace(frames[i], face={k: round(min(1, v), 4) for k, v in face.items() if v >= .01}, body=body)
