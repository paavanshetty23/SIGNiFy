"""Handshapes calibrated to this avatar's finger lengths and palm frame.

Local Y runs along the fingers, Z faces the palm, X is lateral. The animator
mirrors lateral rotations for the opposite hand. This is geometry, not ISL
certification.
"""
import math
from .hand_poses import HandPose, FingerPose
from character.rig_definition import FINGER_LEN, THUMB_LEN


def gathered(target=(0, .108, .057), name='pinched_all'):
    def finger(base, length, offset):
        dx, dy, dz = (t+o-b for t, o, b in zip(target, offset, base))
        horizontal = math.hypot(dx, dy)
        distance = math.hypot(horizontal, dz)
        first, remaining = length/3, 2*length/3
        if not abs(first-remaining) < distance < length:
            raise ValueError('Gathered fingertip target is outside finger reach')
        proximal = math.atan2(dz, horizontal) - math.acos((first*first + distance*distance - remaining*remaining)/(2*first*distance))
        bend = math.pi - math.acos((first*first + remaining*remaining - distance*distance)/(2*first*remaining))
        return FingerPose((proximal, 0, math.atan2(-dx, dy)), (bend, 0, 0), (0, 0, 0))

    return HandPose(name=name,
        # Surface contact: adjacent rounded tips surround a small cluster,
        # rather than occupying exactly the same point/intersecting completely.
        thumb=finger((.04, .055, 0), THUMB_LEN, (0, 0, -.008)),
        index=finger((.03, .081, .01), FINGER_LEN, (.010, 0, 0)),
        middle=finger((.01, .081, .015), FINGER_LEN, (.003, 0, .005)),
        ring=finger((-.01, .081, .01), FINGER_LEN, (-.005, 0, .004)),
        pinky=finger((-.03, .081, .005), FINGER_LEN, (-.012, 0, 0)))


def register_handshapes(poses):
    # Thumb adducted beside the index, in the palm plane. The legacy curl pose
    # drives the longer opposed thumb through the face during forehead contact.
    poses['flat_hand'].thumb = FingerPose((0, 0, .2), (0, 0, .1), (0, 0, 0))
    # Wrap across the folded index instead of reusing the short legacy thumb's
    # angles, which leave this longer chain sticking out of the yes fist.
    poses['fist'].thumb = FingerPose((-.35, 0, .54), (2.0, 0, 0), (0, 0, 0))
    poses['see_v'] = HandPose(name='see_v',
        thumb=FingerPose((-.20, 0, .44), (1.35, 0, 0)),
        index=FingerPose((.04, 0, -.18)),
        middle=FingerPose((.06, 0, .21)),
        ring=poses['fist'].ring, pinky=poses['fist'].pinky)
    clasped = FingerPose((.56, 0, 0), (.92, 0, 0), (.38, 0, 0))
    poses['we_clasp'] = HandPose(name='we_clasp',
        thumb=FingerPose((.22, 0, .38), (.85, 0, 0)),
        index=clasped, middle=clasped, ring=clasped, pinky=clasped)
    curled = FingerPose((1.1, 0, 0), (1.35, 0, 0), (.65, 0, 0))
    poses['thumb_up'] = HandPose(name='thumb_up',
        thumb=FingerPose((0, 0, -1.05)),
        index=curled, middle=curled, ring=curled, pinky=curled)
    poses['pinched_all'] = gathered()
    poses['gathered_soft'] = gathered((0, .116, .048), 'gathered_soft')
    circle = gathered((.020, .106, .052), 'o_shape')
    poses['o_shape'] = HandPose(name='o_shape', thumb=circle.thumb, index=circle.index)
    # The upper-lip cue closes the thumb and index while the other fingers stay bent.
    poses['husband_pinch'] = HandPose(name='husband_pinch', thumb=circle.thumb, index=circle.index,
                                     middle=curled, ring=curled, pinky=curled)
    poses['husband_open'] = HandPose(name='husband_open', thumb=FingerPose((.1, 0, .3), (.4, 0, 0)),
                                    index=FingerPose((.2, 0, 0), (.8, 0, 0), (.4, 0, 0)),
                                    middle=curled, ring=curled, pinky=curled)
    loose = FingerPose((.65, 0, 0), (.85, 0, 0), (.35, 0, 0))
    poses['temporal_hook'] = HandPose(name='temporal_hook',
        thumb=FingerPose((.1, 0, .42), (.45, 0, 0)), index=FingerPose((.35, 0, 0), (.65, 0, 0)),
        middle=loose, ring=loose, pinky=loose)
