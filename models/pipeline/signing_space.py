"""Timed reference-motion candidates with absolute, clip-local locations."""
from collections import defaultdict

# Angles are measured in the performer's space, with positive toward their right.
BEARINGS = (-.55, .55, 0, -.90, .90, -.28, .28)


def build_signing_space(clauses, context):
    locations = {}
    by_clause = defaultdict(list)
    for reference in context['references']:
        mention = reference['mention']
        word = reference.get('pronoun')
        speaker = reference.get('speaker')
        if not word or reference['status'] != 'proposed' or not speaker:
            continue
        clause = clauses[mention['clause_id']]
        if speaker != clause['speaker'] or any(mark in clause['source_text'] for mark in '"“”'):
            continue
        if any(unit['role'] == 'isolated' for unit in clause['units']):
            continue
        candidate = reference['candidates'][0]
        members = candidate.get('members', [])
        if not members:
            continue
        identities = ([candidate['identity']] if candidate['kind'] == 'person' else
                      candidate.get('member_ids', [name.casefold() for name in members]))
        if len(set(identities) - locations.keys()) > len(BEARINGS) - len(locations):
            continue
        for key, name in zip(identities, members):
            if key not in locations:
                locations[key] = {'id': key, 'label': name, 'bearing': BEARINGS[len(locations)]}
        target = {'speaker': speaker, 'members': [locations[k] for k in identities],
                  'evidence': candidate, 'mention': mention}
        # The WE gesture includes the current speaker. Its outward cue marks
        # the other members; the signing avatar represents the current speaker.
        target['bearings'] = sorted(locations[k]['bearing'] for k in identities
                                    if word != 'we' or k != speaker.casefold())
        if word == 'they' and candidate.get('collective') and len(target['bearings']) == 1:
            center = target['bearings'][0]
            target['bearings'] = [center-.12, center+.12]
        if target['bearings']:
            reference['signing_target'] = target
            by_clause[clause['id']].append({'word': word, 'signing_target': target})

    units = []
    for clause_id, references in by_clause.items():
        clause = clauses[clause_id]
        start, end = clause['source_start'], clause['source_end']
        if start >= end:
            continue
        # Divide the clause window at the midpoints of multiple references.
        boundaries = [start] + [(a['signing_target']['mention']['source_end'] +
                                 b['signing_target']['mention']['source_start']) / 2
                                for a, b in zip(references, references[1:])] + [end]
        for unit, left, right in zip(references, boundaries, boundaries[1:]):
            mention = unit['signing_target']['mention']
            if right-left > 3:
                # Keep a preview near the spoken pronoun even in a long clause.
                center = (mention['source_start'] + mention['source_end']) / 2
                earlier = 2 if unit['word'] == 'we' else 1.5
                left = max(left, center-earlier)
                right = min(right, left+3)
            if left < right:
                units.append(dict(unit, source_start=left, source_end=right, clause_id=clause_id))
    return {'locations': list(locations.values()), 'units': units}


def _temporal_preview(clause):
    """Schedule only complete components, with their own source clocks and rests."""
    if clause['features']['clause_type'] != 'temporal_frame' or not clause['speaker']:
        return []
    if any(mark in clause['source_text'] for mark in '"“”'):
        return []
    selected = []
    for index, part in enumerate(clause['structure']):
        ids = set(part['token_ids'])
        units = [u for u in clause['units'] if ids.intersection(u['source_token_ids'])]
        if not units or any(u['unsupported'] for u in units):
            continue
        if any(u['word'] in {'we', 'they', 'it'} and 'signing_target' not in u for u in units):
            continue
        if any(s['speaker'] != clause['speaker'] for u in units for s in u['source_spans']):
            continue
        start, end = part['source_start'], part['source_end']
        if end <= start or (selected and start < selected[-1]['source_end']):
            continue
        # Keep the semantic order within each component. The enclosing face
        # cue follows the media clock separately, including across pauses.
        for i, unit in enumerate(units):
            selected.append(dict(unit, component_index=index, nonmanuals=[],
                                 source_start=start+(end-start)*i/len(units),
                                 source_end=end if i+1 == len(units) else start+(end-start)*(i+1)/len(units)))
    return selected if any('signing_target' in unit for unit in selected) else []


def select_preview(plan):
    """Prefer complete sentences, then timed components, then resolved pointing."""
    space = plan.get('discourse', {}).get('signing_space') or {}
    references = space.get('units', [])
    sentences = [unit for clause in plan['clauses'] if clause['review_status'] == 'candidate'
                 and any('signing_target' in u for u in clause['units']) for unit in clause['units']]
    components = [unit for clause in plan['clauses'] for unit in _temporal_preview(clause)]
    if components:
        covered = {u['clause_id'] for u in sentences + components}
        other = [u for u in references if u['clause_id'] not in covered]
        return 'component_preview', sorted(sentences + components + other, key=lambda u: u['source_start'])
    if sentences:
        return 'sentence_preview', sentences
    return 'reference_preview', references
