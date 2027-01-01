"""One entry point for planning signs, shared by the backend and the public website."""
from pipeline.sentence_tone import add_tones, strip_cues


def plan_text(text, segments=None, mode='grammar', tone=None):
    """Plan the signs, and give each sentence one tone: detected, or chosen by the user."""
    spoken = strip_cues(text)
    if spoken.strip(' .?!,') and spoken != " ".join(text.split()):
        # Laughter and emoji set the tone. They are not words to sign.
        plan = _plan_signs(spoken, segments and [s for s in ({**s, 'text': strip_cues(s['text'])} for s in segments) if s['text'].strip(' .?!,')], mode)
    else:
        plan = _plan_signs(text, segments, mode)
    return add_tones(plan, text, tone)


def _plan_signs(text, segments, mode):
    if mode == 'grammar':
        from pipeline.isl_grammar import build_isl_plan
        return build_isl_plan(text, segments)
    if mode != 'vocabulary':
        raise ValueError('Unknown planning mode')
    from pipeline.demo_plan import build_demo_plan
    segments = segments if segments is not None else [{'start': 0, 'end': max(1, len(text.split())*3), 'text': text}]
    return {'mode': 'vocabulary', 'status': 'vocabulary_review', 'can_render': True,
            'input_text': text, 'units': build_demo_plan(text, segments), 'clauses': [],
            'warnings': ['Isolated vocabulary review in input order; not sentence translation.']}
