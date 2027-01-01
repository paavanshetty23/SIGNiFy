"""Auditable, bounded English -> ISL candidate clause planner.

This is a deterministic research profile, not a general translator. Unparsed
input, unrealized grammar and missing motions block sentence rendering. See
docs/ISL_GRAMMAR.md for sources, dialect limits and the supported input grammar.
No speech service, LLM or English parser download is required.
"""
import json
import math
from pathlib import Path
import re
from .reference_catalog import load_catalog
from .discourse_context import annotate_context
from .signing_space import build_signing_space
from .complex_clauses import analyze_complex_clause

VERSION = 'isl-clause-candidate-v2'
SOURCES = [
    {'id': 'isl-icosal08', 'title': 'Semantic Structure of the Indian Sign, embedding and conditional statements',
     'url': 'https://www.cse.iitk.ac.in/users/purushot/slides/isl-icosal08.pdf'},
    {'id': 'plsi-embedded-clauses', 'title': 'Indian Sign Language(s), relative and simultaneous clauses',
     'url': 'https://lms.jamdeaf.org.jm/pluginfile.php/1489/mod_resource/content/1/The_Peoples_Linguistic_Survey_of_India_S.pdf#page=65'},
    {'id': 'aboh-pfau-zeshan-2005', 'title': 'When a Wh-word is not a Wh-word: The Case of Indian Sign Language, sections 3–4',
     'url': 'https://api.pageplace.de/preview/DT0400.9783110186192_A21912582/preview-9783110186192_A21912582.pdf'},
    {'id': 'zeshan-2006', 'title': 'Interrogative and Negative Constructions in Sign Languages; IPSL chapters and Karachi questionnaire pp. 339–344',
     'url': 'https://hmk.am/wp-content/uploads/2022/12/453832.pdf'},
]
WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*|[^\s]", re.UNICODE)
PUNCTUATION = {'.', '!', '?', ',', ';', ':'}
PRONOUNS = {'i', 'you', 'he', 'she', 'we', 'they', 'me', 'him', 'her', 'us', 'them', 'it'}
NOUNS = {'friend', 'home', 'house', 'food', 'water', 'book', 'apple', 'banana', 'school',
         'name', 'teacher', 'child', 'children', 'husband', 'afternoon', 'boy', 'girl',
         'woman', 'man', 'mother', 'father', 'brother', 'sister', 'family', 'doctor', 'hospital', 'delhi'}
ADJECTIVES = {'good', 'bad', 'happy', 'sad', 'fine', 'hungry', 'thirsty', 'small'}
TIMES = {'today', 'tomorrow', 'yesterday', 'now', 'tonight'}
COPULA = {'am', 'is', 'are', 'was', 'were', 'be'}
DO = {'do', 'does', 'did'}
MODALS = {'can', 'could', 'must', 'should', 'would', 'will', 'may', 'might', 'shall'}
VERBS = {}
for lemma, third, progressive, past, transitive in [
    ('go', 'goes', 'going', 'went', False), ('come', 'comes', 'coming', 'came', False),
    ('eat', 'eats', 'eating', 'ate', True), ('drink', 'drinks', 'drinking', 'drank', True),
    ('sleep', 'sleeps', 'sleeping', 'slept', False),
    ('want', 'wants', 'wanting', 'wanted', True), ('need', 'needs', 'needing', 'needed', True),
    ('like', 'likes', 'liking', 'liked', True), ('see', 'sees', 'seeing', 'saw', True),
    ('help', 'helps', 'helping', 'helped', True), ('give', 'gives', 'giving', 'gave', True),
    ('read', 'reads', 'reading', 'read', True), ('tell', 'tells', 'telling', 'told', True),
    ('love', 'loves', 'loving', 'loved', True),
    ('bring', 'brings', 'bringing', 'brought', True),
    ('leave', 'leaves', 'leaving', 'left', False),
    ('meet', 'meets', 'meeting', 'met', True),
    ('live', 'lives', 'living', 'lived', False),
    ('study', 'studies', 'studying', 'studied', False),
    ('create', 'creates', 'creating', 'created', True),
    ('understand', 'understands', 'understanding', 'understood', True),
    ('know', 'knows', 'knowing', 'known', True),
    ('stop', 'stops', 'stopping', 'stopped', False),
    ('stand', 'stands', 'standing', 'stood', False),
    ('wait', 'waits', 'waiting', 'waited', False),
]:
    for form, tense, aspect in [(lemma, 'present', 'unmarked'), (third, 'present', 'unmarked'),
                                (progressive, 'unspecified', 'progressive'), (past, 'past', 'unmarked')]:
        VERBS.setdefault(form, (lemma, tense, aspect, transitive))
LEGACY_VERBS = {lemma for lemma, *_ in VERBS.values()}
DESTINATIONS = {'home', 'house', 'school', 'delhi'}
OPTIONAL_OBJECT = set()


def _load_lexicon():
    """Add roles for converted signs. A word still needs a usable motion to be animated."""
    path = Path(__file__).resolve().parents[1] / 'signs/grammar_lexicon.json'
    for word, entry in json.loads(path.read_text(encoding='utf-8'))['words'].items():
        if entry['pos'] == 'noun':
            NOUNS.add(word)
            if entry.get('place'):
                DESTINATIONS.add(word)
        elif entry['pos'] == 'adjective':
            ADJECTIVES.add(word)
        elif entry['pos'] == 'verb':
            if entry['object'] == 'optional':
                OPTIONAL_OBJECT.add(word)
            for form, tense, aspect in [(word, 'present', 'unmarked'), (entry['third'], 'present', 'unmarked'),
                                        (entry['progressive'], 'unspecified', 'progressive'), (entry['past'], 'past', 'unmarked')]:
                VERBS.setdefault(form, (word, tense, aspect, entry['object'] == 'yes'))


def _motion_words():
    """Signs available from motion files, only when SIGNIFY_MOTION_SOURCE is set."""
    from signs.motion_files import available_words, requested_source
    source = requested_source()
    return available_words(source) if source else set()


_load_lexicon()
CONTRACTIONS = {"don't": ['do', 'not'], "doesn't": ['does', 'not'], "didn't": ['did', 'not'],
                "isn't": ['is', 'not'], "aren't": ['are', 'not'], "wasn't": ['was', 'not'],
                "weren't": ['were', 'not'], "can't": ['can', 'not'], "won't": ['will', 'not'],
                "i'm": ['i', 'am'], "you're": ['you', 'are'], "we're": ['we', 'are'],
                "they're": ['they', 'are']}


def _aligned_tokens(text, segments):
    matches = list(WORD.finditer(text))
    if not matches:
        raise ValueError('Enter a sentence or an isolated sign.')
    if segments is None:
        segments = [{'start': 0, 'end': max(1, len(matches)*3), 'text': text}]
    if not segments:
        raise ValueError('Timestamped transcription segments are required.')
    records, previous_end = [], 0
    for segment_index, segment in enumerate(segments):
        start, end = float(segment['start']), float(segment['end'])
        if not math.isfinite(start) or not math.isfinite(end) or start < previous_end or end <= start:
            raise ValueError('Transcription segments must have ordered, finite, positive time ranges.')
        previous_end = end
        tokens = list(WORD.finditer(segment.get('text', '')))
        count = sum(m.group() not in PUNCTUATION for m in tokens)
        word_times = segment.get('word_times', [])
        if len(word_times) != count:
            word_times = []
        offset = 0
        for match in tokens:
            value = match.group().casefold().replace('’', "'")
            punctuation = value in PUNCTUATION
            token_start = start+(end-start)*offset/max(count, 1)
            token_end = start+(end-start)*(offset+(not punctuation))/max(count, 1)
            if word_times and not punctuation:
                token_start, token_end = word_times[offset]
            records.append({'text': value, 'source_start': token_start, 'source_end': token_end,
                            'segment_index': segment_index, 'speaker': segment.get('speaker')})
            offset += not punctuation
    values = [m.group().casefold().replace('’', "'") for m in matches]
    if values != [r['text'] for r in records]:
        raise ValueError('Segment text does not match the transcript; sentence planning was skipped.')
    for index, (record, match) in enumerate(zip(records, matches)):
        record.update(id=index, char_start=match.start(), char_end=match.end(), original=match.group())
    return records


def _np(tokens):
    """Small explicit NP grammar: pronoun, or [article|my] [adjective] noun."""
    if len(tokens) == 1 and tokens[0]['text'] in PRONOUNS:
        return {'tokens': tokens, 'head': tokens[0], 'modifiers': [], 'articles': [], 'possessor': None, 'pronoun': True}
    rest, articles, possessor = list(tokens), [], None
    if rest and rest[0]['text'] in {'a', 'an', 'the'}:
        articles.append(rest.pop(0))
    elif rest and rest[0]['text'] == 'my':
        possessor = rest.pop(0)
    modifiers = []
    if len(rest) == 2 and rest[0]['text'] in ADJECTIVES:
        modifiers.append(rest.pop(0))
    if len(rest) == 1 and rest[0]['text'] in NOUNS:
        return {'tokens': tokens, 'head': rest[0], 'modifiers': modifiers, 'articles': articles, 'possessor': possessor, 'pronoun': False}
    return None


def _parse_clause(tokens, punctuation, clause_id, vocabulary):
    original = list(tokens)
    complex_clause = analyze_complex_clause(original) if punctuation in {'', '.'} else None
    if complex_clause:
        construction = complex_clause['construction']
        units = complex_clause['units']
        issues = [{'code': 'embedded_clause_realization',
                   'message': 'The face and head cues are candidates. The embedded signing, timing and cues still need fluent ISL review.'}]
        if complex_clause['unresolved_input']:
            issues.append({'code': 'unresolved_input', 'message': 'Unmapped material remains visible inside the utterance.'})
        for unit in units:
            if unit['word'] in {'it', 'we', 'they'}:
                issues.append({'code': 'spatial_reference', 'source_token_id': unit['source_token_ids'][0],
                               'message': 'Third-person/plural reference needs an established signing-space location.'})
        return {'id': clause_id, 'input': ' '.join(t['original'] for t in original),
                'features': {'clause_type': construction, 'tense': 'present', 'aspect': 'mixed', 'polarity': 'positive'},
                'units': units, 'nonmanuals': complex_clause['nonmanuals'], 'rules': [construction], 'omissions': [], 'issues': issues,
                'structure': complex_clause['structures'], 'unresolved_input': complex_clause['unresolved_input'],
                'source_start': min(t['source_start'] for t in original), 'source_end': max(t['source_end'] for t in original)}
    expanded = []
    for token in tokens:
        for part in CONTRACTIONS.get(token['text'], [token['text']]):
            expanded.append(dict(token, text=part))
    tokens = expanded
    features = {'tense': 'present', 'aspect': 'unmarked', 'polarity': 'positive', 'clause_type': 'declarative'}
    omissions, issues, rules, output = [], [], [], []

    def issue(code, message):
        issues.append({'code': code, 'message': message})

    def emit(gloss, role, source, motion=None):
        output.append({'gloss': gloss, 'role': role, 'source_token_ids': sorted({s['id'] for s in source}),
                       'word': motion if motion is not None else gloss.casefold()})

    def omit(token, reason):
        omissions.append({'source_token_id': token['id'], 'form': token['text'], 'reason': reason})

    def noun_phrase(np, role):
        if np.get('possessor'):
            emit('MY', 'possessor', [np['possessor']])
        emit(np['head']['text'].upper(), role, [np['head']])
        for modifier in np['modifiers']:
            emit(modifier['text'].upper(), role+'_modifier', [modifier])
            issue('noun_modifier_realization', 'Noun modifier order and scope need a sentence-specific signer review.')
        for article in np['articles']:
            omit(article, 'English article represented in noun-phrase features, not a separate sign in this profile')
            issue('reference_context', 'Article/reference meaning requires discourse context; it cannot be certified by deletion.')
        if np['head']['text'] in (PRONOUNS - {'i', 'you', 'me'}):
            issues.append({'code': 'spatial_reference', 'source_token_id': np['head']['id'],
                           'message': 'Third-person/plural reference needs an established signing-space location.'})

    # Direct lexical lookup is deliberately distinct from sentence translation.
    phrase = ' '.join(t['text'] for t in original)
    if phrase in vocabulary and punctuation != '?':
        emit(phrase.upper(), 'isolated', original, phrase)
        features['clause_type'] = 'isolated'
        rules.append('isolated_lexical_entry')
    elif len(tokens) == 2 and tokens[0]['text'] == 'name' and tokens[1]['original'].istitle() and punctuation != '?':
        emit('NAME', 'subject', [tokens[0]])
        emit(tokens[1]['text'].upper(), 'predicate', [tokens[1]])
        rules.append('islrtc_short_name')
    elif len(tokens) == 2 and tokens[0]['text'] == 'from' and tokens[1]['original'].istitle() and punctuation != '?':
        emit(tokens[1]['text'].upper(), 'origin', [tokens[1]])
        emit('FROM', 'predicate', [tokens[0]])
        rules.append('islrtc_short_hometown')
    else:
        discourse = []
        if tokens and tokens[0]['text'] == 'please':
            discourse.append(tokens.pop(0))
            rules.append('politeness_outside_proposition')
        if tokens and tokens[-1]['text'] == 'please':
            discourse.append(tokens.pop())
            rules.append('politeness_outside_proposition')
        # Punctuation is not a substitute for analyzing inversion/wh-role.
        if len(tokens) > 1 and tokens[0]['text'] in TIMES and tokens[1]['text'] == ',':
            omit(tokens.pop(1), 'Temporal frame boundary')
        temporal = [t for t in tokens if t['text'] in TIMES]
        if len(temporal) > 1:
            issue('temporal_scope', 'Multiple temporal expressions are outside this profile.')
        for token in temporal:
            if token != tokens[0] and token != tokens[-1]:
                issue('temporal_scope', 'Only clause-initial or clause-final temporal adjuncts are supported.')
        tokens = [t for t in tokens if t not in temporal]
        for token in discourse:
            emit('PLEASE', 'discourse', [token])
        if discourse:
            issue('politeness_construction', 'Polite request force needs a reviewed construction, beyond inserting PLEASE.')
        # "You go home!" may be an order. "I am happy!" can only be a statement.
        if punctuation == '!' and any(t['text'] == 'you' for t in tokens):
            issue('utterance_force', 'An emphatic declaration and an explicit-subject command cannot be disambiguated from punctuation alone.')
        for token in temporal:
            emit(token['text'].upper(), 'time', [token])
            rules.append('temporal_frame_first')
        wh = None
        if tokens and tokens[0]['text'] in {'what', 'who', 'where', 'when', 'why', 'how'}:
            wh = tokens.pop(0)
            features.update(clause_type='content_question', interrogative=wh['text'])
        inverted = bool(tokens and tokens[0]['text'] in COPULA | DO)
        if inverted:
            auxiliary = tokens.pop(0)
            # The bounded grammar allows a single-token subject in inversion.
            if not tokens or tokens[0]['text'] not in PRONOUNS | NOUNS:
                issue('parse', 'The inverted subject cannot be resolved by the supported grammar.')
            elif auxiliary['text'] in COPULA:
                tokens.insert(1, auxiliary)
            else:
                omit(auxiliary, 'English do-support; question/tense retained in clause features')
                if auxiliary['text'] == 'did':
                    features['tense'] = 'past'
        if not wh and (inverted or punctuation == '?'):
            features['clause_type'] = 'polar_question'
        negatives = [t for t in tokens if t['text'] == 'not']
        if len(negatives) > 1:
            issue('negation_scope', 'Multiple negatives require semantic scope analysis.')
        if negatives:
            features['polarity'] = 'negative'
        tokens = [t for t in tokens if t['text'] != 'not']
        # Declarative do-support is licensed only with negation; emphatic DO
        # must not be silently removed. Semantic modals are never stopwords.
        for token in list(tokens):
            if token['text'] in DO and negatives:
                tokens.remove(token)
                omit(token, 'English negative do-support; polarity/tense retained')
                if token['text'] == 'did':
                    features['tense'] = 'past'
        if any(t['text'] in MODALS for t in tokens):
            issue('modality', 'Ability, obligation, possibility and prospective/modal meaning need reviewed realization.')

        predicate_indices = [i for i, t in enumerate(tokens) if t['text'] in COPULA or t['text'] in VERBS]
        parsed = False
        if predicate_indices:
            pivot = predicate_indices[0]
            subject_tokens, tail = tokens[:pivot], tokens[pivot:]
            subject = _np(subject_tokens)
            subject_wh = wh is not None and wh['text'] == 'who' and not subject_tokens
            imperative = pivot == 0 and not subject_wh and not inverted and not wh
            if subject or subject_wh or imperative:
                predicate = tail.pop(0)
                if predicate['text'] in COPULA and tail and tail[0]['text'] in VERBS:
                    # Retain aspect; the current motion library cannot realize it.
                    omit(predicate, 'English auxiliary; aspect/tense retained in clause features')
                    if predicate['text'] in {'was', 'were'}:
                        features['tense'] = 'past'
                    predicate = tail.pop(0)
                    if VERBS[predicate['text']][2] != 'progressive':
                        issue('parse', 'Unsupported auxiliary/verb construction (including passive voice).')
                if predicate['text'] in COPULA:
                    if subject and len(tail) == 1 and tail[0]['text'] in ADJECTIVES:
                        noun_phrase(subject, 'subject')
                        emit(tail[0]['text'].upper(), 'predicate', tail)
                        omit(predicate, 'Zero copula in the selected simple predicative profile')
                        rules.append('zero_copula_predicate_final')
                        if predicate['text'] in {'was', 'were'}:
                            features['tense'] = 'past'
                        parsed = True
                    elif (subject and subject['head']['text'] == 'name' and len(tail) == 1
                          and tail[0]['original'].istitle()):
                        noun_phrase(subject, 'subject')
                        emit(tail[0]['text'].upper(), 'predicate', tail)
                        omit(predicate, 'Zero copula in introductory name construction')
                        rules.append('islrtc_introduction_name')
                        parsed = True
                    elif (subject and len(tail) == 2 and tail[0]['text'] == 'from'
                          and tail[1]['original'].istitle()):
                        noun_phrase(subject, 'subject')
                        emit(tail[1]['text'].upper(), 'origin', [tail[1]])
                        emit('FROM', 'predicate', [tail[0]])
                        omit(predicate, 'Zero copula in introductory hometown construction')
                        rules.append('islrtc_introduction_from')
                        parsed = True
                elif predicate['text'] in VERBS:
                    lemma, tense, aspect, transitive = VERBS[predicate['text']]
                    if features['tense'] != 'past':
                        features['tense'] = tense
                    features['aspect'] = aspect
                    if lemma == 'live' and len(tail) == 2 and tail[0]['text'] == 'in' and tail[1]['original'].istitle():
                        omit(tail[0], 'Locative preposition retained in predicate-final LIVE construction')
                        tail = [tail[1]]
                    if lemma in {'go', 'come'} and len(tail) > 1 and tail[0]['text'] == 'to':
                        omit(tail[0], 'Destination role retained in the predicate-final GO/COME construction')
                        tail = tail[1:]
                    obj = _np(tail)
                    optional = lemma in OPTIONAL_OBJECT
                    motion_verb = lemma in {'go', 'come', 'leave', 'live'}
                    object_wh = wh is not None and wh['text'] in {'what', 'who'} and not tail and not subject_wh
                    if (transitive and (obj or object_wh)) or (not transitive and (not tail or (obj and (optional or motion_verb or lemma in LEGACY_VERBS)))):
                        if subject:
                            noun_phrase(subject, 'subject')
                        if obj:
                            noun_phrase(obj, 'object' if transitive or optional else 'destination')
                            if motion_verb and obj['head']['text'] not in DESTINATIONS:
                                issue('argument_type', 'GO/COME destination must be an explicitly supported place; relation meaning cannot be inferred.')
                        emit(lemma.upper(), 'predicate', [predicate])
                        rules.append('predicate_final_roles_preserved')
                        parsed = True
                        if predicate['text'] == 'read' and not temporal:
                            issue('ambiguous_tense', 'Written read is ambiguous between present and past without context.')
                        if imperative:
                            features['clause_type'] = 'imperative'
                            emit('IMP', 'clause_marker', [])
                            issue('imperative_realization', 'Imperative force needs a reviewed ISL construction; English commands are not declarations.')
                        if lemma in {'give', 'tell', 'help'}:
                            issue('verb_agreement', 'This interaction needs reviewed participant/direction mapping; a fixed dictionary clip is insufficient.')
        if not parsed:
            issue('parse', 'Outside the supported simple-clause grammar. Input has not been reduced to guessed signs.')
        if features['tense'] == 'past' and not any(t['text'] == 'yesterday' for t in temporal):
            issue('tense_context', 'Past meaning has been retained but needs an explicit temporal context or reviewed realization.')
        if features['aspect'] != 'unmarked':
            issue('aspect_realization', 'Progressive/aspect meaning is retained; animation modulation is not yet authored.')
        if negatives:
            emit('NEG', 'clause_marker', negatives)
            issue('negator_asset', 'A reviewed grammatical NEG motion is required; the isolated NO response is not substituted.')
            rules.append('clause_final_negation')
        if wh:
            if negatives:
                issue('dialect_construction', 'Negative content questions differ across published profiles; this requires a reviewed construction.')
            associates = {'who': 'FACE', 'where': 'PLACE', 'when': 'TIME'}
            if wh['text'] in associates:
                emit(associates[wh['text']], 'wh_associate', [wh])
            if wh['text'] in {'why', 'how'}:
                issue('question_interpretation', 'Reason/manner questions need reviewed context; a generic interrogative cannot preserve this meaning alone.')
            emit('G-WH', 'clause_marker', [wh])
            issue('interrogative_asset', 'A reviewed general interrogative construction is required; dictionary WHAT is not assumed equivalent.')
            rules.append('clause_final_general_interrogative')

    cues = []
    if features['clause_type'] == 'polar_question':
        cues.append({'kind': 'polar_question', 'scope': 'clause', 'head': 'forward', 'eyes': 'wide',
                     'eyebrows': 'not_prescribed', 'source': 'zeshan-2006'})
        rules.append('polar_question_nonmanual_scope')
    if features['clause_type'] == 'content_question':
        cues.append({'kind': 'content_question', 'scope': 'clause', 'head': 'backward', 'eyebrows': 'raised',
                     'source': 'aboh-pfau-zeshan-2005'})
    if features['polarity'] == 'negative':
        cues.append({'kind': 'negation', 'scope': 'clause', 'head': 'shake', 'source': 'zeshan-2006'})
    accounted = {i for unit in output for i in unit['source_token_ids']} | {o['source_token_id'] for o in omissions}
    unaccounted = [t for t in original if t['id'] not in accounted and t['text'] != ',']
    if unaccounted:
        issue('unresolved_input', 'Some input has no semantic mapping; inspect unresolved_input.')
    # Commas only accepted as part of the explicit temporal-prefix template.
    if any(t['text'] in {',', ';', ':'} for t in tokens):
        issue('discourse_structure', 'Unanalyzed coordination, topic boundaries or embedding cannot be flattened.')
    return {'id': clause_id, 'input': ' '.join(t['original'] for t in original), 'features': features,
            'units': output, 'nonmanuals': cues, 'rules': list(dict.fromkeys(rules)),
            'omissions': omissions, 'issues': issues, 'unresolved_input': [t['original'] for t in unaccounted],
            'source_start': min(t['source_start'] for t in original),
            'source_end': max(t['source_end'] for t in original)}


CONNECTORS = {'because': 'reason', 'so': 'result', 'but': 'contrast', 'then': 'sequence'}


def _discourse_clauses(text, tokens, vocabulary):
    """Preserve explicit relations without guessing role shift or coreference."""
    clauses, relations, current = [], [], []
    incoming = None

    def finish(punctuation=''):
        nonlocal current, incoming
        if not current:
            return
        clause = _parse_clause(current, punctuation, len(clauses), vocabulary)
        first, last = current[0], current[-1]
        known_speakers = {t['speaker'] for t in current if t['speaker'] is not None}
        clause.update(source_text=text[first['char_start']:last['char_end']] + punctuation,
                      char_start=first['char_start'], char_end=last['char_end'],
                      speaker=next(iter(known_speakers)) if len(known_speakers) == 1 else None)
        if incoming:
            kind, marker = incoming
            relations.append({'kind': kind, 'from_clause': clause['id'] - 1, 'to_clause': clause['id'],
                              'marker': marker})
            clause['issues'].append({
                'code': 'speaker_perspective' if kind == 'speaker_change' else 'discourse_realization',
                'message': 'This speaker change needs a reviewed signing perspective.' if kind == 'speaker_change'
                else 'This relationship needs a reviewed ISL construction: ' + kind + '.',
            })
        clauses.append(clause)
        current, incoming = [], None

    last_known_speaker = None
    next_known = [None] * len(tokens)
    upcoming = None
    for index in range(len(tokens)-1, -1, -1):
        next_known[index] = upcoming
        if tokens[index]['speaker'] is not None:
            upcoming = tokens[index]['speaker']
    for index, token in enumerate(tokens):
        value = token['text']
        speaker = token['speaker']
        if value in {'.', '?', '!'}:
            finish(value)
            continue
        if current and any(t['speaker'] is not None for t in current):
            # A brief uncertain word inside a turn doesn't create a new
            # sentence. Keep it unassigned at token level.
            if ((speaker is not None and speaker != last_known_speaker)
                    or (speaker is None and next_known[index] not in {None, last_known_speaker})):
                finish()
        if speaker is not None and last_known_speaker is not None and speaker != last_known_speaker and clauses:
            incoming = ('speaker_change', None)
        if speaker is not None:
            last_known_speaker = speaker
        following = tokens[index + 1:index + 3]
        explicit_clause = (len(following) == 2 and following[0]['text'] in PRONOUNS
                           and following[1]['text'] in (VERBS.keys() | COPULA | DO | MODALS))
        # "So happy" is not a result clause. Require an overt subject and verb.
        opening = [t['text'] for t in current[:2]]
        temporal_frame = opening[:1] == ['when'] or opening == ['but', 'when']
        if value in CONNECTORS and explicit_clause and (current or clauses) and not incoming and not temporal_frame:
            finish()
            incoming = (CONNECTORS[value], token)
            continue
        current.append(token)
    finish()
    return clauses, relations


def build_isl_plan(text, segments=None):
    """Plan whole clauses across STT segment boundaries, retaining source provenance."""
    tokens = _aligned_tokens(text, segments)
    vocabulary = {entry['word'] for entry in load_catalog()['entries']} | _motion_words()
    clauses, relations = _discourse_clauses(text, tokens, vocabulary)
    if not clauses:
        raise ValueError('No words found for sentence planning.')
    context = annotate_context(text, clauses, tokens)
    space = build_signing_space(clauses, context) if segments is not None else None
    targets = {(r['mention']['char_start'], r['pronoun']): r['signing_target']
               for r in context['references'] if 'signing_target' in r}
    units, missing = [], set()
    for clause in clauses:
        bound = set()
        length = len(clause['units'])
        for index, unit in enumerate(clause['units']):
            available = unit['word'] in vocabulary and unit['gloss'] not in {'NEG', 'G-WH', 'IMP'}
            cues = [cue['kind'] for cue in clause['nonmanuals']
                    if 'source_token_ids' not in cue or set(unit['source_token_ids']).intersection(cue['source_token_ids'])]
            unit.update(clause_id=clause['id'], unsupported=not available,
                        grammar=True, nonmanuals=cues,
                        clause_final=index == length-1,
                        source_spans=[tokens[i] for i in unit['source_token_ids']],
                        source_start=clause['source_start']+(clause['source_end']-clause['source_start'])*index/max(length, 1),
                        source_end=clause['source_start']+(clause['source_end']-clause['source_start'])*(index+1)/max(length, 1))
            if available and len(unit['source_spans']) == 1:
                source = unit['source_spans'][0]
                target = targets.get((source['char_start'], unit['word']))
                if target:
                    unit['signing_target'] = target
                    bound.add(source['id'])
            if not available:
                missing.add(unit['gloss'])
            units.append(unit)
        clause['gloss'] = ' '.join(u['gloss'] for u in clause['units'])
        clause['missing_motions'] = sorted({u['gloss'] for u in clause['units'] if u['unsupported']})
        clause['issues'] = [issue for issue in clause['issues']
                            if not (issue['code'] == 'spatial_reference' and issue.get('source_token_id') in bound)]
        if (bound and not any(issue['code'] == 'spatial_reference' for issue in clause['issues'])
                and not any(u['word'] in {'i', 'me', 'you'} for u in clause['units'])):
            # The avatar keeps fixed locations and the timeline identifies the
            # speaker. Other perspective-dependent units still require review.
            clause['issues'] = [issue for issue in clause['issues'] if issue['code'] != 'speaker_perspective']
        clause['review_status'] = 'needs_review' if clause['issues'] or clause['missing_motions'] else 'candidate'
    issues = [dict(issue, clause_id=c['id']) for c in clauses for issue in c['issues']]
    renderable = bool(units) and not issues and not missing
    return {'version': VERSION, 'mode': 'grammar', 'language': 'isl', 'input_text': text,
            'status': 'candidate_ready' if renderable else 'needs_resources_or_review',
            'can_render': renderable, 'signer_review': 'pending', 'clauses': clauses, 'units': units,
            'gloss': ' / '.join(c['gloss'] for c in clauses), 'issues': issues,
            'missing_motions': sorted(missing), 'sources': SOURCES,
            'discourse': {'relations': relations, 'context': context,
                          'signing_space': space,
                          'clock': 'video_estimate' if segments is not None else 'untimed_text'},
            'timing': 'clause_aligned_reordered_estimate',
            'warnings': ['Bounded research profile; a gloss is not a complete ISL translation.',
                         'Regional grammar, gaze, nonmanuals and sentence motions require fluent ISL review.',
                         'Polar nonmanuals are an experimental IPSL-source profile, not a universal regional ISL rule.']}
