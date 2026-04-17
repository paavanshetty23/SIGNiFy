"""
Sentiment Lexicon — curated word-level sentiment data for SIGNiFy.

This module provides the core lexicon used by the LexiconSentimentAnalyzer.
Each entry maps a word (or multiword phrase) to a frozen LexiconEntry
containing score, label, confidence, emphasis, and an optional POS hint.

Design contracts:
  - Entries are frozen dataclasses (immutable after creation).
  - Multiword phrases use space-separated lowercase keys.
  - Labels MUST be from VALID_LABELS (validated at import in debug mode).
  - Scores are in [-1.0, 1.0]; confidence and emphasis in [0.0, 1.0].
  - Adding new words = adding to dicts below — no code changes needed.

Organization:
  - LEXICON: single-word entries  (~400+ words)
  - PHRASES: multi-word entries   (~60+ phrases)
  - INTENSIFIERS: modifier → scale factor (> 1.0 = amplify)
  - DIMINISHERS: modifier → scale factor (< 1.0 = dampen)
  - NEGATION_WORDS: set of words that flip polarity
  - QUESTION_WORDS: set of words that signal interrogative intent
  - CONTRACTIONS: contraction → expansion mapping
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, Set, Tuple

# ──────────────────────────────────────────────────────────────
# Valid label set — single source of truth
# ──────────────────────────────────────────────────────────────

VALID_LABELS: FrozenSet[str] = frozenset({
    "very_positive", "positive", "neutral", "negative", "very_negative",
    "question", "emphasis", "surprise", "concerned", "anger",
})


# ──────────────────────────────────────────────────────────────
# LexiconEntry schema
# ──────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class LexiconEntry:
    """
    Immutable sentiment data for a single lexicon word.

    Attributes:
        score:      Sentiment polarity in [-1.0, 1.0].
        label:      Categorical label from VALID_LABELS.
        confidence: Analyzer's certainty about this entry, [0.0, 1.0].
        emphasis:   Baseline emphasis this word carries, [0.0, 1.0].
        pos_hint:   Optional part-of-speech hint ("NOUN", "VERB", "ADJ", "ADV", "").
    """
    score: float
    label: str
    confidence: float = 0.7
    emphasis: float = 0.0
    pos_hint: str = ""


# Shorthand factory for conciseness in the tables below
def _e(score: float, label: str, confidence: float = 0.7,
       emphasis: float = 0.0, pos_hint: str = "") -> LexiconEntry:
    return LexiconEntry(score=score, label=label, confidence=confidence,
                        emphasis=emphasis, pos_hint=pos_hint)


# ──────────────────────────────────────────────────────────────
# Single-word lexicon
# ──────────────────────────────────────────────────────────────

LEXICON: Dict[str, LexiconEntry] = {
    # ── Greetings & social ────────────────────────────────────
    "hello":        _e(0.65, "positive",  0.85, 0.3),
    "hi":           _e(0.55, "positive",  0.80, 0.2),
    "hey":          _e(0.50, "positive",  0.75, 0.2),
    "greetings":    _e(0.55, "positive",  0.70, 0.1),
    "howdy":        _e(0.55, "positive",  0.65, 0.2),
    "welcome":      _e(0.70, "positive",  0.85, 0.3),
    "goodbye":      _e(0.10, "neutral",   0.70, 0.1),
    "bye":          _e(0.10, "neutral",   0.70, 0.1),
    "farewell":     _e(0.15, "neutral",   0.65, 0.1),
    "morning":      _e(0.50, "positive",  0.65, 0.1),
    "evening":      _e(0.30, "positive",  0.55, 0.0),
    "night":        _e(0.10, "neutral",   0.50, 0.0),

    # ── Gratitude & politeness ────────────────────────────────
    "thank":        _e(0.75, "positive",  0.85, 0.3),
    "thanks":       _e(0.75, "positive",  0.85, 0.3),
    "thankyou":     _e(0.80, "positive",  0.90, 0.4),
    "please":       _e(0.45, "positive",  0.80, 0.2),
    "appreciate":   _e(0.80, "positive",  0.85, 0.3, "VERB"),
    "grateful":     _e(0.80, "positive",  0.85, 0.3, "ADJ"),
    "thankful":     _e(0.80, "positive",  0.85, 0.3, "ADJ"),
    "kind":         _e(0.65, "positive",  0.75, 0.2, "ADJ"),
    "kindness":     _e(0.70, "positive",  0.75, 0.2, "NOUN"),
    "generous":     _e(0.70, "positive",  0.75, 0.2, "ADJ"),
    "polite":       _e(0.55, "positive",  0.70, 0.1, "ADJ"),
    "courteous":    _e(0.55, "positive",  0.70, 0.1, "ADJ"),
    "respectful":   _e(0.60, "positive",  0.70, 0.2, "ADJ"),
    "respect":      _e(0.60, "positive",  0.75, 0.2),

    # ── Affirmations ──────────────────────────────────────────
    "yes":          _e(0.45, "positive",  0.80, 0.2),
    "yeah":         _e(0.40, "positive",  0.75, 0.1),
    "yep":          _e(0.40, "positive",  0.70, 0.1),
    "sure":         _e(0.40, "positive",  0.70, 0.1),
    "okay":         _e(0.20, "neutral",   0.70, 0.0),
    "ok":           _e(0.20, "neutral",   0.70, 0.0),
    "alright":      _e(0.25, "neutral",   0.65, 0.0),
    "fine":         _e(0.20, "neutral",   0.50, 0.0, "ADJ"),   # ambiguous
    "absolutely":   _e(0.75, "positive",  0.85, 0.5),
    "definitely":   _e(0.65, "positive",  0.80, 0.4),
    "certainly":    _e(0.60, "positive",  0.80, 0.3),
    "indeed":       _e(0.50, "positive",  0.70, 0.2),
    "correct":      _e(0.45, "positive",  0.75, 0.2, "ADJ"),
    "right":        _e(0.30, "positive",  0.55, 0.1),
    "agree":        _e(0.50, "positive",  0.75, 0.2, "VERB"),
    "true":         _e(0.40, "positive",  0.70, 0.1, "ADJ"),
    "always":       _e(0.30, "positive",  0.60, 0.2, "ADV"),
    "forever":      _e(0.35, "positive",  0.55, 0.2, "ADV"),

    # ── Refusals & negation ───────────────────────────────────
    "no":           _e(-0.30, "negative", 0.80, 0.3),
    "nope":         _e(-0.30, "negative", 0.75, 0.2),
    "never":        _e(-0.45, "negative", 0.80, 0.4),
    "cannot":       _e(-0.30, "negative", 0.75, 0.2, "VERB"),
    "refuse":       _e(-0.50, "negative", 0.75, 0.3, "VERB"),
    "reject":       _e(-0.55, "negative", 0.75, 0.3, "VERB"),
    "deny":         _e(-0.45, "negative", 0.70, 0.2, "VERB"),
    "decline":      _e(-0.40, "negative", 0.70, 0.2, "VERB"),
    "stop":         _e(-0.35, "negative", 0.75, 0.3, "VERB"),
    "quit":         _e(-0.35, "negative", 0.65, 0.2, "VERB"),
    "enough":       _e(-0.20, "negative", 0.55, 0.3),
    "nothing":      _e(-0.25, "negative", 0.65, 0.1),
    "nobody":       _e(-0.25, "negative", 0.60, 0.1),
    "none":         _e(-0.20, "negative", 0.60, 0.1),
    "nowhere":      _e(-0.25, "negative", 0.55, 0.1),

    # ── Core emotions — positive ──────────────────────────────
    "happy":        _e(0.85, "very_positive",  0.90, 0.3, "ADJ"),
    "joy":          _e(0.90, "very_positive",  0.90, 0.4, "NOUN"),
    "joyful":       _e(0.85, "very_positive",  0.85, 0.3, "ADJ"),
    "love":         _e(0.90, "very_positive",  0.90, 0.5, "VERB"),
    "loved":        _e(0.85, "very_positive",  0.85, 0.4, "ADJ"),
    "lovely":       _e(0.75, "positive",  0.80, 0.3, "ADJ"),
    "like":         _e(0.40, "positive",  0.60, 0.1, "VERB"),
    "enjoy":        _e(0.65, "positive",  0.80, 0.2, "VERB"),
    "wonderful":    _e(0.90, "very_positive",  0.90, 0.4, "ADJ"),
    "amazing":      _e(0.90, "very_positive",  0.90, 0.5, "ADJ"),
    "awesome":      _e(0.85, "very_positive",  0.85, 0.4, "ADJ"),
    "fantastic":    _e(0.90, "very_positive",  0.90, 0.5, "ADJ"),
    "excellent":    _e(0.90, "very_positive",  0.90, 0.4, "ADJ"),
    "great":        _e(0.80, "very_positive",  0.85, 0.3, "ADJ"),
    "good":         _e(0.60, "positive",  0.80, 0.1, "ADJ"),
    "nice":         _e(0.55, "positive",  0.70, 0.1, "ADJ"),
    "beautiful":    _e(0.80, "very_positive",  0.85, 0.3, "ADJ"),
    "gorgeous":     _e(0.80, "very_positive",  0.80, 0.3, "ADJ"),
    "pretty":       _e(0.55, "positive",  0.60, 0.1, "ADJ"),
    "pleasant":     _e(0.55, "positive",  0.70, 0.1, "ADJ"),
    "delightful":   _e(0.80, "very_positive",  0.80, 0.3, "ADJ"),
    "cheerful":     _e(0.75, "positive",  0.80, 0.3, "ADJ"),
    "glad":         _e(0.65, "positive",  0.80, 0.2, "ADJ"),
    "excited":      _e(0.80, "very_positive",  0.85, 0.5, "ADJ"),
    "thrilled":     _e(0.85, "very_positive",  0.85, 0.5, "ADJ"),
    "proud":        _e(0.70, "positive",  0.80, 0.3, "ADJ"),
    "satisfied":    _e(0.55, "positive",  0.70, 0.1, "ADJ"),
    "content":      _e(0.50, "positive",  0.65, 0.0, "ADJ"),
    "comfortable":  _e(0.50, "positive",  0.65, 0.0, "ADJ"),
    "peaceful":     _e(0.60, "positive",  0.70, 0.1, "ADJ"),
    "calm":         _e(0.45, "positive",  0.70, 0.0, "ADJ"),
    "relaxed":      _e(0.50, "positive",  0.65, 0.0, "ADJ"),
    "hopeful":      _e(0.65, "positive",  0.75, 0.2, "ADJ"),
    "hope":         _e(0.60, "positive",  0.75, 0.2),
    "confident":    _e(0.60, "positive",  0.75, 0.2, "ADJ"),
    "brave":        _e(0.60, "positive",  0.75, 0.3, "ADJ"),
    "strong":       _e(0.55, "positive",  0.70, 0.3, "ADJ"),
    "success":      _e(0.75, "positive",  0.80, 0.3, "NOUN"),
    "successful":   _e(0.75, "positive",  0.80, 0.3, "ADJ"),
    "win":          _e(0.70, "positive",  0.75, 0.3, "VERB"),
    "perfect":      _e(0.85, "very_positive",  0.85, 0.4, "ADJ"),
    "best":         _e(0.80, "very_positive",  0.85, 0.3, "ADJ"),
    "better":       _e(0.50, "positive",  0.70, 0.1, "ADJ"),
    "improve":      _e(0.50, "positive",  0.70, 0.1, "VERB"),
    "celebrate":    _e(0.80, "very_positive",  0.85, 0.5, "VERB"),
    "smile":        _e(0.70, "positive",  0.80, 0.3, "VERB"),
    "laugh":        _e(0.75, "positive",  0.80, 0.4, "VERB"),
    "fun":          _e(0.70, "positive",  0.80, 0.3, "NOUN"),
    "funny":        _e(0.60, "positive",  0.70, 0.2, "ADJ"),
    "humor":        _e(0.55, "positive",  0.65, 0.2, "NOUN"),
    "humorous":     _e(0.55, "positive",  0.65, 0.2, "ADJ"),
    "delight":      _e(0.80, "very_positive",  0.80, 0.3, "NOUN"),
    "blessing":     _e(0.70, "positive",  0.75, 0.2, "NOUN"),
    "miracle":      _e(0.80, "very_positive",  0.80, 0.4, "NOUN"),
    "trust":        _e(0.55, "positive",  0.70, 0.2),
    "loyal":        _e(0.60, "positive",  0.70, 0.2, "ADJ"),
    "care":         _e(0.55, "positive",  0.70, 0.2, "VERB"),
    "caring":       _e(0.65, "positive",  0.75, 0.2, "ADJ"),
    "hug":          _e(0.70, "positive",  0.80, 0.3, "VERB"),
    "warm":         _e(0.50, "positive",  0.65, 0.1, "ADJ"),
    "gentle":       _e(0.50, "positive",  0.65, 0.1, "ADJ"),
    "sweet":        _e(0.60, "positive",  0.70, 0.2, "ADJ"),
    "precious":     _e(0.65, "positive",  0.70, 0.2, "ADJ"),
    "well":         _e(0.35, "positive",  0.55, 0.0, "ADV"),
    "bright":       _e(0.50, "positive",  0.60, 0.1, "ADJ"),
    "wonderful":    _e(0.90, "very_positive",  0.90, 0.4, "ADJ"),
    "magnificent":  _e(0.90, "very_positive",  0.85, 0.4, "ADJ"),
    "marvelous":    _e(0.85, "very_positive",  0.85, 0.4, "ADJ"),
    "outstanding":  _e(0.85, "very_positive",  0.85, 0.4, "ADJ"),
    "superb":       _e(0.85, "very_positive",  0.85, 0.4, "ADJ"),
    "brilliant":    _e(0.85, "very_positive",  0.85, 0.4, "ADJ"),
    "incredible":   _e(0.85, "very_positive",  0.85, 0.5, "ADJ"),
    "terrific":     _e(0.80, "very_positive",  0.80, 0.4, "ADJ"),
    "remarkable":   _e(0.75, "positive",  0.75, 0.3, "ADJ"),
    "splendid":     _e(0.80, "very_positive",  0.80, 0.3, "ADJ"),
    "glorious":     _e(0.80, "very_positive",  0.80, 0.3, "ADJ"),
    "bliss":        _e(0.90, "very_positive",  0.85, 0.4, "NOUN"),
    "paradise":     _e(0.85, "very_positive",  0.80, 0.3, "NOUN"),
    "treasure":     _e(0.65, "positive",  0.65, 0.2, "NOUN"),
    "gift":         _e(0.60, "positive",  0.65, 0.2, "NOUN"),

    # ── Core emotions — negative ──────────────────────────────
    "sad":          _e(-0.75, "negative", 0.90, 0.3, "ADJ"),
    "sadness":      _e(-0.75, "negative", 0.85, 0.3, "NOUN"),
    "unhappy":      _e(-0.70, "negative", 0.85, 0.2, "ADJ"),
    "miserable":    _e(-0.85, "very_negative", 0.85, 0.4, "ADJ"),
    "depressed":    _e(-0.85, "very_negative", 0.85, 0.3, "ADJ"),
    "angry":        _e(-0.80, "anger",    0.90, 0.5, "ADJ"),
    "anger":        _e(-0.80, "anger",    0.90, 0.5, "NOUN"),
    "furious":      _e(-0.90, "anger",    0.90, 0.6, "ADJ"),
    "rage":         _e(-0.90, "anger",    0.90, 0.7, "NOUN"),
    "mad":          _e(-0.70, "anger",    0.80, 0.4, "ADJ"),
    "annoyed":      _e(-0.50, "negative", 0.75, 0.2, "ADJ"),
    "irritated":    _e(-0.55, "negative", 0.75, 0.2, "ADJ"),
    "frustrated":   _e(-0.60, "negative", 0.80, 0.3, "ADJ"),
    "hate":         _e(-0.90, "very_negative", 0.90, 0.6, "VERB"),
    "hatred":       _e(-0.90, "very_negative", 0.90, 0.5, "NOUN"),
    "despise":      _e(-0.85, "very_negative", 0.85, 0.5, "VERB"),
    "loathe":       _e(-0.85, "very_negative", 0.85, 0.5, "VERB"),
    "dislike":      _e(-0.50, "negative", 0.75, 0.2, "VERB"),
    "afraid":       _e(-0.60, "negative", 0.80, 0.3, "ADJ"),
    "fear":         _e(-0.65, "negative", 0.85, 0.4, "NOUN"),
    "scared":       _e(-0.65, "negative", 0.85, 0.4, "ADJ"),
    "terrified":    _e(-0.85, "very_negative", 0.85, 0.5, "ADJ"),
    "frightened":   _e(-0.70, "negative", 0.80, 0.4, "ADJ"),
    "worried":      _e(-0.45, "concerned", 0.75, 0.2, "ADJ"),
    "worry":        _e(-0.45, "concerned", 0.75, 0.2),
    "anxious":      _e(-0.55, "concerned", 0.80, 0.3, "ADJ"),
    "nervous":      _e(-0.45, "concerned", 0.75, 0.2, "ADJ"),
    "stressed":     _e(-0.55, "negative", 0.75, 0.3, "ADJ"),
    "pain":         _e(-0.70, "negative", 0.85, 0.4, "NOUN"),
    "painful":      _e(-0.70, "negative", 0.85, 0.3, "ADJ"),
    "hurt":         _e(-0.65, "negative", 0.85, 0.3, "VERB"),
    "suffer":       _e(-0.75, "very_negative", 0.85, 0.4, "VERB"),
    "suffering":    _e(-0.75, "very_negative", 0.85, 0.3, "NOUN"),
    "sick":         _e(-0.55, "negative", 0.75, 0.2, "ADJ"),
    "ill":          _e(-0.50, "negative", 0.70, 0.2, "ADJ"),
    "tired":        _e(-0.35, "negative", 0.65, 0.1, "ADJ"),
    "exhausted":    _e(-0.55, "negative", 0.75, 0.2, "ADJ"),
    "bored":        _e(-0.35, "negative", 0.65, 0.1, "ADJ"),
    "lonely":       _e(-0.60, "negative", 0.80, 0.3, "ADJ"),
    "alone":        _e(-0.40, "negative", 0.60, 0.1, "ADJ"),
    "bad":          _e(-0.60, "negative", 0.80, 0.2, "ADJ"),
    "terrible":     _e(-0.85, "very_negative", 0.90, 0.4, "ADJ"),
    "horrible":     _e(-0.85, "very_negative", 0.90, 0.4, "ADJ"),
    "awful":        _e(-0.80, "very_negative", 0.85, 0.4, "ADJ"),
    "dreadful":     _e(-0.80, "very_negative", 0.85, 0.3, "ADJ"),
    "worst":        _e(-0.90, "very_negative", 0.90, 0.5, "ADJ"),
    "worse":        _e(-0.55, "negative", 0.75, 0.2, "ADJ"),
    "ugly":         _e(-0.60, "negative", 0.75, 0.2, "ADJ"),
    "wrong":        _e(-0.55, "negative", 0.75, 0.2, "ADJ"),
    "mistake":      _e(-0.50, "negative", 0.70, 0.2, "NOUN"),
    "failure":      _e(-0.65, "negative", 0.80, 0.3, "NOUN"),
    "fail":         _e(-0.60, "negative", 0.80, 0.3, "VERB"),
    "lose":         _e(-0.55, "negative", 0.75, 0.2, "VERB"),
    "lost":         _e(-0.50, "negative", 0.70, 0.2),
    "poor":         _e(-0.50, "negative", 0.65, 0.1, "ADJ"),
    "weak":         _e(-0.40, "negative", 0.60, 0.1, "ADJ"),
    "stupid":       _e(-0.65, "negative", 0.75, 0.3, "ADJ"),
    "dumb":         _e(-0.55, "negative", 0.70, 0.2, "ADJ"),
    "idiot":        _e(-0.70, "negative", 0.75, 0.3, "NOUN"),
    "fool":         _e(-0.55, "negative", 0.70, 0.2, "NOUN"),
    "foolish":      _e(-0.55, "negative", 0.70, 0.2, "ADJ"),
    "useless":      _e(-0.60, "negative", 0.75, 0.2, "ADJ"),
    "worthless":    _e(-0.70, "negative", 0.80, 0.3, "ADJ"),
    "pathetic":     _e(-0.70, "very_negative", 0.80, 0.3, "ADJ"),
    "disgusting":   _e(-0.80, "very_negative", 0.85, 0.5, "ADJ"),
    "disgust":      _e(-0.80, "very_negative", 0.85, 0.4, "NOUN"),
    "disgusted":    _e(-0.75, "very_negative", 0.85, 0.4, "ADJ"),
    "ashamed":      _e(-0.60, "negative", 0.80, 0.3, "ADJ"),
    "shame":        _e(-0.65, "negative", 0.80, 0.3, "NOUN"),
    "guilty":       _e(-0.55, "negative", 0.75, 0.2, "ADJ"),
    "jealous":      _e(-0.55, "negative", 0.75, 0.3, "ADJ"),
    "envious":      _e(-0.50, "negative", 0.70, 0.2, "ADJ"),
    "cruel":        _e(-0.80, "very_negative", 0.85, 0.4, "ADJ"),
    "evil":         _e(-0.85, "very_negative", 0.85, 0.4, "ADJ"),
    "wicked":       _e(-0.75, "very_negative", 0.80, 0.3, "ADJ"),
    "violent":      _e(-0.80, "very_negative", 0.85, 0.5, "ADJ"),
    "dangerous":    _e(-0.65, "negative", 0.80, 0.4, "ADJ"),
    "danger":       _e(-0.65, "negative", 0.80, 0.4, "NOUN"),
    "risk":         _e(-0.35, "concerned", 0.60, 0.2, "NOUN"),
    "problem":      _e(-0.45, "negative", 0.70, 0.2, "NOUN"),
    "trouble":      _e(-0.50, "negative", 0.70, 0.2, "NOUN"),
    "difficult":    _e(-0.40, "negative", 0.65, 0.1, "ADJ"),
    "hard":         _e(-0.30, "negative", 0.50, 0.1, "ADJ"),   # ambiguous
    "impossible":   _e(-0.60, "negative", 0.75, 0.3, "ADJ"),
    "hopeless":     _e(-0.75, "very_negative", 0.80, 0.3, "ADJ"),
    "helpless":     _e(-0.65, "negative", 0.80, 0.3, "ADJ"),
    "sorry":        _e(-0.40, "negative", 0.75, 0.2),
    "apology":      _e(-0.30, "negative", 0.65, 0.1, "NOUN"),
    "apologize":    _e(-0.35, "negative", 0.70, 0.2, "VERB"),
    "regret":       _e(-0.55, "negative", 0.75, 0.2, "VERB"),
    "disappoint":   _e(-0.60, "negative", 0.80, 0.3, "VERB"),
    "disappointed": _e(-0.65, "negative", 0.80, 0.3, "ADJ"),
    "boring":       _e(-0.40, "negative", 0.65, 0.1, "ADJ"),
    "annoying":     _e(-0.50, "negative", 0.70, 0.2, "ADJ"),
    "rude":         _e(-0.60, "negative", 0.75, 0.3, "ADJ"),
    "mean":         _e(-0.55, "negative", 0.65, 0.2, "ADJ"),
    "selfish":      _e(-0.55, "negative", 0.70, 0.2, "ADJ"),
    "lazy":         _e(-0.40, "negative", 0.60, 0.1, "ADJ"),
    "unfair":       _e(-0.55, "negative", 0.75, 0.2, "ADJ"),
    "unjust":       _e(-0.60, "negative", 0.75, 0.2, "ADJ"),
    "broken":       _e(-0.50, "negative", 0.65, 0.2, "ADJ"),
    "damage":       _e(-0.55, "negative", 0.70, 0.2),
    "destroy":      _e(-0.80, "very_negative", 0.80, 0.5, "VERB"),
    "ruin":         _e(-0.70, "very_negative", 0.80, 0.4, "VERB"),
    "disaster":     _e(-0.80, "very_negative", 0.85, 0.5, "NOUN"),
    "catastrophe":  _e(-0.85, "very_negative", 0.85, 0.5, "NOUN"),
    "crisis":       _e(-0.65, "negative", 0.80, 0.4, "NOUN"),
    "chaos":        _e(-0.65, "negative", 0.75, 0.4, "NOUN"),
    "conflict":     _e(-0.50, "negative", 0.70, 0.3, "NOUN"),
    "war":          _e(-0.80, "very_negative", 0.85, 0.5, "NOUN"),
    "death":        _e(-0.85, "very_negative", 0.90, 0.4, "NOUN"),
    "dead":         _e(-0.80, "very_negative", 0.85, 0.3, "ADJ"),
    "die":          _e(-0.80, "very_negative", 0.85, 0.4, "VERB"),
    "kill":         _e(-0.85, "very_negative", 0.85, 0.5, "VERB"),
    "cry":          _e(-0.60, "negative", 0.80, 0.3, "VERB"),
    "tears":        _e(-0.55, "negative", 0.75, 0.3, "NOUN"),
    "scream":       _e(-0.65, "negative", 0.80, 0.5, "VERB"),

    # ── Surprise / exclamation ────────────────────────────────
    "wow":          _e(0.50, "surprise",  0.80, 0.6),
    "whoa":         _e(0.45, "surprise",  0.75, 0.5),
    "oh":           _e(0.10, "surprise",  0.50, 0.3),
    "omg":          _e(0.40, "surprise",  0.75, 0.6),
    "unbelievable": _e(0.30, "surprise",  0.70, 0.5, "ADJ"),
    "incredible":   _e(0.85, "very_positive", 0.85, 0.5, "ADJ"),
    "shocking":     _e(-0.30, "surprise", 0.75, 0.5, "ADJ"),
    "shocked":      _e(-0.20, "surprise", 0.75, 0.4, "ADJ"),
    "astonishing":  _e(0.40, "surprise",  0.75, 0.5, "ADJ"),
    "astonished":   _e(0.30, "surprise",  0.75, 0.4, "ADJ"),
    "stunned":      _e(0.10, "surprise",  0.70, 0.4, "ADJ"),
    "speechless":   _e(0.10, "surprise",  0.70, 0.4, "ADJ"),
    "unexpected":   _e(0.05, "surprise",  0.65, 0.3, "ADJ"),
    "surprised":    _e(0.20, "surprise",  0.75, 0.4, "ADJ"),
    "surprise":     _e(0.25, "surprise",  0.75, 0.4, "NOUN"),
    "awe":          _e(0.55, "surprise",  0.70, 0.4, "NOUN"),

    # ── Common conversational ─────────────────────────────────
    "want":         _e(0.15, "neutral",   0.50, 0.1, "VERB"),
    "need":         _e(0.05, "neutral",   0.50, 0.2, "VERB"),
    "think":        _e(0.05, "neutral",   0.45, 0.0, "VERB"),
    "know":         _e(0.10, "neutral",   0.50, 0.0, "VERB"),
    "believe":      _e(0.20, "neutral",   0.55, 0.1, "VERB"),
    "understand":   _e(0.30, "positive",  0.60, 0.1, "VERB"),
    "remember":     _e(0.10, "neutral",   0.50, 0.0, "VERB"),
    "forget":       _e(-0.20, "neutral",  0.55, 0.1, "VERB"),
    "learn":        _e(0.40, "positive",  0.65, 0.1, "VERB"),
    "teach":        _e(0.40, "positive",  0.65, 0.1, "VERB"),
    "work":         _e(0.10, "neutral",   0.45, 0.0, "VERB"),
    "play":         _e(0.40, "positive",  0.60, 0.1, "VERB"),
    "eat":          _e(0.15, "neutral",   0.45, 0.0, "VERB"),
    "drink":        _e(0.10, "neutral",   0.45, 0.0, "VERB"),
    "sleep":        _e(0.15, "neutral",   0.45, 0.0, "VERB"),
    "wait":         _e(-0.10, "neutral",  0.45, 0.0, "VERB"),
    "try":          _e(0.20, "neutral",   0.55, 0.1, "VERB"),
    "change":       _e(0.05, "neutral",   0.45, 0.1, "VERB"),
    "make":         _e(0.10, "neutral",   0.45, 0.0, "VERB"),
    "give":         _e(0.30, "positive",  0.55, 0.1, "VERB"),
    "take":         _e(-0.05, "neutral",  0.45, 0.0, "VERB"),
    "come":         _e(0.10, "neutral",   0.45, 0.0, "VERB"),
    "go":           _e(0.05, "neutral",   0.45, 0.0, "VERB"),
    "see":          _e(0.10, "neutral",   0.45, 0.0, "VERB"),
    "hear":         _e(0.10, "neutral",   0.45, 0.0, "VERB"),
    "feel":         _e(0.10, "neutral",   0.45, 0.1, "VERB"),
    "say":          _e(0.05, "neutral",   0.45, 0.0, "VERB"),
    "tell":         _e(0.05, "neutral",   0.45, 0.0, "VERB"),
    "ask":          _e(0.05, "neutral",   0.50, 0.1, "VERB"),
    "answer":       _e(0.15, "neutral",   0.50, 0.1),
    "help":         _e(0.55, "positive",  0.75, 0.2, "VERB"),
    "support":      _e(0.55, "positive",  0.70, 0.2, "VERB"),
    "friend":       _e(0.65, "positive",  0.75, 0.2, "NOUN"),
    "family":       _e(0.55, "positive",  0.70, 0.2, "NOUN"),
    "people":       _e(0.10, "neutral",   0.45, 0.0, "NOUN"),
    "child":        _e(0.25, "neutral",   0.45, 0.0, "NOUN"),
    "children":     _e(0.25, "neutral",   0.45, 0.0, "NOUN"),
    "baby":         _e(0.35, "positive",  0.50, 0.1, "NOUN"),
    "home":         _e(0.35, "positive",  0.55, 0.1, "NOUN"),
    "life":         _e(0.20, "neutral",   0.50, 0.1, "NOUN"),
    "world":        _e(0.10, "neutral",   0.45, 0.0, "NOUN"),
    "food":         _e(0.25, "neutral",   0.50, 0.0, "NOUN"),
    "water":        _e(0.10, "neutral",   0.50, 0.0, "NOUN"),
    "important":    _e(0.30, "positive",  0.70, 0.3, "ADJ"),
    "serious":      _e(-0.15, "neutral",  0.60, 0.2, "ADJ"),
    "simple":       _e(0.20, "neutral",   0.50, 0.0, "ADJ"),
    "easy":         _e(0.30, "positive",  0.55, 0.0, "ADJ"),
    "new":          _e(0.20, "neutral",   0.45, 0.0, "ADJ"),
    "old":          _e(-0.05, "neutral",  0.40, 0.0, "ADJ"),
    "big":          _e(0.10, "neutral",   0.40, 0.1, "ADJ"),
    "small":        _e(0.00, "neutral",   0.40, 0.0, "ADJ"),
    "fast":         _e(0.15, "neutral",   0.45, 0.1, "ADJ"),
    "slow":         _e(-0.10, "neutral",  0.45, 0.0, "ADJ"),

    # ── Emphasis-carrying words ───────────────────────────────
    "must":         _e(0.10, "emphasis",  0.65, 0.4, "VERB"),
    "should":       _e(0.05, "neutral",   0.55, 0.2, "VERB"),
    "urgent":       _e(-0.20, "emphasis", 0.75, 0.5, "ADJ"),
    "critical":     _e(-0.15, "emphasis", 0.75, 0.5, "ADJ"),
    "essential":    _e(0.15, "emphasis",  0.70, 0.4, "ADJ"),
    "vital":        _e(0.10, "emphasis",  0.70, 0.4, "ADJ"),
    "crucial":      _e(0.05, "emphasis",  0.70, 0.4, "ADJ"),
    "immediate":    _e(0.00, "emphasis",  0.65, 0.4, "ADJ"),
    "now":          _e(0.00, "neutral",   0.50, 0.3, "ADV"),
    "attention":    _e(0.05, "emphasis",  0.65, 0.4, "NOUN"),
    "listen":       _e(0.05, "emphasis",  0.65, 0.3, "VERB"),
    "look":         _e(0.05, "neutral",   0.50, 0.2, "VERB"),
    "watch":        _e(0.05, "neutral",   0.50, 0.1, "VERB"),
}


# ──────────────────────────────────────────────────────────────
# Multiword phrases (matched before single words, longest first)
# ──────────────────────────────────────────────────────────────

PHRASES: Dict[str, LexiconEntry] = {
    # Gratitude / politeness
    "thank you":        _e(0.80, "positive",      0.90, 0.4),
    "thanks a lot":     _e(0.80, "positive",      0.85, 0.4),
    "many thanks":      _e(0.80, "positive",      0.85, 0.4),
    "much appreciated": _e(0.80, "positive",      0.85, 0.3),
    "you're welcome":   _e(0.65, "positive",      0.80, 0.2),
    "no problem":       _e(0.50, "positive",      0.75, 0.1),
    "no worries":       _e(0.50, "positive",      0.75, 0.1),

    # Greetings
    "good morning":     _e(0.60, "positive",      0.80, 0.2),
    "good afternoon":   _e(0.55, "positive",      0.75, 0.1),
    "good evening":     _e(0.50, "positive",      0.75, 0.1),
    "good night":       _e(0.40, "positive",      0.70, 0.1),
    "how are you":      _e(0.45, "positive",      0.75, 0.1),
    "nice to meet you": _e(0.65, "positive",      0.80, 0.2),
    "see you later":    _e(0.40, "positive",      0.65, 0.1),
    "take care":        _e(0.50, "positive",      0.70, 0.2),

    # Affirmations
    "of course":        _e(0.55, "positive",      0.80, 0.3),
    "for sure":         _e(0.50, "positive",      0.75, 0.2),
    "all right":        _e(0.25, "neutral",       0.65, 0.0),
    "sounds good":      _e(0.55, "positive",      0.70, 0.1),
    "well done":        _e(0.75, "positive",      0.85, 0.4),
    "good job":         _e(0.75, "positive",      0.85, 0.4),
    "great job":        _e(0.85, "very_positive",  0.85, 0.5),
    "way to go":        _e(0.70, "positive",      0.75, 0.4),

    # Apologies
    "I'm sorry":        _e(-0.45, "negative",     0.80, 0.2),
    "i am sorry":       _e(-0.45, "negative",     0.80, 0.2),
    "so sorry":         _e(-0.55, "negative",     0.85, 0.3),
    "my apologies":     _e(-0.40, "negative",     0.75, 0.2),
    "excuse me":        _e(0.15, "neutral",       0.65, 0.1),
    "pardon me":        _e(0.15, "neutral",       0.65, 0.1),

    # Empathy
    "I understand":     _e(0.35, "positive",      0.70, 0.2),
    "i understand":     _e(0.35, "positive",      0.70, 0.2),
    "I feel you":       _e(0.40, "positive",      0.65, 0.2),
    "don't worry":      _e(0.40, "positive",      0.70, 0.2),
    "it's okay":        _e(0.30, "positive",      0.65, 0.1),
    "it's fine":        _e(0.25, "neutral",       0.55, 0.0),
    "no big deal":      _e(0.20, "neutral",       0.60, 0.0),
    "never mind":       _e(0.05, "neutral",       0.55, 0.0),

    # Negative phrases
    "I can't":          _e(-0.35, "negative",     0.70, 0.2),
    "i hate":           _e(-0.85, "very_negative", 0.90, 0.5),
    "not fair":         _e(-0.55, "negative",     0.75, 0.3),
    "shut up":          _e(-0.70, "anger",        0.85, 0.5),
    "go away":          _e(-0.55, "negative",     0.75, 0.3),
    "get out":          _e(-0.60, "anger",        0.80, 0.4),
    "oh no":            _e(-0.45, "negative",     0.75, 0.3),
    "too bad":          _e(-0.40, "negative",     0.65, 0.1),
    "not good":         _e(-0.50, "negative",     0.75, 0.2),
    "feel bad":         _e(-0.50, "negative",     0.70, 0.2),

    # Surprise phrases
    "oh my god":        _e(0.30, "surprise",      0.75, 0.6),
    "oh my":            _e(0.20, "surprise",      0.65, 0.4),
    "no way":           _e(0.15, "surprise",      0.70, 0.5),
    "i can't believe":  _e(0.10, "surprise",      0.70, 0.5),
    "what the":         _e(-0.10, "surprise",     0.60, 0.5),

    # Emphasis phrases
    "very much":        _e(0.50, "positive",      0.75, 0.3),
    "a lot":            _e(0.15, "neutral",       0.50, 0.2),
    "so much":          _e(0.30, "emphasis",      0.65, 0.4),
    "right now":        _e(0.00, "emphasis",      0.55, 0.4),
}


# ──────────────────────────────────────────────────────────────
# Intensifiers (multiply abs(score) and emphasis)
# ──────────────────────────────────────────────────────────────

INTENSIFIERS: Dict[str, float] = {
    "very":         1.40,
    "really":       1.35,
    "extremely":    1.60,
    "incredibly":   1.55,
    "absolutely":   1.50,
    "totally":      1.40,
    "completely":   1.45,
    "utterly":      1.55,
    "deeply":       1.40,
    "highly":       1.35,
    "strongly":     1.35,
    "so":           1.30,
    "too":          1.25,
    "super":        1.40,
    "damn":         1.35,
    "bloody":       1.30,
    "friggin":      1.25,
    "freaking":     1.25,
    "awfully":      1.35,
    "terribly":     1.30,
    "exceptionally": 1.50,
    "remarkably":   1.40,
    "unbelievably": 1.55,
    "immensely":    1.45,
    "enormously":   1.45,
    "profoundly":   1.45,
    "seriously":    1.30,
    "truly":        1.35,
    "genuinely":    1.30,
    "especially":   1.25,
    "particularly": 1.25,
    "quite":        1.15,   # mild intensifier
    "rather":       1.10,   # very mild
    "fairly":       1.10,   # very mild
    "pretty":       1.15,   # colloquial intensifier
}

# ──────────────────────────────────────────────────────────────
# Diminishers (reduce abs(score) and emphasis)
# ──────────────────────────────────────────────────────────────

DIMINISHERS: Dict[str, float] = {
    "slightly":     0.50,
    "somewhat":     0.55,
    "a bit":        0.55,   # handled as phrase in engine
    "barely":       0.40,
    "hardly":       0.40,
    "mildly":       0.55,
    "a little":     0.55,   # handled as phrase in engine
    "kind of":      0.60,   # handled as phrase in engine
    "sort of":      0.60,   # handled as phrase in engine
    "almost":       0.65,
    "nearly":       0.70,
    "marginally":   0.45,
    "partially":    0.60,
    "partly":       0.60,
    "just":         0.75,   # "just okay" — mild reduction
    "only":         0.70,
    "merely":       0.55,
}


# ──────────────────────────────────────────────────────────────
# Negation words — trigger polarity flip in a window
# ──────────────────────────────────────────────────────────────

NEGATION_WORDS: FrozenSet[str] = frozenset({
    "not", "no", "never", "neither", "nor", "nobody", "nothing",
    "nowhere", "none", "cannot", "can't", "cant", "couldn't", "couldnt",
    "wouldn't", "wouldnt", "shouldn't", "shouldnt", "won't", "wont",
    "don't", "dont", "doesn't", "doesnt", "didn't", "didnt",
    "isn't", "isnt", "aren't", "arent", "wasn't", "wasnt",
    "weren't", "werent", "hasn't", "hasnt", "haven't", "havent",
    "hadn't", "hadnt", "without", "lack", "lacking",
    "hardly", "barely", "scarcely", "rarely", "seldom",
})


# ──────────────────────────────────────────────────────────────
# Question words
# ──────────────────────────────────────────────────────────────

QUESTION_WORDS: FrozenSet[str] = frozenset({
    "what", "where", "when", "who", "whom", "whose",
    "why", "how", "which", "whether",
})


# ──────────────────────────────────────────────────────────────
# Common contractions → expanded forms
# ──────────────────────────────────────────────────────────────

CONTRACTIONS: Dict[str, str] = {
    "i'm":      "i am",
    "i've":     "i have",
    "i'll":     "i will",
    "i'd":      "i would",
    "you're":   "you are",
    "you've":   "you have",
    "you'll":   "you will",
    "you'd":    "you would",
    "he's":     "he is",
    "she's":    "she is",
    "it's":     "it is",
    "we're":    "we are",
    "we've":    "we have",
    "we'll":    "we will",
    "we'd":     "we would",
    "they're":  "they are",
    "they've":  "they have",
    "they'll":  "they will",
    "they'd":   "they would",
    "that's":   "that is",
    "there's":  "there is",
    "here's":   "here is",
    "who's":    "who is",
    "what's":   "what is",
    "where's":  "where is",
    "when's":   "when is",
    "how's":    "how is",
    "why's":    "why is",
    "let's":    "let us",
    "can't":    "cannot",
    "won't":    "will not",
    "don't":    "do not",
    "doesn't":  "does not",
    "didn't":   "did not",
    "isn't":    "is not",
    "aren't":   "are not",
    "wasn't":   "was not",
    "weren't":  "were not",
    "hasn't":   "has not",
    "haven't":  "have not",
    "hadn't":   "had not",
    "couldn't": "could not",
    "wouldn't": "would not",
    "shouldn't": "should not",
    "mustn't":  "must not",
    "needn't":  "need not",
    "shan't":   "shall not",
    "ain't":    "is not",
    "gonna":    "going to",
    "gotta":    "got to",
    "wanna":    "want to",
    "lemme":    "let me",
    "gimme":    "give me",
    "kinda":    "kind of",
    "sorta":    "sort of",
    "coulda":   "could have",
    "woulda":   "would have",
    "shoulda":  "should have",
    "mighta":   "might have",
    "musta":    "must have",
}


# ──────────────────────────────────────────────────────────────
# Validation
# ──────────────────────────────────────────────────────────────

def validate_lexicon() -> bool:
    """
    Validate all lexicon entries against schema constraints.

    Checks:
      - All labels are members of VALID_LABELS.
      - All scores are in [-1.0, 1.0].
      - All confidence values are in [0.0, 1.0].
      - All emphasis values are in [0.0, 1.0].

    Returns:
        True if valid. Raises ValueError with details if invalid.
    """
    errors = []

    for source_name, source_dict in [("LEXICON", LEXICON), ("PHRASES", PHRASES)]:
        for word, entry in source_dict.items():
            if entry.label not in VALID_LABELS:
                errors.append(
                    f"{source_name}['{word}']: invalid label '{entry.label}' "
                    f"(valid: {sorted(VALID_LABELS)})"
                )
            if not (-1.0 <= entry.score <= 1.0):
                errors.append(
                    f"{source_name}['{word}']: score {entry.score} out of [-1.0, 1.0]"
                )
            if not (0.0 <= entry.confidence <= 1.0):
                errors.append(
                    f"{source_name}['{word}']: confidence {entry.confidence} out of [0.0, 1.0]"
                )
            if not (0.0 <= entry.emphasis <= 1.0):
                errors.append(
                    f"{source_name}['{word}']: emphasis {entry.emphasis} out of [0.0, 1.0]"
                )

    if errors:
        raise ValueError(
            f"Lexicon validation failed ({len(errors)} errors):\n"
            + "\n".join(f"  - {e}" for e in errors)
        )

    return True
