"""Local reference proposals with source evidence. Never rewrites the ISL plan."""

PERSON_WORDS = {
    'woman': 'female', 'girl': 'female', 'mother': 'female', 'sister': 'female',
    'man': 'male', 'boy': 'male', 'father': 'male', 'brother': 'male',
}
PERSON_PRONOUNS = {'she': 'female', 'her': 'female', 'he': 'male', 'him': 'male'}
DETERMINERS = {'a', 'an', 'the', 'this', 'that', 'my', 'your'}
REFERENT_NOUNS = {*PERSON_WORDS, 'book', 'apple', 'banana', 'food', 'water',
                  'school', 'home', 'friend', 'teacher', 'child', 'character'}
VERBAL_PREDICATES = {'is', 'was', 'means', 'makes', 'made', 'helps', 'helped'}
FIRST_PERSON = {'i', 'me', 'my', 'mine'}
SPATIAL_PRONOUNS = {'he', 'she', 'we', 'they'}
PLURAL_CONTRACTIONS = {"we're": 'we', "they're": 'they'}
DISCOURSE_NOUNS = {'example', 'idea', 'picture', 'point', 'story'}
DEMONSTRATIVE_OBJECT_VERBS = {'mention', 'say', 'said', 'throw', 'include', 'bring'}
DEMONSTRATIVE_OBJECT_CONTINUATIONS = {'in', 'into', 'again', 'here', 'there', 'when'}
ACTION_PROVERBS = {'do', 'does', 'did', 'doing', 'done'}
COLLECTIVE_NOUNS = {'girls', 'boys', 'children', 'kids', 'parents', 'students', 'volunteers', 'friends',
                    'girlfriends', 'coworkers', 'computers'}


def _evidence(text, clause, tokens, kind):
    return {
        'kind': kind,
        'clause_id': clause['id'],
        'text': text[tokens[0]['char_start']:tokens[-1]['char_end']],
        'char_start': tokens[0]['char_start'], 'char_end': tokens[-1]['char_end'],
        'source_start': tokens[0]['source_start'], 'source_end': tokens[-1]['source_end'],
    }


def _person_alias(tokens):
    # Associate a name with a category only when the transcript states it.
    # Initial capitals alone never determine a person's gender.
    if len(tokens) == 4 and tokens[0]['original'].istitle() and tokens[0]['text'] not in (
        FIRST_PERSON | {'he', 'she', 'it', 'that', 'this', 'you', 'they', 'we'}
    ):
        if tokens[1]['text'] in {'is', 'was'} and tokens[2]['text'] in {'a', 'an'}:
            return PERSON_WORDS.get(tokens[3]['text'])
    return None


def _reported_description(tokens):
    """Find the description in an explicit 'said … and if' construction."""
    for end in range(len(tokens)-2, 0, -1):
        if [token['text'] for token in tokens[end:end+2]] != ['and', 'if']:
            continue
        for start in range(end-1, -1, -1):
            if tokens[start]['text'] in {'said', 'described'} and end-start >= 4:
                return tokens[start+1:end]
    return []


def annotate_context(text, clauses, tokens):
    """Collect local mentions and propose links or leave alternatives visible."""
    references, mentions, groups = [], [], {}
    people = {c['speaker'].casefold(): c['speaker'] for c in clauses if c['speaker']}
    previous_proposition = None
    previous_statement = None
    index = 0
    for clause in clauses:
        while index < len(tokens) and tokens[index]['char_start'] < clause['char_start']:
            index += 1
        first = index
        while index < len(tokens) and tokens[index]['char_end'] <= clause['char_end']:
            index += 1
        local = tokens[first:index]
        if not local:
            continue
        mentions = [mention for mention in mentions if clause['id'] - mention['clause_id'] <= 6]
        alias_gender = _person_alias(local)
        if alias_gender:
            mention = _evidence(text, clause, local[:1], 'person')
            people.setdefault(local[0]['text'], local[0]['original'])
            mention['members'] = [people[local[0]['text']]]
            mention['identity'] = local[0]['text']
            mentions.append(dict(mention, gender=alias_gender, noun=local[-1]['text'], key=local[0]['text']))
        speaker = clause['speaker']
        if len(local) > 3 and local[1]['text'] == 'and':
            pair = [speaker if t['text'] == 'i' and t['speaker'] == speaker else people.get(t['text'])
                    for t in (local[0], local[2])]
            if all(pair) and pair[0] != pair[1]:
                key = tuple(sorted(pair, key=str.casefold))
                groups[key] = dict(_evidence(text, clause, local[:3], 'group'), members=list(key))
        for offset, token in enumerate(local):
            word = token['text']
            pronoun = PLURAL_CONTRACTIONS.get(word, word)
            following = local[offset+1]['text'] if offset+1 < len(local) else None
            previous = local[offset-1]['text'] if offset else None
            if word in COLLECTIVE_NOUNS and previous in {'these', 'those'}:
                span = _evidence(text, clause, local[offset-1:offset+1], 'group')
                label = span['text']
                key = (f'collective:{span["char_start"]}',)
                groups[key] = dict(span, members=[label], member_ids=list(key), collective=True)
            if (word in COLLECTIVE_NOUNS and word != 'computers' and speaker and token['speaker'] == speaker
                    and offset >= 3 and [t['text'] for t in local[offset-2:offset]] == ['with', 'my']
                    and local[offset-1]['speaker'] == speaker
                    and (any(t['text'] == 'i' and t['speaker'] == speaker for t in local[:offset-2])
                         or (local[0]['text'] == 'i' and local[0]['speaker'] is None
                             and local[1]['speaker'] == speaker))
                    and not any(t['text'] in {'not', "don't", "didn't", '"', '“', '”'} for t in local[:offset])):
                span = _evidence(text, clause, local[offset-1:offset+1], 'group')
                key = (speaker, f'collective:{speaker.casefold()}:{word}')
                groups[key] = dict(span, members=[speaker, span['text']],
                                   member_ids=[speaker.casefold(), key[1]], collective=True)
            has_determiner = previous in DETERMINERS - {'that', 'this'}
            bare_mass_noun = word in {'food', 'water'} and previous not in {'that', 'this'}
            if (word in REFERENT_NOUNS and (has_determiner or bare_mass_noun)
                    and not (alias_gender and offset == len(local)-1)):
                start = offset-1 if has_determiner else offset
                end = offset+1
                if word in PERSON_WORDS and following in {'named', 'called'}:
                    while end+1 < len(local) and end < offset+4 and local[end+1]['original'].istitle():
                        end += 1
                    if end > offset+1:
                        end += 1
                span = _evidence(text, clause, local[start:end], 'person' if word in PERSON_WORDS else 'entity')
                # Indefinite mentions introduce distinct candidates even if the nouns match.
                key = (word, span['char_start'])
                if word in PERSON_WORDS:
                    if end > offset+1:
                        name = ' '.join(t['original'] for t in local[offset+2:end])
                        key = name.casefold()
                        people.setdefault(key, name)
                        span['members'] = [people[key]]
                    else:
                        span['members'] = [span['text']]
                existing = [m for m in mentions if m['noun'] == word]
                if previous == 'the' and len(existing) == 1:
                    key = existing[0]['key']
                if word in PERSON_WORDS:
                    span['identity'] = key if isinstance(key, str) else f'mention:{key[1]}'
                mentions = [m for m in mentions if m['key'] != key]
                mentions.append(dict(span, noun=word, gender=PERSON_WORDS.get(word), key=key))
            candidates = []
            if word in FIRST_PERSON:
                reference = {'mention': _evidence(text, clause, [token], 'speaker'), 'candidates': [],
                             'status': 'supplied_speaker' if token['speaker'] else 'unresolved'}
                if token['speaker']:
                    reference['speaker'] = token['speaker']
                references.append(reference)
                continue
            if word in PERSON_PRONOUNS and not (word == 'her' and following in REFERENT_NOUNS):
                candidates = [m for m in mentions if m['gender'] == PERSON_PRONOUNS[word]
                              and m['char_end'] <= token['char_start'] and token['speaker'] not in m['members']]
                # A reason attached directly to a person mention is stronger
                # evidence than other people listed earlier in the utterance.
                if offset >= 4 and [t['text'] for t in local[offset-3:offset-1]] == ['for', 'how']:
                    attached = [m for m in candidates if m['char_end'] == local[offset-4]['char_end']]
                    if attached:
                        candidates = attached
                kind = 'person'
            elif pronoun in {'we', 'they'}:
                kind = 'group'
                if token['speaker']:
                    candidates = [group for members, group in groups.items()
                                  if clause['id'] - group['clause_id'] <= 6 and group['char_end'] <= token['char_start']
                                  and (token['speaker'] in members) == (pronoun == 'we')]
                    explicit = [group for group in candidates if group['clause_id'] == clause['id']]
                    if explicit:
                        candidates = explicit
                    elif pronoun == 'we' and following in {'can', 'could', 'will', 'should'}:
                        # A new invitation can include the people being addressed.
                        candidates = [group for group in candidates if not group.get('collective')]
            elif word in {'that', 'this'} and following in REFERENT_NOUNS:
                candidates = [m for m in mentions if m['noun'] == following]
                kind = 'entity'
            elif word in {'that', 'this'} and following in DISCOURSE_NOUNS:
                description = _reported_description(local[:offset])
                candidates = ([_evidence(text, clause, description, 'proposition')] if description
                              else [previous_statement] if previous_statement else [])
                kind = 'demonstrative'
            elif (word in {'that', 'this'} and previous in DEMONSTRATIVE_OBJECT_VERBS
                  and following in DEMONSTRATIVE_OBJECT_CONTINUATIONS):
                # These forms can point to a shared joke or quote. Surface the
                # reference without selecting an unrelated preceding turn.
                kind = 'demonstrative'
            elif word == "that's" and (offset == 0 or previous in {'so', 'maybe'}):
                connective = offset-1 if previous == 'so' else offset-2
                if connective >= 4 and local[connective]['text'] == 'so' and local[connective-1]['text'] == ',':
                    candidates = [_evidence(text, clause, local[:connective-1], 'proposition')]
                elif offset == 0 and previous_statement:
                    candidates = [previous_statement]
                kind = 'demonstrative'
            elif word in {'that', 'this'} and (
                (offset == 0 and following in VERBAL_PREDICATES) or (offset > 0 and following is None)
            ):
                # Sentence-initial demonstrative as subject, e.g. “That helped.”
                # Keep the immediately preceding proposition separate from any
                # recent named object that could also satisfy the reference.
                candidates = [previous_proposition] if previous_proposition else []
                if previous not in ACTION_PROVERBS:
                    candidates.extend(m for m in mentions
                                      if m['kind'] == 'entity' and m['clause_id'] == clause['id']-1)
                kind = 'demonstrative'
            else:
                continue
            public_candidates = [{key: value for key, value in entry.items() if key not in {'key','gender','noun'}} for entry in candidates]
            reference = {
                'mention': _evidence(text, clause, [token], kind),
                'status': 'proposed' if len(candidates) == 1 else 'ambiguous' if candidates else 'unresolved',
                'candidates': public_candidates,
            }
            if pronoun in SPATIAL_PRONOUNS and token['speaker']:
                reference['pronoun'] = pronoun
                reference['speaker'] = token['speaker']
            references.append(reference)
        is_proposition = alias_gender or any(unit['role'] == 'predicate' for unit in clause['units'])
        previous_proposition = _evidence(text, clause, local, 'proposition') if is_proposition else None
        previous_statement = (_evidence(text, clause, local, 'proposition')
                              if clause['source_text'].endswith('.') and len(local) >= 4 else None)
    return {'version': 'local-context-v1', 'references': references}
