"""Manually reconstructed ISL reference motion candidates.

Authored poses are refined using full-clip image-plane wrist tracks, finger
bend estimates and head-motion proxies. Depth, palm orientation and thumb
opposition remain authored. These are not signer-approved signs.
Armature coordinates are X across shoulders, +Y forward, Z up in metres.
The legacy rig labels its +X side L; after the front-facing transform this
is the performer's right side. Authoring below uses performer handedness.
"""
import math
from .sign_library import ArmPose, SignDefinition, SignFrame, BodyPose
from .hand_poses import HAND_POSES
from .reference_handshapes import register_handshapes
from pipeline.reference_catalog import load_catalog

# Calibrated wrist-to-middle-fingertip length shared by Blender rig and pixiv VRM.
_TIP_REACH = 0.151


def _unit(v):
    mag = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if mag < 1e-9:
        raise ValueError("Direction vector cannot be zero")
    return (v[0] / mag, v[1] / mag, v[2] / mag)


def arm(position, direction=(0, 0, 1), palm=(0, 1, 0)):
    return ArmPose(wrist_target=position, finger_direction=direction, palm_normal=palm)


def ortho_arm(position, direction, palm_hint):
    """Build an ArmPose whose palm_normal is strictly orthogonal to finger_direction."""
    d = _unit(direction)
    dot = palm_hint[0] * d[0] + palm_hint[1] * d[1] + palm_hint[2] * d[2]
    p = _unit((palm_hint[0] - dot * d[0], palm_hint[1] - dot * d[1], palm_hint[2] - dot * d[2]))
    return ArmPose(wrist_target=position, finger_direction=d, palm_normal=p)


def gable_roof_arms(peak, dir_right, gap=0.008):
    """Compute symmetric roof-peak wrists so middle fingertips touch cleanly at `peak`."""
    dr = _unit(dir_right)
    dl = (-dr[0], dr[1], dr[2])
    pr = _unit((-dr[2], 0.0, dr[0]))
    if pr[2] > 0:
        pr = (-pr[0], -pr[1], -pr[2])
    pl = (-pr[0], pr[1], pr[2])
    # The middle finger starts 15 mm above the hand axis on the Blender rig.
    # Account for that offset along each rotated palm normal at the peak.
    wr = tuple(p - _TIP_REACH * d - .015 * n for p, d, n in zip(peak, dr, pr))
    wl = tuple(p - _TIP_REACH * d - .015 * n for p, d, n in zip(peak, dl, pl))
    wr = (wr[0] + gap, *wr[1:])
    wl = (wl[0] - gap, *wl[1:])
    return ortho_arm(wr, dr, pr), ortho_arm(wl, dl, pl)


REST_R = arm((.30, .08, .91), (0, .18, -.98), (-1, 0, 0))
REST_L = arm((-.30, .08, .91), (0, .18, -.98), (1, 0, 0))


def pose(time, right=REST_R, left=REST_L, right_shape="relaxed", left_shape="relaxed", bow=0, yaw=0, roll=0, expr=None):
    return SignFrame(
        time=time,
        left_arm=right,
        right_arm=left,
        left_hand_shape=right_shape,
        right_hand_shape=left_shape,
        body=BodyPose(head_rotation=(bow, yaw, roll)),
        facial_expression=expr,
        motion_type="ease_in_out",
    )


def register_reference_candidates(registry):
    register_handshapes(HAND_POSES)
    today_raise = arm((.15,.27,1.36),(-.60,.35,-.72),(0,1,.2))
    today_beat = arm((.10,.30,1.27),(-.28,.12,-.95),(0,1,.10))
    eat_lips = arm((.014,.188,1.449),(-.04,-.22,.97),(0,-1,0))
    eat_retreat = arm((.017,.213,1.443),(-.02,-.14,.99),(0,-1,0))

    home_r, home_l = gable_roof_arms((0.0, 0.20, 1.59), (-0.52, 0.0, 0.85), gap=0.003)
    home_in_r, home_in_l = gable_roof_arms((0.0, 0.22, 1.53), (-0.48, 0.0, 0.88), gap=0.050)

    def friend_clasp(dz=0.0):
        # ISLRTC friend: asymmetric interlocking clasp (right wraps over front of left).
        return (
            ortho_arm((0.040, 0.280, 1.325 + dz), (-0.76, 0.12, -0.64), (0, -1, 0)),
            ortho_arm((-0.040, 0.255, 1.298 + dz), (0.76, 0.12, 0.64), (0, 1, 0)),
        )

    def sleep_pillow():
        # ISLRTC sleep: both flat palms pressed beside performer's left cheek/jaw.
        # Placed slightly forward (y=0.19) to open shoulder-wrist reach and clear sleeves.
        return (
            ortho_arm((-0.095, 0.200, 1.405), (-0.34, 0.10, 0.935), (-1, 0, 0)),
            ortho_arm((-0.122, 0.190, 1.400), (-0.34, 0.10, 0.935), (1, 0, 0)),
        )

    motions = {
        "hello": [
            pose(0),
            pose(.14, expr="positive"),
            # Touch right temple/forehead with flat hand, palm facing inward/left.
            pose(.30, arm((.085, .095, 1.50), (0, .1, .99), (-1, 0, 0)), right_shape="flat_hand", expr="positive"),
            pose(.40, arm((.085, .095, 1.50), (0, .1, .99), (-1, 0, 0)), right_shape="flat_hand", expr="positive"),
            # Move outward in a crisp salute, palm turning forward.
            pose(.58, arm((.24, .26, 1.50), (.15, .25, .95), (-0.4, 0.9, 0)), right_shape="flat_hand", bow=.04, expr="positive"),
            pose(.68, arm((.26, .27, 1.49), (.15, .25, .95), (-0.3, 0.95, 0)), right_shape="flat_hand", bow=.04, expr="positive"),
            pose(.84, expr="positive"),
            pose(1),
        ],
        "goodbye": [
            pose(0),
            pose(.16, expr="positive"),
            pose(.19, arm((.32, .10, .96), (.462, .523, -.717), (-.877, .15, -.456)), expr="positive"),
            pose(.216, arm((.32, .14, 1.05), (.681, .566, .464), (-.173, .74, -.65)), right_shape="open_hand", yaw=.06, expr="positive"),
            # Source landmarks put the outward entry near 1.20 s, followed by
            # four inward/outward cycles until 2.44 s. Keep the wrist near the
            # cheek while the open hand pivots, instead of swinging the arm.
            pose(.24, arm((.31, .17, 1.18), (.35, .25, .90), (.23, .96, 0)), right_shape="open_hand", yaw=.06, expr="positive"),
            pose(.278, arm((.30, .23, 1.41), (.49, .11, .86), (.24, .97, 0)), right_shape="open_hand", yaw=.08, expr="positive"),
            pose(.325, arm((.28, .24, 1.47), (-.54, .10, .84), (-.13, .99, 0)), right_shape="open_hand", yaw=.08, expr="positive"),
            pose(.361, arm((.29, .24, 1.50), (.34, .10, .94), (.17, .98, 0)), right_shape="open_hand", yaw=.08, expr="positive"),
            pose(.398, arm((.29, .25, 1.49), (-.56, .12, .82), (-.17, .98, 0)), right_shape="open_hand", yaw=.08, expr="positive"),
            pose(.426, arm((.30, .24, 1.49), (.38, .10, .92), (.13, .99, 0)), right_shape="open_hand", yaw=.08, expr="positive"),
            pose(.463, arm((.30, .25, 1.50), (-.60, .13, .79), (-.18, .98, 0)), right_shape="open_hand", yaw=.08, expr="positive"),
            pose(.500, arm((.31, .24, 1.49), (.38, .11, .92), (.15, .99, 0)), right_shape="open_hand", yaw=.08, expr="positive"),
            pose(.535, arm((.31, .25, 1.47), (-.51, .14, .85), (-.15, .99, 0)), right_shape="open_hand", yaw=.08, expr="positive"),
            pose(.565, arm((.31, .24, 1.42), (.25, .11, .96), (.12, .99, 0)), right_shape="open_hand", yaw=.08, expr="positive"),
            pose(.620, arm((.31, .20, 1.23), (-.30, .35, .89), (-.25, .97, 0)), right_shape="relaxed", yaw=.06, expr="positive"),
            pose(.68, expr="positive"),
            pose(1),
        ],
        "thank you": [
            pose(0),
            pose(.15, expr="positive"),
            pose(.30, arm((.03, .17, 1.41), (0, .15, .98), (0, -1, .15)), right_shape="flat_hand", expr="positive"),
            pose(.42, arm((.03, .18, 1.41), (0, .20, .98), (0, -1, .20)), right_shape="flat_hand", bow=.04, expr="positive"),
            pose(.60, arm((.04, .36, 1.29), (0, .72, .69), (0, -.69, .72)), right_shape="flat_hand", bow=.14, expr="positive"),
            pose(.70, arm((.04, .36, 1.29), (0, .72, .69), (0, -.69, .72)), right_shape="flat_hand", bow=.14, expr="positive"),
            pose(.85, expr="positive"),
            pose(1),
        ],
        "please": [
            pose(0),
            pose(.15),
            # ISLRTC please (sign 1): gathered fingertips at nose/bridge, then forward-down into upturned cup.
            pose(.28, arm((.04, .16, 1.46), (0, .1, .99), (-0.7, -0.7, 0)), right_shape="pinched_all"),
            pose(.38, arm((.04, .16, 1.46), (0, .1, .99), (-0.7, -0.7, 0)), right_shape="pinched_all"),
            pose(.56, arm((.05, .34, 1.30), (0, .78, .62), (0, -.62, .78)), right_shape="gathered_soft", bow=.08),
            pose(.68, arm((.05, .34, 1.30), (0, .78, .62), (0, -.62, .78)), right_shape="gathered_soft", bow=.08),
            pose(.85),
            pose(1),
        ],
        "sorry": [
            pose(0),
            pose(.10, expr="concerned"),
            # Lift forward before approaching the ears so elbows never fold/snap.
            pose(.13, ortho_arm((.22, .22, 1.30), (0, .96, .28), (-1, 0, 0)), ortho_arm((-.22, .22, 1.30), (0, .96, .28), (1, 0, 0)), "pinched_all", "pinched_all", expr="concerned"),
            # Pinch both earlobes firmly with concerned expression (ISLRTC t=0.16..0.24).
            pose(.18, ortho_arm((.145, .055, 1.45), (0, .14, .99), (-1, 0, 0)), ortho_arm((-.145, .055, 1.45), (0, .14, .99), (1, 0, 0)), "pinched_all", "pinched_all", bow=.04, expr="concerned"),
            pose(.24, ortho_arm((.145, .055, 1.45), (0, .14, .99), (-1, 0, 0)), ortho_arm((-.145, .055, 1.45), (0, .14, .99), (1, 0, 0)), "pinched_all", "pinched_all", bow=.04, expr="concerned"),
            # Release forward and blend smoothly into flat namaste under chin/mouth.
            pose(.29, ortho_arm((.13, .14, 1.43), (0, .16, .987), (-1, 0, 0)), ortho_arm((-.13, .14, 1.43), (0, .16, .987), (1, 0, 0)), "gathered_soft", "gathered_soft", bow=.05, expr="concerned"),
            pose(.33, ortho_arm((.045, .21, 1.38), (-.04, .16, .986), (-1, 0, 0)), ortho_arm((-.045, .21, 1.38), (.04, .16, .986), (1, 0, 0)), "flat_hand", "flat_hand", bow=.08, expr="concerned"),
            pose(.37, ortho_arm((.009, .23, 1.35), (-.06, .16, .985), (-1, 0, 0)), ortho_arm((-.009, .23, 1.35), (.06, .16, .985), (1, 0, 0)), "flat_hand", "flat_hand", bow=.10, expr="concerned"),
            pose(.64, ortho_arm((.009, .23, 1.35), (-.06, .16, .985), (-1, 0, 0)), ortho_arm((-.009, .23, 1.35), (.06, .16, .985), (1, 0, 0)), "flat_hand", "flat_hand", bow=.10, expr="concerned"),
            pose(.71, ortho_arm((.018, .24, 1.16), (0, .35, .937), (-1, 0, 0)), ortho_arm((-.018, .24, 1.16), (0, .35, .937), (1, 0, 0)), "gathered_soft", "gathered_soft", bow=.04, expr="concerned"),
            pose(.80, expr="concerned"),
            pose(1),
        ],
        "yes": [
            pose(0),
            pose(.17, arm((.27, .13, 1.02), (0, .77, -.64), (-1, 0, 0)), right_shape="relaxed"),
            pose(.25, arm((.23, .20, 1.17), (0, .98, -.20), (-.68, -.14, -.72)), right_shape="fist", expr="positive"),
            # Close and roll the fist as it rises, then nod without opening it.
            pose(.34, arm((.19, .26, 1.31), (0, .97, .24), (0, .24, -.97)), right_shape="fist", bow=0.0, expr="positive"),
            pose(.44, arm((.19, .26, 1.29), (0, .90, -.43), (0, -.43, -.90)), right_shape="fist", bow=.11, expr="positive"),
            pose(.52, arm((.19, .26, 1.31), (0, .97, .24), (0, .24, -.97)), right_shape="fist", bow=.01, expr="positive"),
            pose(.61, arm((.19, .26, 1.29), (0, .90, -.43), (0, -.43, -.90)), right_shape="fist", bow=.11, expr="positive"),
            pose(.69, arm((.19, .26, 1.30), (0, .98, -.18), (0, -.18, -.98)), right_shape="fist", bow=.06, expr="positive"),
            pose(.76, arm((.23, .19, 1.14), (0, .85, -.53), (-.65, -.40, -.64)), right_shape="fist"),
            pose(.84, arm((.27, .12, 1.02), (0, .52, -.85), (-1, 0, 0)), right_shape="relaxed"),
            pose(1),
        ],
        "no": [
            pose(0),
            pose(.14, expr="negative"),
            pose(.26, arm((.20, .31, 1.28), (0, .15, .98), (0, 1, 0)), right_shape="open_hand", yaw=-.16, expr="negative"),
            pose(.38, arm((.04, .32, 1.29), (-.15, .15, .98), (0, 1, 0)), right_shape="open_hand", yaw=.18, expr="negative"),
            pose(.50, arm((.26, .31, 1.28), (.15, .15, .98), (0, 1, 0)), right_shape="open_hand", yaw=-.18, expr="negative"),
            pose(.62, arm((.06, .32, 1.29), (-.15, .15, .98), (0, 1, 0)), right_shape="open_hand", yaw=.16, expr="negative"),
            pose(.74, arm((.18, .31, 1.28), (0, .15, .98), (0, 1, 0)), right_shape="open_hand", yaw=0.0, expr="negative"),
            pose(.86),
            pose(1),
        ],
        "help": [
            pose(0),
            pose(.16, expr="concerned"),
            pose(.23, ortho_arm((.16, .20, 1.16), (0, .96, .28), (-1, 0, 0)), ortho_arm((-.16, .22, 1.14), (1, 0, 0), (0, 0, 1)), "thumb_up", "flat_hand", expr="concerned"),
            # Offset left wrist toward performer-left (-X) so the upturned left palm
            # center sits directly underneath the pinky edge of the right thumb-up fist.
            pose(.30, ortho_arm((.02, .24, 1.24), (0, .98, .20), (-1, 0, 0)), ortho_arm((-.05, .27, 1.19), (1, 0, 0), (0, 0, 1)), "thumb_up", "flat_hand", expr="concerned"),
            pose(.38, ortho_arm((.02, .35, 1.34), (0, .96, .28), (-1, 0, 0)), ortho_arm((-.05, .38, 1.29), (1, 0, 0), (0, -.24, .97)), "thumb_up", "flat_hand", bow=.05, expr="concerned"),
            pose(.52, ortho_arm((.02, .35, 1.34), (0, .96, .28), (-1, 0, 0)), ortho_arm((-.05, .38, 1.29), (1, 0, 0), (0, -.24, .97)), "thumb_up", "flat_hand", bow=.05, expr="concerned"),
            pose(.58, ortho_arm((.14, .28, 1.28), (0, .96, .28), (-1, 0, 0)), ortho_arm((-.14, .28, 1.24), (1, 0, 0), (0, -.18, .98)), "thumb_up", "flat_hand"),
            pose(.72),
            pose(1),
        ],
        "water": [
            pose(0),
            pose(.14),
            # Turn the curled fingers toward the viewer. Keep the extended thumb
            # on the face side of the fist as it rises toward the nose.
            pose(.28, arm((.14, .22, 1.40), (0, .15, .98), (-.65, .76, 0)), right_shape="thumb_up"),
            pose(.36, arm((.115, .17, 1.45), (0, 0, 1), (-.57, .82, 0)), right_shape="thumb_up"),
            pose(.50, arm((.112, .171, 1.441), (0, .06, 1), (-.56, .83, 0)), right_shape="thumb_up"),
            pose(.54, arm((.117, .177, 1.431), (0, .12, .99), (-.59, .81, 0)), right_shape="thumb_up"),
            pose(.62, arm((.15, .185, 1.35), (0, .25, .97), (-.72, .69, 0)), right_shape="thumb_up"),
            pose(.84),
            pose(1),
        ],
        "food": [
            pose(0),
            pose(.14),
            # Gather at the lips, then pulse twice with small excursions during
            # the hold before lowering. The source does not re-lift the entire arm.
            pose(.20, arm((.022, .245, 1.37), (0, .10, .99), (0, -1, 0)), right_shape="pinched_all"),
            pose(.24, arm((.005, .19, 1.43), (0, -.20, .98), (0, -1, 0)), right_shape="pinched_all"),
            pose(.31, arm((.003, .206, 1.425), (0, -.16, .99), (0, -1, 0)), right_shape="pinched_all"),
            pose(.38, arm((.004, .19, 1.43), (0, -.20, .98), (0, -1, 0)), right_shape="pinched_all"),
            pose(.46, arm((.005, .207, 1.424), (0, -.15, .99), (0, -1, 0)), right_shape="pinched_all"),
            pose(.53, arm((.004, .19, 1.43), (0, -.20, .98), (0, -1, 0)), right_shape="pinched_all"),
            pose(.57, arm((.006, .196, 1.427), (0, -.18, .98), (0, -1, 0)), right_shape="pinched_all"),
            pose(.64, arm((.035, .23, 1.32), (0, .2, .98), (0, -1, 0)), right_shape="pinched_all"),
            pose(.72),
            pose(1),
        ],
        "eat": [
            # The lips part on approach; the gathered hand retreats and returns.
            pose(0), pose(.13),
            pose(.19, arm((.20,.19,1.11),(0,.94,.34),(0,-.34,.94)), right_shape="gathered_soft", expr="eat_open"),
            pose(.25, arm((.070,.235,1.35),(0,.27,.96),(0,-.96,.27)), right_shape="pinched_all", expr="eat_open"),
            pose(.30, eat_lips, right_shape="pinched_all", expr="eat_open"),
            pose(.35, eat_lips, right_shape="pinched_all"),
            pose(.40, eat_retreat, right_shape="pinched_all", expr="eat_open"),
            pose(.45, eat_lips, right_shape="pinched_all"),
            pose(.50, eat_lips, right_shape="pinched_all"),
            pose(.56, arm((.09,.24,1.32),(0,.55,.83),(0,-.83,.55)), right_shape="gathered_soft"),
            pose(.63, arm((.22,.16,1.10),(0,.96,.28),(-.7,-.20,.4))),
            pose(.71), pose(1),
        ],
        "drink": [
            # The thumb leads to the lips, then the wrist rises as the head lifts.
            pose(0), pose(.19),
            pose(.26, arm((.19,.22,1.30),(.04,.82,.57),(-.76,-.60,.13)), right_shape="thumb_up"),
            pose(.33, arm((.146,.165,1.43),(.02,.88,.47),(.10,-.49,.87)), right_shape="thumb_up"),
            pose(.43, arm((.142,.145,1.51),(.02,.99,-.15),(.10,.15,.98)), right_shape="thumb_up", bow=-.09),
            pose(.52, arm((.142,.145,1.51),(.02,.99,-.15),(.10,.15,.98)), right_shape="thumb_up", bow=-.09),
            pose(.59, arm((.15,.25,1.37),(.06,.95,.31),(-.65,-.64,.2)), right_shape="thumb_up"),
            pose(.68), pose(1),
        ],
        "today": [
            # Three small downward beats, with the other fingers folded.
            pose(0), pose(.12, right_shape="point"),
            pose(.21,today_raise,right_shape="point"), pose(.31,today_beat,right_shape="point"),
            pose(.37,today_raise,right_shape="point"), pose(.45,today_beat,right_shape="point"),
            pose(.53,today_raise,right_shape="point"), pose(.62,today_beat,right_shape="point"),
            pose(.71,arm((.23,.18,1.09),(0,.60,-.8),(0,.8,.6)), right_shape="point"),
            pose(.82), pose(1),
        ],
        "tomorrow": [
            pose(0),
            pose(.10,arm((.26,.14,1.00),(-.30,.36,-.88),(0,1,0)),right_shape="point"),
            pose(.17,arm((.23,.18,1.14),(-.68,.10,.72),(0,1,0)),right_shape="point"),
            pose(.23,arm((.19,.21,1.27),(-.38,.10,.92),(0,1,0)),right_shape="point"),
            pose(.28,arm((.17,.26,1.32),(-.85,.39,.27),(.35,.92,0)),right_shape="point"),
            pose(.33,arm((.16,.27,1.34),(-.34,.20,-.92),(0,1,0)),right_shape="point"),
            pose(.39,arm((.15,.34,1.36),(-.27,.88,-.38),(-.65,.12,.75)),right_shape="temporal_hook"),
            pose(.50,arm((.23,.45,1.31),(-.15,.97,.12),(0,-.12,.99)),right_shape="temporal_hook",yaw=.07),
            pose(.60,arm((.23,.45,1.31),(-.15,.97,.12),(0,-.12,.99)),right_shape="temporal_hook",yaw=.07),
            pose(.69,arm((.22,.32,1.18),(-.1,.9,-.43),(0,.43,.9)),right_shape="temporal_hook"),
            pose(.80), pose(1),
        ],
        "good": [
            pose(0),
            pose(.15, expr="positive"),
            # O-ring (thumb + index touching, others extended) beside cheek/mouth, palm forward.
            pose(.30, arm((.16, .24, 1.46), (0, .15, .98), (0, 1, 0)), right_shape="o_shape", expr="positive"),
            pose(.64, arm((.16, .24, 1.46), (0, .15, .98), (0, 1, 0)), right_shape="o_shape", bow=.04, expr="positive"),
            pose(.84, expr="positive"),
            pose(1),
        ],
        "bad": [
            pose(0),
            pose(.14, expr="negative"),
            # Closed pinch near cheek/mouth, then flicking forward and opening into spread claw.
            pose(.28, arm((.10, .19, 1.47), (0, .15, .98), (0, -1, 0)), right_shape="pinched_all", expr="negative"),
            pose(.52, arm((.20, .35, 1.29), (0, .75, .66), (0, .66, -.75)), right_shape="claw", bow=.06, expr="negative"),
            pose(.68, arm((.20, .35, 1.29), (0, .75, .66), (0, .66, -.75)), right_shape="claw", bow=.06, expr="negative"),
            pose(.85, expr="negative"),
            pose(1),
        ],
        "happy": [
            pose(0),
            pose(.18, expr="very_positive"),
            # Coiled anticipation at lower chest, palms upturned and softly gathered (ISLRTC t=0.30..0.34).
            pose(.30, ortho_arm((.14, .22, 1.18), (-.35, .90, .26), (0, -.26, .96)), ortho_arm((-.14, .22, 1.18), (.35, .90, .26), (0, -.26, .96)), "gathered_soft", "gathered_soft", expr="very_positive"),
            pose(.34, ortho_arm((.14, .22, 1.19), (-.30, .86, .41), (0, -.41, .91)), ortho_arm((-.14, .22, 1.19), (.30, .86, .41), (0, -.41, .91)), "gathered_soft", "gathered_soft", expr="very_positive"),
            # Crisp upward-outward open burst to cheek/shoulder level (ISLRTC t=0.44..0.58).
            pose(.48, ortho_arm((.18, .26, 1.38), (.20, 0, .98), (0, 1, 0)), ortho_arm((-.18, .26, 1.38), (-.20, 0, .98), (0, 1, 0)), "open_hand", "open_hand", expr="very_positive"),
            pose(.52, ortho_arm((.19, .26, 1.40), (.24, 0, .97), (0, 1, 0)), ortho_arm((-.19, .26, 1.40), (-.24, 0, .97), (0, 1, 0)), "open_hand", "open_hand", expr="very_positive"),
            pose(.58, ortho_arm((.19, .26, 1.40), (.24, 0, .97), (0, 1, 0)), ortho_arm((-.19, .26, 1.40), (-.24, 0, .97), (0, 1, 0)), "open_hand", "open_hand", expr="very_positive"),
            pose(.65, ortho_arm((.17, .23, 1.24), (.15, .30, .94), (0, .95, -.30)), ortho_arm((-.17, .23, 1.24), (-.15, .30, .94), (0, .95, -.30)), "relaxed", "relaxed", expr="positive"),
            pose(.74),
            pose(1),
        ],
        "sad": [
            pose(0),
            pose(.14, expr="negative"),
            # Open hand lowers slowly down front of chest while curling slightly, head bowed.
            pose(.28, arm((.06, .20, 1.41), (0, .15, .98), (0, -1, 0)), right_shape="open_hand", bow=.06, expr="negative"),
            pose(.64, arm((.04, .21, 1.20), (0, .35, .94), (0, -1, 0)), right_shape="pinched_all", bow=.16, expr="negative"),
            pose(.84, expr="negative"),
            pose(1),
        ],
        "friend": [
            pose(0),
            pose(.28, expr="positive"),
            pose(.36, ortho_arm((.10, .25, 1.28), (-.45, .40, -.80), (0, -1, 0)), ortho_arm((-.10, .23, 1.27), (.45, .40, .80), (0, 1, 0)), "c_shape", "flat_hand", expr="positive"),
            # Asymmetric handshake clasp locked together with gentle friendly shake (ISLRTC t=0.43..0.64).
            pose(.43, *friend_clasp(0.0), "c_shape", "flat_hand", expr="positive"),
            pose(.50, *friend_clasp(0.015), "c_shape", "flat_hand", expr="positive"),
            pose(.57, *friend_clasp(-0.012), "c_shape", "flat_hand", expr="positive"),
            pose(.64, *friend_clasp(0.010), "c_shape", "flat_hand", expr="positive"),
            pose(.71, ortho_arm((.12, .24, 1.24), (-.35, .50, -.79), (0, -1, 0)), ortho_arm((-.12, .22, 1.22), (.35, .50, .79), (0, 1, 0)), "relaxed", "relaxed", expr="positive"),
            pose(.79, expr="positive"),
            pose(1),
        ],
        "home": [
            pose(0),
            pose(.24),
            # Both flat hands rise angled inward, fingertips meeting cleanly at roof peak in front of mouth/nose.
            pose(.31, home_in_r, home_in_l, "flat_hand", "flat_hand"),
            pose(.37, home_r, home_l, "flat_hand", "flat_hand"),
            pose(.64, home_r, home_l, "flat_hand", "flat_hand"),
            pose(.68, ortho_arm((.14,.22,1.31),(-.42,.32,.85),(-1,0,-.4)),
                      ortho_arm((-.14,.22,1.31),(.42,.32,.85),(1,0,-.4)), "flat_hand", "flat_hand"),
            pose(.73, ortho_arm((.21,.17,1.12),(-.25,.56,-.79),(-1,0,0)),
                      ortho_arm((-.21,.17,1.12),(.25,.56,-.79),(1,0,0))),
            pose(.80),
            pose(1),
        ],
        "come": [
            pose(0),
            pose(.15),
            # Flat hand extends forward at shoulder height, then beckons inward toward chest.
            pose(.28, arm((.14, .39, 1.42), (0, .85, .52), (0, .52, -.85)), right_shape="flat_hand"),
            pose(.44, arm((.14, .39, 1.42), (0, .85, .52), (0, .52, -.85)), right_shape="flat_hand"),
            pose(.62, arm((.09, .21, 1.34), (0, .25, .97), (0, -1, 0)), right_shape="flat_hand"),
            pose(.72, arm((.09, .21, 1.34), (0, .25, .97), (0, -1, 0)), right_shape="flat_hand"),
            pose(.86),
            pose(1),
        ],
        "go": [
            pose(0),
            pose(.14),
            # Flat hand starts beside cheek/shoulder and sweeps forward and outward.
            pose(.28, arm((.15, .20, 1.45), (0, .25, .97), (-1, 0, 0)), right_shape="flat_hand"),
            pose(.52, arm((.22, .41, 1.39), (.25, .92, .28), (0, .28, -.96)), right_shape="flat_hand"),
            pose(.68, arm((.22, .41, 1.39), (.25, .92, .28), (0, .28, -.96)), right_shape="flat_hand"),
            pose(.85),
            pose(1),
        ],
        "you": [
            pose(0),
            pose(.15),
            # Right index finger points directly forward toward addressee.
            pose(.30, arm((.08, .37, 1.35), (0, 1, 0), (-1, 0, 0)), right_shape="point"),
            pose(.66, arm((.08, .37, 1.35), (0, 1, 0), (-1, 0, 0)), right_shape="point"),
            pose(.84),
            pose(1),
        ],
        "what": [
            pose(0),
            pose(.14, expr="question"),
            # Open hand turns palm-up in front of chest with questioning head tilt.
            pose(.30, arm((.14, .30, 1.33), (.15, .98, .10), (0, -.10, .99)), right_shape="open_hand", yaw=-.08, expr="question"),
            pose(.64, arm((.15, .31, 1.34), (.20, .97, .12), (0, -.12, .99)), right_shape="open_hand", yaw=-.10, expr="question"),
            pose(.84, expr="question"),
            pose(1),
        ],
        "yesterday": [
            pose(0),
            pose(.16),
            # Right index rises beside head, then arcs backward over right shoulder.
            pose(.30, arm((.19, .22, 1.52), (0, .15, .98), (-1, 0, 0)), right_shape="point"),
            pose(.46, arm((.21, .08, 1.52), (0, -.68, .73), (-1, 0, 0)), right_shape="point", yaw=.08),
            pose(.62, arm((.21, .08, 1.52), (0, -.68, .73), (-1, 0, 0)), right_shape="point", yaw=.08),
            pose(.82),
            pose(1),
        ],
        "i": [
            pose(0),
            pose(.16),
            # Right index points inward to center of upper chest.
            pose(.30, arm((.04, .23, 1.30), (-.40, -.90, .15), (-1, 0, 0)), right_shape="point"),
            pose(.60, arm((.04, .23, 1.30), (-.40, -.90, .15), (-1, 0, 0)), right_shape="point"),
            pose(.80),
            pose(1),
        ],
        "name": [
            pose(0),
            pose(.16),
            # Right V-hand moves forward twice in front of right shoulder.
            pose(.30, arm((.15, .25, 1.41), (0, .55, .83), (-1, 0, 0)), right_shape="v_shape"),
            pose(.42, arm((.16, .37, 1.42), (0, .75, .66), (-1, 0, 0)), right_shape="v_shape"),
            pose(.52, arm((.15, .25, 1.41), (0, .55, .83), (-1, 0, 0)), right_shape="v_shape"),
            pose(.64, arm((.16, .37, 1.42), (0, .75, .66), (-1, 0, 0)), right_shape="v_shape"),
            pose(.82),
            pose(1),
        ],
        "school": [
            pose(0),
            pose(.22),
            # Both flat hands side-by-side touching along pinky edges, thumbs out,
            # palms facing UP and BACK toward signer like an open book (ISLRTC t=0.30..0.50).
            pose(.30, ortho_arm((.036, .25, 1.37), (.06, .34, .94), (0, -.94, .34)), ortho_arm((-.036, .25, 1.37), (-.06, .34, .94), (0, -.94, .34)), "flat_hand", "flat_hand"),
            pose(.46, ortho_arm((.036, .25, 1.37), (.06, .34, .94), (0, -.94, .34)), ortho_arm((-.036, .25, 1.37), (-.06, .34, .94), (0, -.94, .34)), "flat_hand", "flat_hand"),
            # Gentle open-book tilt/lower to upper chest (ISLRTC t=0.56..0.70).
            pose(.54, ortho_arm((.040, .27, 1.31), (.08, .52, .85), (0, -.85, .52)), ortho_arm((-.040, .27, 1.31), (-.08, .52, .85), (0, -.85, .52)), "flat_hand", "flat_hand"),
            pose(.70, ortho_arm((.040, .27, 1.31), (.08, .52, .85), (0, -.85, .52)), ortho_arm((-.040, .27, 1.31), (-.08, .52, .85), (0, -.85, .52)), "flat_hand", "flat_hand"),
            pose(.78),
            pose(1),
        ],
        "sleep": [
            pose(0),
            # Forward chest lead-in so right arm clears chest/neck smoothly.
            pose(.14, ortho_arm((.10, .24, 1.32), (-.15, .35, .92), (-1, 0, 0)), ortho_arm((-.10, .24, 1.32), (-.15, .35, .92), (1, 0, 0)), "flat_hand", "flat_hand"),
            pose(.23, ortho_arm((-.06, .19, 1.40), (-.28, .20, .94), (-1, 0, 0)), ortho_arm((-.09, .18, 1.39), (-.28, .20, .94), (1, 0, 0)), "flat_hand", "flat_hand", bow=.04, roll=.22),
            # Both flat palms pressed beside left cheek while head rolls ~24° (+Z) onto hands.
            pose(.30, *sleep_pillow(), "flat_hand", "flat_hand", bow=.06, roll=.42),
            pose(.64, *sleep_pillow(), "flat_hand", "flat_hand", bow=.06, roll=.42),
            pose(.71, ortho_arm((.06, .23, 1.30), (0, .40, .92), (-1, 0, 0)), ortho_arm((-.06, .23, 1.30), (0, .40, .92), (1, 0, 0)), "flat_hand", "flat_hand", bow=.02, roll=.08),
            pose(.80),
            pose(1),
        ],
        "fine": [
            pose(0),
            pose(.14, expr="positive"),
            # ISLRTC fine: chest-to-outward brush/flick first (t=0.23..0.30).
            pose(.18, ortho_arm((.14, .19, 1.30), (.15, .80, -.58), (0, -.58, -.80)), ortho_arm((-.14, .19, 1.30), (-.15, .80, -.58), (0, -.58, -.80)), "flat_hand", "flat_hand", expr="positive"),
            pose(.26, ortho_arm((.21, .26, 1.18), (.35, .85, -.39), (0, -.39, -.92)), ortho_arm((-.21, .26, 1.18), (-.35, .85, -.39), (0, -.39, -.92)), "flat_hand", "flat_hand", expr="positive"),
            # Rise cleanly into double O-ring at chest/shoulder height, palms forward (t=0.36..0.78).
            pose(.38, ortho_arm((.19, .27, 1.33), (.08, 0, .997), (0, 1, 0)), ortho_arm((-.19, .27, 1.33), (-.08, 0, .997), (0, 1, 0)), "o_shape", "o_shape", expr="positive"),
            pose(.78, ortho_arm((.19, .27, 1.33), (.08, 0, .997), (0, 1, 0)), ortho_arm((-.19, .27, 1.33), (-.08, 0, .997), (0, 1, 0)), "o_shape", "o_shape", expr="positive"),
            pose(.88, expr="positive"),
            pose(1),
        ],
        "want": [
            pose(0),
            pose(.30),
            # Both open hands raised palms-up/back, then pull sharply down & back curled into claws.
            pose(.38, ortho_arm((.14, .30, 1.34), (.12, .28, .95), (0, -.95, .28)), ortho_arm((-.14, .30, 1.34), (-.12, .28, .95), (0, -.95, .28)), "open_hand", "open_hand", expr="eat_open"),
            pose(.44, ortho_arm((.13, .31, 1.37), (.10, .25, .96), (0, -.96, .25)), ortho_arm((-.13, .31, 1.37), (-.10, .25, .96), (0, -.96, .25)), "open_hand", "open_hand", roll=.08, expr="eat_open"),
            pose(.52, ortho_arm((.12, .22, 1.21), (0, .86, .51), (0, -.51, .86)), ortho_arm((-.12, .22, 1.21), (0, .86, .51), (0, -.51, .86)), "claw", "claw", roll=.08, bow=.05),
            pose(.66, ortho_arm((.12, .22, 1.21), (0, .86, .51), (0, -.51, .86)), ortho_arm((-.12, .22, 1.21), (0, .86, .51), (0, -.51, .86)), "claw", "claw", roll=.08, bow=.05),
            pose(.74),
            pose(1),
        ],
        "like": [
            pose(0),
            pose(.15, expr="positive"),
            # Right O-ring held beside left chest (heart area), palm forward/angled.
            pose(.26, ortho_arm((-.06, .24, 1.32), (-.15, .10, .98), (0, 1, -.10)), right_shape="o_shape", expr="positive"),
            pose(.54, ortho_arm((-.06, .24, 1.32), (-.15, .10, .98), (0, 1, -.10)), right_shape="o_shape", expr="positive"),
            pose(.66, expr="positive"),
            pose(1),
        ],
        "see": [
            pose(0),
            # Form the V on approach and keep the two extended digits as the wrist turns.
            pose(.18),
            pose(.37, ortho_arm((.09, .14, 1.51), (0, .20, .98), (0, -.98, .20)), right_shape="see_v"),
            pose(.50, ortho_arm((.10, .31, 1.46), (0, .55, .83), (0, -.83, .55)), right_shape="see_v"),
            pose(.64, ortho_arm((.11, .34, 1.43), (0, .60, .80), (0, -.80, .60)), right_shape="see_v"),
            pose(.75, ortho_arm((.22, .22, 1.17), (0, .80, -.60), (-.75, .36, .48)), right_shape="see_v"),
            pose(.88),
            pose(1),
        ],
        "give": [
            pose(0),
            pose(.32),
            # Right upturned flat hand offers straight forward at chest height.
            pose(.42, ortho_arm((.06, .24, 1.26), (0, .96, .28), (0, -.28, .96)), right_shape="flat_hand"),
            pose(.52, ortho_arm((.07, .40, 1.34), (0, .98, .20), (0, -.20, .98)), right_shape="flat_hand"),
            pose(.66, ortho_arm((.07, .40, 1.34), (0, .98, .20), (0, -.20, .98)), right_shape="flat_hand"),
            pose(.76),
            pose(1),
        ],
        "read": [
            pose(0),
            pose(.34),
            # Left flat upright page; right V-hand scans across/down facing the page.
            pose(.42, ortho_arm((.05, .26, 1.38), (-.45, .86, .24), (0, -.24, -.97)), ortho_arm((-.12, .26, 1.34), (-.05, .22, .97), (1, 0, 0)), "v_shape", "flat_hand", bow=.06, yaw=-.12),
            pose(.54, ortho_arm((.04, .26, 1.33), (-.55, .82, -.16), (0, .16, -.99)), ortho_arm((-.12, .26, 1.34), (-.05, .22, .97), (1, 0, 0)), "v_shape", "flat_hand", bow=.08, yaw=-.12),
            pose(.64, ortho_arm((.05, .26, 1.37), (-.45, .86, .24), (0, -.24, -.97)), ortho_arm((-.12, .26, 1.34), (-.05, .22, .97), (1, 0, 0)), "v_shape", "flat_hand", bow=.06, yaw=-.12),
            pose(.72, ortho_arm((.04, .26, 1.32), (-.55, .82, -.16), (0, .16, -.99)), ortho_arm((-.12, .26, 1.34), (-.05, .22, .97), (1, 0, 0)), "v_shape", "flat_hand", bow=.08, yaw=-.12),
            pose(.82),
            pose(1),
        ],
        "book": [
            pose(0),
            pose(.22),
            # Closed vertical palms hinge open symmetrically into flat upturned open book.
            pose(.30, ortho_arm((.014, .25, 1.32), (0, .35, .94), (-1, 0, 0)), ortho_arm((-.014, .25, 1.32), (0, .35, .94), (1, 0, 0)), "flat_hand", "flat_hand"),
            pose(.40, ortho_arm((.10, .28, 1.29), (.12, .96, .25), (0, -.25, .97)), ortho_arm((-.10, .28, 1.29), (-.12, .96, .25), (0, -.25, .97)), "flat_hand", "flat_hand"),
            pose(.68, ortho_arm((.11, .29, 1.29), (.14, .96, .24), (0, -.24, .97)), ortho_arm((-.11, .29, 1.29), (-.14, .96, .24), (0, -.24, .97)), "flat_hand", "flat_hand"),
            pose(.78),
            pose(1),
        ],
        "apple": [
            pose(0),
            pose(.15),
            # Right clawed hand twists gently beside right cheek/mouth.
            pose(.24, ortho_arm((.07, .22, 1.45), (-.15, .20, .97), (0, -.97, .20)), right_shape="claw", expr="eat_open"),
            pose(.32, ortho_arm((.08, .22, 1.41), (-.15, .42, .89), (-.25, -.89, .38)), right_shape="claw"),
            pose(.40, ortho_arm((.07, .22, 1.45), (-.15, .20, .97), (0, -.97, .20)), right_shape="claw", expr="eat_open"),
            pose(.49),
            pose(1),
        ],
        "banana": [
            pose(0),
            pose(.22),
            # Left hand holds imaginary upright banana; right pinches and peels down twice.
            pose(.30, ortho_arm((.02, .27, 1.43), (-.15, .15, .98), (0, -1, 0)), ortho_arm((-.02, .26, 1.32), (0, .15, .99), (1, 0, 0)), "pinched_all", "fist"),
            pose(.42, ortho_arm((.09, .29, 1.32), (.25, .75, -.61), (0, .61, .79)), ortho_arm((-.02, .26, 1.32), (0, .15, .99), (1, 0, 0)), "gathered_soft", "fist"),
            pose(.52, ortho_arm((.02, .27, 1.43), (-.15, .15, .98), (0, -1, 0)), ortho_arm((-.02, .26, 1.32), (0, .15, .99), (1, 0, 0)), "pinched_all", "fist"),
            pose(.65, ortho_arm((.09, .29, 1.31), (.25, .75, -.61), (0, .61, .79)), ortho_arm((-.02, .26, 1.32), (0, .15, .99), (1, 0, 0)), "gathered_soft", "fist"),
            pose(.74),
            pose(1),
        ],
        "mother": [
            pose(0),
            pose(.16),
            # Right index touches right side of nose (female marker), then rises beside head pointing up.
            pose(.26, ortho_arm((.05, .19, 1.48), (-.20, -.25, .95), (-1, 0, 0)), right_shape="point"),
            pose(.38, ortho_arm((.05, .19, 1.48), (-.20, -.25, .95), (-1, 0, 0)), right_shape="point"),
            pose(.48, ortho_arm((.17, .24, 1.45), (0, .10, .995), (0, 1, 0)), right_shape="point"),
            pose(.66, ortho_arm((.17, .24, 1.45), (0, .10, .995), (0, 1, 0)), right_shape="point"),
            pose(.76),
            pose(1),
        ],
        "teacher": [
            pose(0),
            pose(.22),
            # Both index fingers at chest center; right index taps across left index twice.
            pose(.30, ortho_arm((.03, .27, 1.35), (-.35, .10, .93), (-1, 0, 0)), ortho_arm((-.03, .26, 1.31), (.35, .10, .93), (1, 0, 0)), "point", "point"),
            pose(.38, ortho_arm((.02, .28, 1.31), (-.45, .10, .89), (-1, 0, 0)), ortho_arm((-.03, .26, 1.31), (.35, .10, .93), (1, 0, 0)), "point", "point"),
            pose(.46, ortho_arm((.03, .27, 1.35), (-.35, .10, .93), (-1, 0, 0)), ortho_arm((-.03, .26, 1.31), (.35, .10, .93), (1, 0, 0)), "point", "point"),
            pose(.52, ortho_arm((.02, .28, 1.31), (-.45, .10, .89), (-1, 0, 0)), ortho_arm((-.03, .26, 1.31), (.35, .10, .93), (1, 0, 0)), "point", "point"),
            pose(.60),
            pose(1),
        ],
        "now": [
            pose(0),
            pose(.24),
            # Right index points straight down with two crisp emphasis beats.
            pose(.32, ortho_arm((.11, .28, 1.39), (0, .15, -.99), (0, 1, 0)), right_shape="point", expr="emphasis"),
            pose(.41, ortho_arm((.11, .30, 1.29), (0, .15, -.99), (0, 1, 0)), right_shape="point", bow=.05),
            pose(.50, ortho_arm((.11, .28, 1.38), (0, .15, -.99), (0, 1, 0)), right_shape="point", expr="emphasis"),
            pose(.59, ortho_arm((.11, .30, 1.28), (0, .15, -.99), (0, 1, 0)), right_shape="point", bow=.05),
            pose(.68),
            pose(1),
        ],
        "love": [
            pose(0),
            # Close the hands before crossing. Release the forearms before opening the fists.
            pose(.09, expr="positive"),
            pose(.25, ortho_arm((.17, .19, 1.17), (-.37, .46, .81), (-.25, -.89, .36)), ortho_arm((-.17, .17, 1.17), (.37, .46, .81), (.25, -.89, .36)), "fist", "fist", roll=.06, expr="positive"),
            pose(.39, ortho_arm((-.075, .200, 1.35), (-.35, -.15, .92), (0, -1, 0)), ortho_arm((.075, .170, 1.35), (.35, -.15, .92), (0, -1, 0)), "fist", "fist", roll=.10, expr="positive"),
            pose(.58, ortho_arm((-.075, .200, 1.35), (-.35, -.15, .92), (0, -1, 0)), ortho_arm((.075, .170, 1.35), (.35, -.15, .92), (0, -1, 0)), "fist", "fist", roll=.14, expr="positive"),
            pose(.74, ortho_arm((.17, .18, 1.14), (-.30, .56, .77), (-.25, -.83, .46)), ortho_arm((-.17, .16, 1.14), (.30, .56, .77), (.25, -.83, .46)), "fist", "fist", roll=.06, expr="positive"),
            pose(.91, expr="positive"),
            pose(1),
        ],
        "he": [
            pose(0), pose(.14),
            # Face-side index marker, then a point across toward the indicated locus.
            pose(.34, ortho_arm((.14, .19, 1.49), (-.32, -.38, .87), (-.79, 0, -.25)), right_shape="point"),
            pose(.41, ortho_arm((.14, .19, 1.49), (-.32, -.38, .87), (-.79, 0, -.25)), right_shape="point"),
            pose(.52, ortho_arm((.04, .27, 1.42), (-.81, .55, .21), (0, -.36, .93)), right_shape="point", yaw=-.08),
            pose(.62, ortho_arm((.04, .27, 1.42), (-.81, .55, .21), (0, -.36, .93)), right_shape="point", yaw=-.08),
            pose(.83), pose(1),
        ],
        "she": [
            pose(0), pose(.20),
            # The index rises to the side of the nose, then points outward to the performer's right.
            pose(.36, ortho_arm((.073, .174, 1.49), (-.28, -.32, .91), (-1, 0, 0)), right_shape="point"),
            pose(.43, ortho_arm((.073, .174, 1.49), (-.28, -.32, .91), (-1, 0, 0)), right_shape="point"),
            pose(.54, ortho_arm((.24, .22, 1.45), (.63, .35, .69), (-.20, -.96, .1)), right_shape="point", yaw=.08),
            pose(.65, ortho_arm((.24, .22, 1.45), (.63, .35, .69), (-.20, -.96, .1)), right_shape="point", yaw=.08),
            pose(.88), pose(1),
        ],
        "we": [
            pose(0), pose(.15),
            # Both curved hands rise apart, face each other, and close together at the chest.
            pose(.31, ortho_arm((.20, .23, 1.32), (0, .27, .96), (-1, 0, 0)),
                      ortho_arm((-.20, .23, 1.32), (0, .27, .96), (1, 0, 0)), "c_shape", "c_shape"),
            pose(.47, ortho_arm((.043, .245, 1.36), (-.39, .28, .88), (-.91, -.13, -.39)),
                      ortho_arm((-.043, .224, 1.34), (.39, .28, .88), (.91, -.13, -.39)), "we_clasp", "we_clasp", bow=.05),
            pose(.61, ortho_arm((.043, .245, 1.36), (-.39, .28, .88), (-.91, -.13, -.39)),
                      ortho_arm((-.043, .224, 1.34), (.39, .28, .88), (.91, -.13, -.39)), "we_clasp", "we_clasp", bow=.05),
            pose(.84), pose(1),
        ],
        "they": [
            pose(0), pose(.19),
            # The right index sweeps across an area on the performer's left.
            pose(.34, ortho_arm((.02, .22, 1.39), (-.89, .40, .21), (0, -.36, .93)), right_shape="point", yaw=-.08),
            pose(.46, ortho_arm((.07, .33, 1.39), (-.30, .93, .20), (0, -.25, .97)), right_shape="point", yaw=-.10),
            pose(.59, ortho_arm((-.02, .26, 1.41), (-.89, .43, .14), (0, -.36, .93)), right_shape="point", yaw=-.13),
            pose(.69, ortho_arm((-.03, .25, 1.41), (-.89, .43, .14), (0, -.36, .93)), right_shape="point", yaw=-.13),
            pose(.87), pose(1),
        ],
        "computer": [
            pose(0), pose(.12),
            pose(.23, ortho_arm((.028,.20,1.39),(0,.18,.98),(0,1,0)),
                      ortho_arm((-.028,.20,1.39),(0,.18,.98),(0,1,0)), "point", "point"),
            pose(.34, ortho_arm((.19,.22,1.29),(.45,.48,.75),(0,1,0)),
                      ortho_arm((-.19,.22,1.29),(-.45,.48,.75),(0,1,0)), "point", "point"),
            pose(.46, ortho_arm((.13,.30,1.23),(0,.98,-.18),(0,-.18,-.98)),
                      ortho_arm((-.13,.30,1.23),(0,.98,-.18),(0,-.18,-.98)), "claw", "claw"),
            pose(.52, ortho_arm((.13,.30,1.23),(0,.99,.13),(0,.13,-.99)),
                      ortho_arm((-.13,.30,1.23),(0,.98,-.22),(0,-.22,-.98)), "open_hand", "claw"),
            pose(.60, ortho_arm((.13,.30,1.23),(0,.98,-.22),(0,-.22,-.98)),
                      ortho_arm((-.13,.30,1.23),(0,.99,.13),(0,.13,-.99)), "claw", "open_hand"),
            pose(.73), pose(1),
        ],
        "play": [
            pose(0), pose(.12),
            pose(.24, ortho_arm((.13,.23,1.32),(-.12,.27,.95),(0,1,0)),
                      ortho_arm((-.13,.23,1.32),(.12,.27,.95),(0,1,0)), "y_shape", "y_shape"),
            pose(.33, ortho_arm((.17,.24,1.34),(.25,.56,.79),(-.34,.75,.48)),
                      ortho_arm((-.17,.24,1.34),(-.25,.56,.79),(.34,.75,.48)), "y_shape", "y_shape"),
            pose(.43, ortho_arm((.13,.23,1.32),(-.12,.27,.95),(0,1,0)),
                      ortho_arm((-.13,.23,1.32),(.12,.27,.95),(0,1,0)), "y_shape", "y_shape"),
            pose(.53, ortho_arm((.17,.24,1.34),(.25,.56,.79),(-.34,.75,.48)),
                      ortho_arm((-.17,.24,1.34),(-.25,.56,.79),(.34,.75,.48)), "y_shape", "y_shape"),
            pose(.65, ortho_arm((.13,.23,1.32),(-.12,.27,.95),(0,1,0)),
                      ortho_arm((-.13,.23,1.32),(.12,.27,.95),(0,1,0)), "y_shape", "y_shape"),
            pose(.79), pose(1),
        ],
        "bring": [
            pose(0), pose(.12),
            pose(.20, ortho_arm((.02,.23,1.22),(-.76,.62,-.08),(0,.12,-1)),
                      ortho_arm((-.31,.22,1.21),(.78,.63,.03),(0,1,0)), "flat_hand", "flat_hand"),
            # The two flat hands come together off-center and travel across the
            # signing space as a pair. The lead hand starts slightly higher.
            pose(.29, ortho_arm((-.09,.34,1.32),(-.85,.48,-.20),(0,-.18,-1)),
                      ortho_arm((-.33,.35,1.27),(.84,.52,.14),(0,1,0)), "flat_hand", "flat_hand"),
            pose(.40, ortho_arm((.03,.31,1.30),(-.87,.47,-.16),(0,-.16,-1)),
                      ortho_arm((-.21,.33,1.26),(.83,.53,.12),(0,1,0)), "flat_hand", "flat_hand"),
            pose(.53, ortho_arm((.25,.24,1.26),(-.83,.54,-.14),(0,-.14,-1)),
                      ortho_arm((.02,.27,1.22),(.80,.58,.13),(0,1,0)), "flat_hand", "flat_hand"),
            pose(.61, ortho_arm((.25,.24,1.23),(-.83,.54,-.14),(0,-.14,-1)),
                      ortho_arm((.02,.27,1.19),(.80,.58,.13),(0,1,0)), "flat_hand", "flat_hand"),
            pose(.76), pose(1),
        ],
        "husband": [
            pose(0), pose(.045, ortho_arm((.26,.13,1.07),(-.27,.64,-.72),(-1,0,0)), right_shape="claw"),
            pose(.085, ortho_arm((.19,.20,1.33),(-.70,.44,.56),(0,-1,0)), right_shape="husband_open"),
            # Close beside the upper lip, then open into two parallel hands.
            pose(.12, ortho_arm((.13,.18,1.49),(-.86,-.22,.46),(0,-1,0)), right_shape="husband_open"),
            pose(.17, ortho_arm((.13,.18,1.49),(-.86,-.22,.46),(0,-1,0)), right_shape="husband_pinch"),
            pose(.21, ortho_arm((.13,.18,1.49),(-.86,-.22,.46),(0,-1,0)), right_shape="husband_pinch"),
            pose(.28, ortho_arm((.15,.26,1.36),(-.99,.1,0),(0,0,-1)),
                      ortho_arm((-.15,.24,1.09),(.99,.1,0),(0,0,1)), "flat_hand", "flat_hand"),
            pose(.36, ortho_arm((.115,.26,1.24),(-1,0,0),(0,0,-1)),
                      ortho_arm((-.115,.26,1.215),(1,0,0),(0,0,1)), "flat_hand", "flat_hand"),
            pose(.57, ortho_arm((.115,.26,1.24),(-1,0,0),(0,0,-1)),
                      ortho_arm((-.115,.26,1.215),(1,0,0),(0,0,1)), "flat_hand", "flat_hand"),
            pose(.64, ortho_arm((.16,.22,1.19),(-.86,.27,-.4),(0,0,-1)),
                      ortho_arm((-.16,.22,1.10),(.86,.27,-.4),(0,0,1)), "relaxed", "relaxed"),
            pose(.78), pose(1),
        ],
        "my": [
            # Close during the lift, then bring the fist inward to the chest.
            pose(0),
            pose(.12, ortho_arm((.25,.13,1.10),(-.20,.40,-.89),(-1,0,0)), right_shape="fist"),
            pose(.18, ortho_arm((.17,.23,1.30),(-.77,.25,.59),(-.20,-1,0)), right_shape="fist"),
            pose(.27, ortho_arm((.08,.15,1.35),(-.88,-.08,.47),(0,-1,0)), right_shape="fist"),
            pose(.50, ortho_arm((.075,.15,1.35),(-.88,-.08,.47),(0,-1,0)), right_shape="fist"),
            pose(.59, ortho_arm((.16,.22,1.26),(-.77,.25,.59),(-.20,-1,0)), right_shape="fist"),
            pose(.70, ortho_arm((.25,.13,1.10),(-.20,.40,-.89),(-1,0,0)), right_shape="fist"),
            pose(.82), pose(1),
        ],
        "children": [
            pose(0), pose(.12),
            # Two flat hands, palms down, sweep outward horizontally at waist/chest height.
            pose(.18, ortho_arm((.10,.28,1.26),(0,.98,-.18),(0,-.18,-1)),
                      ortho_arm((-.10,.28,1.26),(0,.98,-.18),(0,-.18,-1)), "flat_hand", "flat_hand"),
            pose(.44, ortho_arm((.34,.26,1.24),(.35,.92,-.18),(0,-.18,-1)),
                      ortho_arm((-.34,.26,1.24),(-.35,.92,-.18),(0,-.18,-1)), "flat_hand", "flat_hand"),
            pose(.62), pose(1),
        ],
        "meet": [
            pose(0), pose(.08),
            # Two flat hands facing inward approach and meet at midline.
            pose(.22, ortho_arm((.18,.30,1.30),(0,.98,.18),(-1,0,0)),
                      ortho_arm((-.18,.30,1.30),(0,.98,.18),(1,0,0)), "flat_hand", "flat_hand"),
            pose(.38, ortho_arm((.03,.31,1.30),(0,.98,.18),(-1,0,0)),
                      ortho_arm((-.03,.31,1.30),(0,.98,.18),(1,0,0)), "flat_hand", "flat_hand"),
            pose(.50, ortho_arm((.03,.31,1.30),(0,.98,.18),(-1,0,0)),
                      ortho_arm((-.03,.31,1.30),(0,.98,.18),(1,0,0)), "flat_hand", "flat_hand"),
            pose(.68), pose(1),
        ],
        "leave": [
            pose(0), pose(.08),
            # Right index rises near right shoulder and arcs forward/downward (departing).
            pose(.24, ortho_arm((.20,.22,1.46),(0,.20,.98),(0,1,0)), right_shape="point"),
            pose(.48, ortho_arm((.24,.38,1.24),(.15,.85,-.50),(0,-.50,-.85)), right_shape="point"),
            pose(.68), pose(1),
        ],
        "all": [
            pose(0), pose(.18),
            # Right index sweeps wide horizontally from left to right.
            pose(.28, ortho_arm((-.16,.28,1.34),(-.65,.75,.10),(0,-.15,-1)), right_shape="point"),
            pose(.44, ortho_arm((.06,.36,1.36),(0,.98,.10),(0,-.15,-1)), right_shape="point"),
            pose(.58, ortho_arm((.30,.28,1.30),(.65,.75,.10),(0,-.15,-1)), right_shape="point"),
            pose(.74), pose(1),
        ],
        "afternoon": [
            pose(0), pose(.16),
            # Right hand raised above right shoulder, beats forward/downward.
            pose(.28, ortho_arm((.22,.24,1.50),(0,.20,.98),(0,1,0)), right_shape="pinched_all"),
            pose(.44, ortho_arm((.22,.24,1.50),(0,.20,.98),(0,1,0)), right_shape="pinched_all"),
            pose(.56, ortho_arm((.22,.28,1.42),(0,.45,.89),(0,1,0)), right_shape="pinched_all"),
            pose(.72), pose(1),
        ],
        "carry": [
            pose(0), pose(.12),
            # Both curved hands hold an imagined load at right shoulder, then lower forward.
            pose(.22, ortho_arm((.18,.22,1.40),(0,.25,.97),(-1,0,0)),
                      ortho_arm((.04,.22,1.38),(.35,.30,.89),(-1,0,0)), "claw", "claw", roll=.10),
            pose(.42, ortho_arm((.18,.22,1.40),(0,.25,.97),(-1,0,0)),
                      ortho_arm((.04,.22,1.38),(.35,.30,.89),(-1,0,0)), "claw", "claw", roll=.10),
            pose(.56, ortho_arm((.16,.30,1.28),(0,.65,.76),(-1,0,0)),
                      ortho_arm((-.06,.30,1.28),(0,.65,.76),(1,0,0)), "claw", "claw"),
            pose(.74), pose(1),
        ],
        "create": [
            pose(0), pose(.12),
            # Two fists stack vertically at chest midline (make / cause a result).
            pose(.28, ortho_arm((.03,.28,1.34),(-.65,.75,0),(0,0,-1)),
                      ortho_arm((-.03,.28,1.24),(.65,.75,0),(0,0,1)), "fist", "fist"),
            pose(.44, ortho_arm((.02,.29,1.32),(-.50,.85,.15),(0,-.15,-1)),
                      ortho_arm((-.02,.28,1.25),(.50,.85,-.15),(0,.15,1)), "fist", "fist"),
            pose(.58, ortho_arm((.02,.29,1.32),(-.50,.85,.15),(0,-.15,-1)),
                      ortho_arm((-.02,.28,1.25),(.50,.85,-.15),(0,.15,1)), "fist", "fist"),
            pose(.74), pose(1),
        ],
        "from": [
            pose(0), pose(.12),
            # Right flat hand starts palm-up near chest and rotates forward/downward to palm-down.
            pose(.20, ortho_arm((.16,.24,1.28),(0,.98,.15),(0,-.15,1)), right_shape="flat_hand"),
            pose(.38, ortho_arm((.12,.34,1.22),(0,.85,-.52),(0,-.52,-.85)), right_shape="flat_hand"),
            pose(.50, ortho_arm((.12,.34,1.22),(0,.85,-.52),(0,-.52,-.85)), right_shape="flat_hand"),
            pose(.66), pose(1),
        ],
        "live": [
            pose(0), pose(.16),
            # Two L/point hands move downward together along sides of torso.
            pose(.28, ortho_arm((.18,.26,1.38),(0,.95,.30),(0,-.30,-1)),
                      ortho_arm((-.18,.26,1.38),(0,.95,.30),(0,-.30,-1)), "point", "point"),
            pose(.48, ortho_arm((.20,.25,1.16),(0,.95,.30),(0,-.30,-1)),
                      ortho_arm((-.20,.25,1.16),(0,.95,.30),(0,-.30,-1)), "point", "point"),
            pose(.60, ortho_arm((.20,.25,1.16),(0,.95,.30),(0,-.30,-1)),
                      ortho_arm((-.20,.25,1.16),(0,.95,.30),(0,-.30,-1)), "point", "point"),
            pose(.76), pose(1),
        ],
        "study": [
            pose(0), pose(.14),
            # Two open flat hands held side by side palms upward like an open book.
            pose(.28, ortho_arm((.08,.28,1.34),(0,.88,.48),(0,-.48,.88)),
                      ortho_arm((-.08,.28,1.34),(0,.88,.48),(0,-.48,.88)), "flat_hand", "flat_hand"),
            pose(.56, ortho_arm((.08,.28,1.34),(0,.88,.48),(0,-.48,.88)),
                      ortho_arm((-.08,.28,1.34),(0,.88,.48),(0,-.48,.88)), "flat_hand", "flat_hand"),
            pose(.74), pose(1),
        ],
        "woman": [
            pose(0), pose(.14),
            # Right index finger touches side of nose.
            pose(.30, ortho_arm((.05,.17,1.49),(-.25,-.30,.92),(-1,0,0)), right_shape="point"),
            pose(.56, ortho_arm((.05,.17,1.49),(-.25,-.30,.92),(-1,0,0)), right_shape="point"),
            pose(.72), pose(1),
        ],
        "man": [
            pose(0), pose(.18),
            # Right pinched hand touches upper lip / cheek (mustache cue).
            pose(.36, ortho_arm((.04,.17,1.49),(-.25,-.30,.92),(-1,0,0)), right_shape="pinched_all"),
            pose(.62, ortho_arm((.04,.17,1.49),(-.25,-.30,.92),(-1,0,0)), right_shape="pinched_all"),
            pose(.78), pose(1),
        ],
        "girl": [
            pose(0), pose(.18),
            # Right index touches nose, then flat hand palm down indicates height near brow.
            pose(.32, ortho_arm((.05,.17,1.49),(-.25,-.30,.92),(-1,0,0)), right_shape="point"),
            pose(.54, ortho_arm((.20,.26,1.52),(0,.98,-.15),(0,-.15,-1)), right_shape="flat_hand"),
            pose(.66, ortho_arm((.20,.26,1.52),(0,.98,-.15),(0,-.15,-1)), right_shape="flat_hand"),
            pose(.80), pose(1),
        ],
        "tonight": [
            pose(0), pose(.16),
            # Right index points downward (now/today), then gathered hand lowers in front of chest (night).
            pose(.30, ortho_arm((.12,.28,1.36),(0,.15,-.99),(0,1,0)), right_shape="point"),
            pose(.52, ortho_arm((.10,.28,1.22),(0,.70,-.70),(0,-.70,-.70)), right_shape="gathered_soft"),
            pose(.64, ortho_arm((.10,.28,1.18),(0,.70,-.70),(0,-.70,-.70)), right_shape="gathered_soft"),
            pose(.78), pose(1),
        ],
        "understand": [
            pose(0), pose(.14),
            # Right index rises to right temple/forehead and holds.
            pose(.30, ortho_arm((.14,.19,1.53),(-.15,-.20,.97),(-1,0,0)), right_shape="point"),
            pose(.58, ortho_arm((.14,.19,1.53),(-.15,-.20,.97),(-1,0,0)), right_shape="point"),
            pose(.74), pose(1),
        ],
        "stop": [
            pose(0), pose(.18),
            # Right open flat hand palm outward pushes forward at chest height.
            pose(.34, ortho_arm((.10,.26,1.34),(0,.15,.99),(0,1,0)), right_shape="flat_hand"),
            pose(.52, ortho_arm((.10,.36,1.34),(0,.20,.98),(0,1,0)), right_shape="flat_hand"),
            pose(.62, ortho_arm((.10,.36,1.34),(0,.20,.98),(0,1,0)), right_shape="flat_hand"),
            pose(.76), pose(1),
        ],
        "know": [
            pose(0), pose(.14),
            # Right flat/curved hand taps right temple.
            pose(.30, ortho_arm((.13,.19,1.54),(-.20,-.20,.96),(-1,0,0)), right_shape="flat_hand"),
            pose(.52, ortho_arm((.13,.19,1.54),(-.20,-.20,.96),(-1,0,0)), right_shape="flat_hand"),
            pose(.70), pose(1),
        ],
        "boy": [
            pose(0), pose(.10),
            # Right pinched hand touches upper lip, then flat hand palm down at shoulder height.
            pose(.20, ortho_arm((.04,.18,1.49),(-.25,-.30,.92),(-1,0,0)), right_shape="pinched_all"),
            pose(.34, ortho_arm((.24,.26,1.32),(0,.98,-.18),(0,-.18,-1)), right_shape="flat_hand"),
            pose(.50, ortho_arm((.24,.26,1.32),(0,.98,-.18),(0,-.18,-1)), right_shape="flat_hand"),
            pose(.68), pose(1),
        ],
        "father": [
            pose(0), pose(.12),
            # Right pinched hand touches upper lip, then index rises beside right shoulder.
            pose(.24, ortho_arm((.04,.18,1.49),(-.25,-.30,.92),(-1,0,0)), right_shape="pinched_all"),
            pose(.42, ortho_arm((.22,.24,1.48),(0,.15,.99),(0,1,0)), right_shape="point"),
            pose(.56, ortho_arm((.22,.24,1.48),(0,.15,.99),(0,1,0)), right_shape="point"),
            pose(.72), pose(1),
        ],
        "doctor": [
            pose(0), pose(.12),
            # Right fingers tap pulse on upturned left wrist.
            pose(.22, ortho_arm((-.08,.29,1.26),(-.70,.70,0),(0,0,-1)),
                      ortho_arm((-.12,.28,1.20),(.60,.78,.15),(0,-.20,1)), "flat_hand", "flat_hand"),
            pose(.34, ortho_arm((-.10,.28,1.22),(-.70,.70,0),(0,0,-1)),
                      ortho_arm((-.12,.28,1.20),(.60,.78,.15),(0,-.20,1)), "flat_hand", "flat_hand"),
            pose(.44, ortho_arm((-.08,.29,1.26),(-.70,.70,0),(0,0,-1)),
                      ortho_arm((-.12,.28,1.20),(.60,.78,.15),(0,-.20,1)), "flat_hand", "flat_hand"),
            pose(.54, ortho_arm((-.10,.28,1.22),(-.70,.70,0),(0,0,-1)),
                      ortho_arm((-.12,.28,1.20),(.60,.78,.15),(0,-.20,1)), "flat_hand", "flat_hand"),
            pose(.70), pose(1),
        ],
        "hospital": [
            pose(0), pose(.12),
            # Right hand touches left upper arm, then both flat hands hold horizontally at chest.
            pose(.24, ortho_arm((-.12,.20,1.36),(-.95,.25,.15),(0,-1,0)), right_shape="flat_hand"),
            pose(.42, ortho_arm((.08,.28,1.34),(-.75,.65,0),(0,0,-1)),
                      ortho_arm((-.08,.28,1.22),(.75,.65,0),(0,0,1)), "flat_hand", "flat_hand"),
            pose(.60, ortho_arm((.08,.28,1.34),(-.75,.65,0),(0,0,-1)),
                      ortho_arm((-.08,.28,1.22),(.75,.65,0),(0,0,1)), "flat_hand", "flat_hand"),
            pose(.76), pose(1),
        ],
        "hungry": [
            pose(0), pose(.12),
            # Right flat/curved hand presses against stomach.
            pose(.26, ortho_arm((.04,.22,1.15),(-.75,.55,-.25),(0,-1,0)), right_shape="flat_hand"),
            pose(.48, ortho_arm((.02,.22,1.13),(-.75,.55,-.25),(0,-1,0)), right_shape="flat_hand"),
            pose(.66), pose(1),
        ],
        "thirsty": [
            pose(0), pose(.12),
            # Right pinched hand touches mouth, then flat hand strokes down throat.
            pose(.22, ortho_arm((.03,.18,1.46),(-.25,-.30,.92),(0,-1,0)), right_shape="pinched_all"),
            pose(.38, ortho_arm((.03,.18,1.38),(-.50,.20,.84),(0,-1,0)), right_shape="flat_hand"),
            pose(.54, ortho_arm((.04,.19,1.30),(-.55,.25,.80),(0,-1,0)), right_shape="flat_hand"),
            pose(.70), pose(1),
        ],
        "need": [
            pose(0), pose(.14),
            # Both curved/hooked hands pull downward together in front of chest.
            pose(.28, ortho_arm((.14,.28,1.36),(0,.85,.52),(0,-.52,-1)),
                      ortho_arm((-.14,.28,1.36),(0,.85,.52),(0,-.52,-1)), "claw", "claw"),
            pose(.50, ortho_arm((.14,.28,1.22),(0,.90,-.40),(0,-.40,-1)),
                      ortho_arm((-.14,.28,1.22),(0,.90,-.40),(0,-.40,-1)), "claw", "claw"),
            pose(.62, ortho_arm((.14,.28,1.22),(0,.90,-.40),(0,-.40,-1)),
                      ortho_arm((-.14,.28,1.22),(0,.90,-.40),(0,-.40,-1)), "claw", "claw"),
            pose(.76), pose(1),
        ],
        "brother": [
            pose(0), pose(.10),
            # Right pinched hand touches upper lip, then flat hand palm down sweeps outward at shoulder height.
            pose(.20, ortho_arm((.04,.18,1.49),(-.25,-.30,.92),(-1,0,0)), right_shape="pinched_all"),
            pose(.38, ortho_arm((.20,.26,1.38),(0,.98,-.15),(0,-.15,-1)), right_shape="flat_hand"),
            pose(.56, ortho_arm((.34,.26,1.38),(0,.98,-.15),(0,-.15,-1)), right_shape="flat_hand"),
            pose(.72), pose(1),
        ],
        "family": [
            pose(0), pose(.12),
            # Both hands arc forward from midline and meet in front of chest.
            pose(.24, ortho_arm((.06,.28,1.32),(-.40,.88,0),(0,0,-1)),
                      ortho_arm((-.06,.28,1.32),(.40,.88,0),(0,0,-1)), "pinched_all", "pinched_all"),
            pose(.42, ortho_arm((.16,.32,1.30),(0,.98,0),(-1,0,0)),
                      ortho_arm((-.16,.32,1.30),(0,.98,0),(1,0,0)), "flat_hand", "flat_hand"),
            pose(.56, ortho_arm((.04,.32,1.30),(-.45,.88,0),(-1,0,0)),
                      ortho_arm((-.04,.32,1.30),(.45,.88,0),(1,0,0)), "flat_hand", "flat_hand"),
            pose(.74), pose(1),
        ],
        "sister": [
            pose(0), pose(.10),
            # Right index touches side of nose, then flat hand palm down sweeps outward at shoulder height.
            pose(.22, ortho_arm((.05,.18,1.49),(-.25,-.30,.92),(-1,0,0)), right_shape="point"),
            pose(.38, ortho_arm((.20,.26,1.38),(0,.98,-.15),(0,-.15,-1)), right_shape="flat_hand"),
            pose(.56, ortho_arm((.34,.26,1.38),(0,.98,-.15),(0,-.15,-1)), right_shape="flat_hand"),
            pose(.72), pose(1),
        ],
        "evening": [
            pose(0), pose(.12),
            # Right open hand starts high above right shoulder and lowers while closing at chest height.
            pose(.24, ortho_arm((.22,.26,1.52),(0,.20,.98),(0,1,0)), right_shape="open_hand"),
            pose(.48, ortho_arm((.18,.28,1.26),(0,.85,.50),(0,-.50,.85)), right_shape="gathered_soft"),
            pose(.62, ortho_arm((.16,.28,1.22),(0,.85,.50),(0,-.50,.85)), right_shape="gathered_soft"),
            pose(.76), pose(1),
        ],
        "morning": [
            pose(0), pose(.12),
            # Right gathered hand rises and opens upward in front of right shoulder.
            pose(.24, ortho_arm((.18,.28,1.24),(0,.85,.50),(0,-.50,.85)), right_shape="gathered_soft"),
            pose(.48, ortho_arm((.22,.26,1.52),(0,.20,.98),(0,1,0)), right_shape="open_hand"),
            pose(.62, ortho_arm((.22,.26,1.52),(0,.20,.98),(0,1,0)), right_shape="open_hand"),
            pose(.76), pose(1),
        ],
        "night": [
            pose(0), pose(.12),
            # Right flat hand covers eyes/face briefly, then thumb-up moves outward to right.
            pose(.26, ortho_arm((.04,.17,1.51),(-.15,-.20,.97),(0,-1,0)), right_shape="flat_hand"),
            pose(.48, ortho_arm((.22,.26,1.38),(0,.20,.98),(0,1,0)), right_shape="thumb_up"),
            pose(.60, ortho_arm((.24,.26,1.38),(0,.20,.98),(0,1,0)), right_shape="thumb_up"),
            pose(.74), pose(1),
        ],
        "time": [
            pose(0), pose(.12),
            # Right index taps the back of the left wrist (watch locus).
            pose(.26, ortho_arm((-.08,.29,1.28),(-.70,.70,0),(0,0,-1)),
                      ortho_arm((-.12,.28,1.22),(.60,.78,-.15),(0,-.15,-1)), "point", "flat_hand"),
            pose(.40, ortho_arm((-.10,.28,1.24),(-.70,.70,0),(0,0,-1)),
                      ortho_arm((-.12,.28,1.22),(.60,.78,-.15),(0,-.15,-1)), "point", "flat_hand"),
            pose(.54, ortho_arm((-.08,.29,1.28),(-.70,.70,0),(0,0,-1)),
                      ortho_arm((-.12,.28,1.22),(.60,.78,-.15),(0,-.15,-1)), "point", "flat_hand"),
            pose(.70), pose(1),
        ],
        "stand": [
            pose(0), pose(.12),
            # Right V-hand stands upright on upturned left flat palm.
            pose(.28, ortho_arm((.02,.29,1.34),(0,.15,-.99),(0,1,0)),
                      ortho_arm((-.02,.28,1.18),(.70,.70,0),(0,0,1)), "v_shape", "flat_hand"),
            pose(.54, ortho_arm((.02,.29,1.34),(0,.15,-.99),(0,1,0)),
                      ortho_arm((-.02,.28,1.18),(.70,.70,0),(0,0,1)), "v_shape", "flat_hand"),
            pose(.72), pose(1),
        ],
        "wait": [
            pose(0), pose(.14),
            # Right open flat hand rests near right cheek with slight leftward head tilt.
            pose(.30, ortho_arm((.13,.19,1.46),(0,.20,.98),(-1,0,0)), right_shape="flat_hand", roll=.10),
            pose(.58, ortho_arm((.13,.19,1.46),(0,.20,.98),(-1,0,0)), right_shape="flat_hand", roll=.10),
            pose(.76), pose(1),
        ],
        "small": [
            pose(0), pose(.12),
            # Both flat hands facing inward move closer together at chest height.
            pose(.22, ortho_arm((.18,.30,1.30),(0,.98,.15),(-1,0,0)),
                      ortho_arm((-.18,.30,1.30),(0,.98,.15),(1,0,0)), "flat_hand", "flat_hand"),
            pose(.42, ortho_arm((.06,.30,1.30),(0,.98,.15),(-1,0,0)),
                      ortho_arm((-.06,.30,1.30),(0,.98,.15),(1,0,0)), "flat_hand", "flat_hand"),
            pose(.56, ortho_arm((.06,.30,1.30),(0,.98,.15),(-1,0,0)),
                      ortho_arm((-.06,.30,1.30),(0,.98,.15),(1,0,0)), "flat_hand", "flat_hand"),
            pose(.72), pose(1),
        ],
        "because": [
            pose(0), pose(.12),
            # Right open/curved hand palm-up extends slightly forward in front of chest.
            pose(.26, ortho_arm((.12,.28,1.28),(0,.92,.38),(0,-.38,.92)), right_shape="open_hand"),
            pose(.52, ortho_arm((.12,.34,1.28),(0,.92,.38),(0,-.38,.92)), right_shape="open_hand"),
            pose(.70), pose(1),
        ],
        "child": [
            pose(0), pose(.28),
            # Right flat hand palm-down at chest height indicates a child's stature, then lowers.
            pose(.38, ortho_arm((.19,.26,1.32),(0,1,0),(0,0,-1)), right_shape="flat_hand"),
            pose(.46, ortho_arm((.19,.26,1.31),(0,1,0),(0,0,-1)), right_shape="flat_hand"),
            pose(.55, ortho_arm((.19,.26,1.29),(0,1,0),(0,0,-1)), right_shape="flat_hand"),
            pose(.72), pose(1),
        ],
    }
    for entry in load_catalog()["entries"]:
        word = entry["word"]
        from .reference_motion import refine_frames
        registry.register(SignDefinition(
            word=word, language="isl", frames=refine_frames(word, motions[word]),
            duration_scale=entry["motion_review"]["reference_end_seconds"] - entry["motion_review"]["reference_start_seconds"],
            description="Manually reconstructed reference candidate: " + entry["reference"]["title"],
            category="reference_candidate", review_status="unreviewed", confidence=.5,
            is_two_handed=word in {
                "help", "sorry", "happy", "friend", "home", "school", "sleep", "fine",
                "want", "read", "book", "banana", "teacher", "love", "we", "computer", "play", "bring",
                "husband", "children", "meet", "carry", "create", "live", "study",
                "doctor", "hospital", "need",
                "family", "time", "stand", "small",
            },
            tags=["reference_candidate", entry["id"]],
            notes=["source: " + entry["reference"]["url"], "Signer review pending; not a verified translation."],
        ))
