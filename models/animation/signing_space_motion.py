"""Aim the reference preview in the clip's fixed signing space."""
from dataclasses import replace
from math import cos, sin

from animation.transitions import interpolate_arm_pose, get_easing
from signs.hand_poses import HAND_POSES, interpolate_hand_pose
from signs.reference_signs import ortho_arm


def _point(bearing):
    x, y = sin(bearing), cos(bearing)
    return ortho_arm((.13 + .17*x, .13 + .16*y, 1.37), (x, y, .23), (0, 0, 1))


def _window(time, start, full, hold, end):
    ease = get_easing('ease_in_out')
    return ease(max(0, min(1, (time-start)/(full-start)))) * ease(max(0, min(1, (end-time)/(end-hold))))


def aim_reference_sign(sign, target):
    bearings = target['bearings']
    if sign.word == 'we':
        # Keep the two-handed source sign, then add an explicit pointing cue
        # for the other members in the experimental reference preview.
        frames = [replace(frame, time=.62*frame.time) for frame in sign.frames]
        neutral = frames[-1]
        cue = [replace(neutral, time=time, left_arm=_point(bearing),
                       left_hand_pose=HAND_POSES['point'], left_hand_shape='point')
               for time, bearing in ((.77, bearings[0]), (.89, bearings[-1]))]
        cue.append(replace(neutral, time=1))
        # Dense samples keep the finger transition continuous on the exporter.
        ease = get_easing('ease_in_out')
        for a, b in zip([neutral, *cue], cue):
            for i in range(1, 8):
                t = ease(i/8)
                frames.append(replace(a, time=a.time + (b.time-a.time)*i/8,
                                      left_arm=interpolate_arm_pose(a.left_arm, b.left_arm, t),
                                      left_hand_pose=interpolate_hand_pose(a.left_hand_pose, b.left_hand_pose, t)))
            frames.append(b)
        return replace(sign, frames=frames, duration_scale=sign.duration_scale*1.25)

    frames = []
    for frame in sign.frames:
        if sign.word == 'they':
            phase = max(0, min(1, (frame.time-.36)/.29))
            angle = bearings[0] + phase*(bearings[-1]-bearings[0])
            weight = _window(frame.time, .22, .36, .67, .87)
        else:
            angle = bearings[0]
            weight = _window(frame.time, .41, .54, .65, .85)
        frames.append(replace(frame, left_arm=interpolate_arm_pose(frame.left_arm, _point(angle), weight))
                      if weight else frame)
    return replace(sign, frames=frames)
