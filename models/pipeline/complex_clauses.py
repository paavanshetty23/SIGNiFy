"""Bounded analysis of topic–comment and time-framed discourse clauses."""
import re

# Phase, brow weight, and head pitch in radians. These authored movements
# visualize clause scope while the linguistic realization awaits review.
BOUNDARY_CURVES = {
    'topic_boundary': ((0, 0, 0), (.22, .30, .055), (.76, .30, .055), (1, 0, 0)),
    'temporal_boundary': ((0, 0, 0), (.22, .42, .05), (.65, .42, .07), (.82, .32, -.025), (1, 0, 0)),
}


# Each production spells out the semantic roles and the motion it needs.
# Missing constructions stay explicit, including multiword meanings.
PREDICATES = (
    (r"(?P<owner>my) (?P<person>husband's) (?P<place>home)",
     [('owner', 'possessor', 'my'), ('person', 'subject', 'husband'), ('place', 'location', 'home')]),
    (r"(?P<who>we're) (?P<verb>playing)",
     [('who', 'subject', 'we'), ('verb', 'predicate', 'play')]),
    (r'(?P<who>we) (?P<verb>bring) (?P<object>food)',
     [('who', 'subject', 'we'), ('object', 'object', 'food'), ('verb', 'predicate', 'bring')]),
    (r"(?P<subject>it's) (?P<duration>(?:in )?(?:the )?whole afternoon)",
     [('subject', 'subject', 'it'), ('duration', 'duration', 'all afternoon')]),
    (r'(?P<verb>drop off) (?P<object>the (?:kids|children)) (?P<place>at school)',
     [('object', 'object', 'children'), ('place', 'location', 'school'), ('verb', 'predicate', 'drop off')]),
    (r'(?P<who>we) (?P<all>all )?(?P<verb>meet) (?P<position>at) (?P<owner>my) (?P<place>house)',
     [('who', 'subject', 'we'), ('all', 'quantifier', 'all'), ('owner', 'possessor', 'my'),
      ('place', 'location', 'home'), ('verb', 'predicate', 'meet')]),
    (r'(?P<who>we) (?P<verb>leave|go)',
     [('who', 'subject', 'we'), ('verb', 'predicate', None)]),
    (r'(?P<who>we) (?P<verb>carry around) (?P<place>in our pockets)',
     [('who', 'subject', 'we'), ('place', 'location', 'in our pockets'), ('verb', 'predicate', 'carry around')]),
    (r'(?P<who>they) (?P<verb>create) (?P<object>a disconnect (?:of|from) reality)',
     [('who', 'subject', 'they'), ('object', 'result', 'disconnect from reality'), ('verb', 'predicate', 'create')]),
)

SUBJECT_START = {"we", "we're", "they", "they're", "my", "it's", "drop"}


def _component_units(tokens):
    offsets = []
    at = 0
    for token in tokens:
        offsets.append(at)
        at += len(token['text']) + 1
    text = ' '.join(t['text'] for t in tokens)
    for pattern, roles in PREDICATES:
        match = re.fullmatch(pattern, text)
        if not match:
            continue
        units = []
        for group, role, word in roles:
            start, end = match.span(group)
            if start < 0:
                continue
            source = [token for token, pos in zip(tokens, offsets) if start <= pos < end]
            word = word or match[group]
            units.append({'gloss': word.upper(), 'word': word, 'role': role,
                          'source_token_ids': [t['id'] for t in source]})
        return units
    return []


def _split_coordination(tokens, separator=','):
    """Keep each source span and retain explicit THEN as a sequence boundary."""
    parts, start, relation = [], 0, 'main'
    for i, token in enumerate(tokens):
        if i <= start:
            continue
        word = token['text']
        following = tokens[i+1:i+3]
        then = bool(following and following[0]['text'] == 'then')
        next_subject = following[1:] if then else following
        join = word == 'and' and next_subject and next_subject[0]['text'] in SUBJECT_START
        if word == separator or join:
            parts.append((relation, tokens[start:i]))
            start = i+1+int(join and then)
            relation = 'sequence' if word == separator or then else 'coordination'
    if start < len(tokens):
        parts.append((relation, tokens[start:]))
    return parts


def _when_parts(tokens, words):
    start = 1 if words[0] == 'but' else 0
    if words[start:start+1] != ['when'] or ',' not in words[start+1:]:
        return []
    boundary = words.index(',', start+1)
    premise = _split_coordination(tokens[start+1:boundary])
    main = _split_coordination(tokens[boundary+1:])
    if not premise or not main:
        return []
    return [('temporal_frame', part) for _, part in premise] + main


def _topic_parts(tokens, words):
    for i in range(1, len(words)-1):
        if words[i:i+2] != ['thing', 'about'] or words[i-1] not in {'great', 'good', 'bad'}:
            continue
        relative = next((j for j in range(i+2, len(words)-1) if words[j] == 'that'), None)
        complement = next((j for j in range(i+2, len(words)-1) if words[j:j+2] == ['is', 'that']), None)
        if relative and complement and i+2 < relative < complement and tokens[complement+2:]:
            return [('topic', tokens[max(0, i-2):relative]),
                    ('relative_clause', tokens[relative+1:complement]), ('comment', tokens[complement+2:])]
    return []


def analyze_complex_clause(tokens):
    """Expose scope and missing motions without treating an embedding as flat glosses."""
    words = [t['text'] for t in tokens]
    if not words:
        return None
    parts = _when_parts(tokens, words)
    construction = 'temporal_frame'
    if not parts:
        parts = _topic_parts(tokens, words)
        construction = 'topic_comment'
    if not parts:
        return None
    structures, units = [], []
    for relation, span in parts:
        if not span:
            continue
        if relation == 'topic' and [t['text'] for t in span[-2:]] in (['these', 'computers'], ['those', 'computers']):
            parsed = [{'gloss': 'COMPUTER', 'word': 'computer', 'role': 'topic',
                       'source_token_ids': [span[-1]['id']]}]
        else:
            parsed = _component_units(span)
        structures.append({'relation': relation, 'token_ids': [t['id'] for t in span],
                           'source_start': span[0]['source_start'], 'source_end': span[-1]['source_end'],
                           'char_start': span[0]['char_start'], 'char_end': span[-1]['char_end'],
                           'candidate_gloss': ' '.join(u['gloss'] for u in parsed)})
        units.extend(parsed)
    understood = {i for unit in units for i in unit['source_token_ids']}
    relations = {'topic_comment': ('topic_boundary', {'topic', 'relative_clause'}),
                 'temporal_frame': ('temporal_boundary', {'temporal_frame'})}
    kind, scope = relations[construction]
    scoped_parts = [part for part in structures if part['relation'] in scope]
    cue = {'kind': kind, 'scope': 'topic and relative clause' if construction == 'topic_comment' else 'time frame',
           'source_token_ids': [i for part in scoped_parts for i in part['token_ids']],
           'source_start': scoped_parts[0]['source_start'], 'source_end': scoped_parts[-1]['source_end'],
           'curve': BOUNDARY_CURVES[kind],
           'status': 'candidate_pending_signer_review'}
    return {'construction': construction, 'structures': structures, 'units': units,
            'nonmanuals': [cue],
            'unresolved_input': [t['original'] for t in tokens if t['id'] not in understood and t['text'] != ',']}
