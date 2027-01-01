"""The sentence engine of the public website. Runs inside the visitor's browser (Pyodide).

start(words) once, then plan(...) and render(...). JSON text goes in and comes out.
Pure Python: nothing here or below may import a package outside the standard library.
"""
import json
import os

os.environ['SIGNIFY_MOTION_SOURCE'] = 'auto'

from export.direct_motion import build_motion, load_rest  # noqa: E402
from pipeline.planner import plan_text  # noqa: E402
from signs import get_registry, motion_files  # noqa: E402
from signs.hand_poses import HAND_POSES  # noqa: E402
from signs.reference_handshapes import register_handshapes  # noqa: E402
from signs.reference_signs import register_reference_candidates  # noqa: E402

usable, loaded, pending = set(), set(), {'built_in': False}


def start(words):
    """words: the converted signs that may be used. Their movement is downloaded when needed."""
    usable.update(json.loads(words))
    motion_files.available_words = lambda source: set(usable)
    register_handshapes(HAND_POSES)


def plan(text, mode, tone):
    """Return the plan and the signs whose movement is still missing."""
    text = ' '.join(text.split())
    length = max(1, len(text.split()) * 3)
    result = plan_text(text, [{'start': 0, 'end': length, 'text': text}], mode, None if tone == 'auto' else tone)
    need = sorted({u['word'] for u in result['units']} & usable - loaded) if result['can_render'] else []
    pending['plan'] = result
    return json.dumps({'plan': result, 'need': need})


def render(motions):
    """motions: a list of motion files, one for each sign that plan() asked for."""
    from animation.clause_motion import ACTIVE
    for data in json.loads(motions):
        motion_files.validate(data)
        pending[data['word']] = motion_files.to_sign(data)
        get_registry().register(pending[data['word']])
        ACTIVE[data['word']] = tuple(data['active'])
        loaded.add(data['word'])
    result = pending['plan']
    if not pending['built_in'] and {u['word'] for u in result['units'] if not u.get('unsupported')} - loaded:
        # Hand-built signs are slow to prepare, so wait until a converted one is missing.
        register_reference_candidates(get_registry())
        for word in loaded:
            get_registry().register(pending[word])
        pending['built_in'] = True
    profile, details = build_motion(result, load_rest(), lambda registry: loaded)
    details['grammar_plan'] = result
    details['timing'] = 'authored_preview_not_speech_aligned'
    return json.dumps({'motion': profile, 'animation': details}, separators=(',', ':'))
