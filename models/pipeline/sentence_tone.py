"""Find the mood of a whole sentence from its words and how it is written.

The mood decides the face for every sign in the sentence, so "sorry haha" is playful
although the dictionary clip of SORRY looks upset. This is a small word list with
negation, not an emotion model; the person can always choose the tone instead.
"""
import re

TONES = ('happy', 'playful', 'sad', 'angry', 'worried', 'surprised')
LAUGHTER = r"\b(?:(?:ha){2,}h?|(?:he){2,}h?|lo+l+|lmao|rofl|hihi)\b"
JOKING = r"\b(?:just|only) (?:kidding|joking)\b|\bjk\b"
EMOJI = {
    'playful': '😂🤣😜😝😛😆😹😏🙃😅', 'happy': '😀😃😄😁😊🙂😍🥰❤🎉👍😇🥳', 'sad': '😢😭😞😔☹🙁💔😿🥺',
    'angry': '😠😡🤬💢', 'worried': '😟😰😨😧😥😓', 'surprised': '😮😲😱🤯😯',
}
FACES = ((r"(?<!\w)[:;]-?[Pp](?!\w)|;-?\)", 'playful'), (r":-?[)D](?!\w)", 'happy'), (r":'?-?\((?!\w)", 'sad'))
WORDS = {
    'happy': 'happy glad great love wonderful beautiful enjoy excited congratulations proud thank thanks awesome celebrate win won delicious best lucky laugh smile fun'.split(),
    'sad': 'sad cry crying died dead die miss lonely lost lose hurt pain sorry unfortunately alone sick tired heartbroken fail failed'.split(),
    'angry': 'angry hate stupid furious annoyed shout unfair cheat liar'.split(),
    'worried': 'worried afraid scared nervous fear danger dangerous accident careful emergency'.split(),
    'surprised': 'surprised shocked wow unbelievable suddenly omg'.split(),
}
# These carry a mood only weakly. SORRY is often plain politeness, for example.
WEAK = {'thank', 'thanks', 'sorry', 'sick', 'tired', 'pain', 'hurt', 'love', 'win', 'careful', 'laugh', 'smile', 'best', 'beautiful', 'lose', 'lost', 'miss', 'alone'}
NEGATION = {'not', 'no', 'never', 'without', "don't", "isn't", "wasn't", "aren't", "didn't", "can't", "won't", "doesn't", 'dont', 'isnt'}
OPPOSITE = {'happy': 'sad', 'sad': None, 'angry': None, 'worried': None, 'surprised': None}
_EMOJI_ALL = ''.join(EMOJI.values())


def strip_cues(text):
    """Remove laughter, joke markers and emoji, which set the tone but are not signed."""
    text = re.sub(f'{LAUGHTER}|{JOKING}', ' ', text, flags=re.I)
    for pattern, _ in FACES:
        text = re.sub(pattern, ' ', text)
    text = re.sub(f'[{_EMOJI_ALL}\ufe0f\U0001F3FB-\U0001F3FF]', ' ', text)
    text = re.sub(r'\s+([.?!,])', r'\1', re.sub(r'\s+', ' ', text)).strip()
    # "Sorry, haha." must not leave a dangling comma.
    return re.sub(r',\s*([.?!]|$)', r'\1', text)


def detect_tone(text):
    """Return {'name', 'strength', 'reason'}, or None when the sentence sounds neutral."""
    explicit = re.search(f'{LAUGHTER}|{JOKING}', text, flags=re.I)
    if explicit:
        return {'name': 'playful', 'strength': 1.0, 'reason': explicit.group(0)}
    for name, symbols in EMOJI.items():
        found = next((c for c in text if c in symbols), None)
        if found:
            return {'name': name, 'strength': 1.0, 'reason': found}
    for pattern, name in FACES:
        found = re.search(pattern, text)
        if found:
            return {'name': name, 'strength': 1.0, 'reason': found.group(0)}
    words = re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower().replace('’', "'"))
    scores, reasons = {}, {}
    for i, word in enumerate(words):
        for name, listed in WORDS.items():
            if word not in listed:
                continue
            mood = name
            if NEGATION & set(words[max(0, i - 3):i]):
                mood = OPPOSITE[name]
                if mood is None:
                    continue
            scores[mood] = scores.get(mood, 0) + (.45 if word in WEAK else 1)
            reasons.setdefault(mood, word)
    if not scores:
        return None
    ranked = sorted(scores, key=scores.get, reverse=True)
    name = ranked[0]
    # Mixed feelings: no single tone is safe, so the signs keep their own faces.
    if len(ranked) > 1 and scores[name] - scores[ranked[1]] < .6:
        return None
    strength = min(1, scores[name] * (1.25 if '!' in text else 1))
    return {'name': name, 'strength': round(strength, 2), 'reason': reasons[name]} if strength >= .6 else None


def sentence_tones(text, choice=None):
    """One tone per sentence of the text, or the chosen one everywhere."""
    sentences = [s for s in re.findall(r'[^.?!]+[.?!]*', text) if s.strip()] or [text]
    if choice == 'neutral':
        return [(s, None) for s in sentences]
    if choice in TONES:
        return [(s, {'name': choice, 'strength': 1.0, 'reason': 'chosen'}) for s in sentences]
    found = [(s, detect_tone(s)) for s in sentences]
    # Laughter or an emoji after the full stop belongs to the sentence before it.
    for i in range(1, len(found)):
        if found[i][1] and not strip_cues(found[i][0]).strip(' .?!,') and not (found[i - 1][1] and found[i - 1][1]['strength'] == 1):
            found[i - 1] = (found[i - 1][0], found[i][1])
    return found


def add_tones(plan, text, choice=None):
    """Attach the sentence's tone to every unit of a plan, in place."""
    spoken = [(strip_cues(s).strip(' .?!,').lower(), tone) for s, tone in sentence_tones(text, choice)]
    spoken = [(s, tone) for s, tone in spoken if s]
    clauses = {c['id']: c.get('source_text', '').strip(' .?!,').lower() for c in plan.get('clauses', [])}
    position = 0
    for unit in plan['units']:
        if unit.get('clause_id') in clauses:
            clause = clauses[unit['clause_id']]
            tone = next((t for s, t in spoken if clause and clause in s), spoken[0][1] if len(spoken) == 1 else None)
        else:
            # Word-by-word units follow the text in order.
            while position < len(spoken) - 1 and unit['word'] not in spoken[position][0]:
                position += 1
            tone = spoken[position][1] if spoken else None
        if tone:
            unit['tone'] = tone
    plan['tone'] = next((t for _, t in spoken if t), None)
    return plan
