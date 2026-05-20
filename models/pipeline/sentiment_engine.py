"""
Sentiment Engine — layered, lexicon-based sentiment analysis for SIGNiFy.

Implements a 6-stage pipeline:
  1. Text preprocessing (contractions, normalization)
  2. Tokenization with punctuation context
  3. Multiword phrase matching (longest-match-first)
  4. Lexicon lookup + base scoring
  5. Negation window detection + intensifier/diminisher scaling
  6. Sentence aggregation (confidence-weighted) + question/emphasis detection

Design contracts:
  - Conforms to SentimentAnalyzerProtocol (stateless analyze() method).
  - Thread-safe: no mutable instance state between analyze() calls.
  - Returns SentimentResult with fully populated SentimentToken objects.
  - Unknown words fall back to neutral (score=0.0, confidence=0.3).
  - Empty/whitespace input returns a valid empty SentimentResult.

Performance targets:
  - < 5ms per sentence (≤50 words), lexicon-only mode
  - < 2MB memory footprint
"""

from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Optional, Tuple

from pipeline.sentiment_adapter import SentimentResult, SentimentToken

# Lazy import — avoid circular at module level
_lexicon_module = None


def _get_lexicon():
    """Lazy-load the lexicon module to avoid import-time overhead."""
    global _lexicon_module
    if _lexicon_module is None:
        from config import sentiment_lexicon as _mod
        _lexicon_module = _mod
    return _lexicon_module


# ──────────────────────────────────────────────────────────────
# Stage 1: Text Preprocessing
# ──────────────────────────────────────────────────────────────

# Precompiled regex patterns (module-level for performance)
_RE_WHITESPACE = re.compile(r"\s+")
_RE_REPEATED_PUNCT = re.compile(r"([!?.])\1{2,}")  # !!! → !!
_MAX_INPUT_LENGTH = 10_000


def preprocess_text(text: str) -> str:
    """
    Normalize and clean input text.

    Steps:
      - Truncate to MAX_INPUT_LENGTH with warning.
      - Unicode NFKC normalization (handles smart quotes, ligatures, etc.).
      - Lowercase.
      - Expand contractions ("don't" → "do not").
      - Collapse excessive whitespace.
      - Cap repeated punctuation (!!!! → !!).

    Args:
        text: Raw input string.

    Returns:
        Cleaned, lowercased string ready for tokenization.
    """
    if not text or not text.strip():
        return ""

    # Truncate very long inputs
    if len(text) > _MAX_INPUT_LENGTH:
        text = text[:_MAX_INPUT_LENGTH]

    # Unicode normalization
    text = unicodedata.normalize("NFKC", text)

    # Normalize curly/smart apostrophes to straight apostrophe
    text = text.replace("\u2019", "'").replace("\u2018", "'")

    # Lowercase
    text = text.lower()

    # Expand contractions
    lex = _get_lexicon()
    for contraction, expansion in lex.CONTRACTIONS.items():
        # Word-boundary-aware replacement to avoid partial matches
        text = re.sub(
            r"\b" + re.escape(contraction) + r"\b",
            expansion,
            text
        )

    # Cap repeated punctuation
    text = _RE_REPEATED_PUNCT.sub(r"\1\1", text)

    # Collapse whitespace
    text = _RE_WHITESPACE.sub(" ", text).strip()

    return text


# ──────────────────────────────────────────────────────────────
# Stage 2: Tokenization
# ──────────────────────────────────────────────────────────────

# Tokenizer splits on whitespace but preserves trailing punctuation
# as metadata. E.g., "hello!" → word="hello", trailing_punct="!"
_RE_TRAILING_PUNCT = re.compile(r"^(.*?)\s*([.!?,;:]+)$")


class _RawToken:
    """Internal token representation during analysis."""

    __slots__ = (
        "word", "original", "trailing_punct", "position",
        "score", "label", "confidence", "emphasis",
        "pos_hint", "is_negated", "negation_source",
        "intensifier_applied", "is_question_word",
    )

    def __init__(self, word: str, original: str, trailing_punct: str,
                 position: int):
        self.word = word
        self.original = original
        self.trailing_punct = trailing_punct
        self.position = position

        # Scoring fields (populated in later stages)
        self.score: float = 0.0
        self.label: str = "neutral"
        self.confidence: float = 0.3   # default for unknown words
        self.emphasis: float = 0.0
        self.pos_hint: str = ""
        self.is_negated: bool = False
        self.negation_source: str = ""
        self.intensifier_applied: str = ""
        self.is_question_word: bool = False


def tokenize(text: str) -> List[_RawToken]:
    """
    Split preprocessed text into _RawToken objects.

    Each token preserves:
      - The clean word (letters/numbers only).
      - The original form (with punctuation).
      - Trailing punctuation (for emotion cue detection).
      - Position index in the sequence.

    Args:
        text: Preprocessed (lowercased, contractions expanded) text.

    Returns:
        List of _RawToken objects.
    """
    if not text:
        return []

    raw_words = text.split()
    tokens: List[_RawToken] = []

    for i, raw in enumerate(raw_words):
        # Separate trailing punctuation
        match = _RE_TRAILING_PUNCT.match(raw)
        if match:
            word_part = match.group(1)
            punct = match.group(2)
        else:
            word_part = raw
            punct = ""

        # Clean the word to letters/digits/hyphens/apostrophes
        clean = re.sub(r"[^\w'-]", "", word_part)
        if not clean:
            # Pure punctuation token — skip but note the punct
            continue

        tokens.append(_RawToken(
            word=clean,
            original=raw,
            trailing_punct=punct,
            position=i,
        ))

    return tokens


# ──────────────────────────────────────────────────────────────
# Stage 3: Multiword Phrase Matching (longest-match-first)
# ──────────────────────────────────────────────────────────────

def match_phrases(tokens: List[_RawToken]) -> List[_RawToken]:
    """
    Merge consecutive tokens that form known multiword phrases.

    Uses longest-match-first strategy: checks 4-word windows, then
    3-word, then 2-word. Matched tokens are merged into a single
    _RawToken with the phrase's lexicon entry applied.

    Args:
        tokens: List of raw tokens from tokenization.

    Returns:
        New list of tokens with phrases merged.
    """
    lex = _get_lexicon()
    phrases = lex.PHRASES
    question_words = lex.QUESTION_WORDS

    if not phrases or not tokens:
        return tokens

    result: List[_RawToken] = []
    i = 0
    n = len(tokens)

    while i < n:
        matched = False

        # Try descending window sizes (4, 3, 2)
        for window_size in (4, 3, 2):
            if i + window_size > n:
                continue

            window_tokens = tokens[i:i + window_size]
            phrase_words = " ".join(t.word for t in window_tokens)

            if phrase_words in phrases:
                entry = phrases[phrase_words]
                merged = _RawToken(
                    word=phrase_words,
                    original=" ".join(t.original for t in window_tokens),
                    trailing_punct=window_tokens[-1].trailing_punct,
                    position=window_tokens[0].position,
                )
                merged.score = entry.score
                merged.label = entry.label
                merged.confidence = entry.confidence
                merged.emphasis = entry.emphasis
                merged.pos_hint = entry.pos_hint

                # Propagate question-word status from constituents
                if any(t.word in question_words for t in window_tokens):
                    merged.is_question_word = True

                result.append(merged)
                i += window_size
                matched = True
                break

        if not matched:
            result.append(tokens[i])
            i += 1

    return result


# ──────────────────────────────────────────────────────────────
# Stage 4: Lexicon Lookup
# ──────────────────────────────────────────────────────────────

def apply_lexicon(tokens: List[_RawToken]) -> List[_RawToken]:
    """
    Look up each unscored token in the sentiment lexicon.

    Tokens that were already scored by phrase matching are skipped.
    Unknown words receive neutral defaults (score=0.0, confidence=0.3).

    Also marks question words.

    Args:
        tokens: Token list (may include phrase-merged tokens).

    Returns:
        Same list with score/label/confidence/emphasis populated.
    """
    lex = _get_lexicon()
    lexicon = lex.LEXICON
    question_words = lex.QUESTION_WORDS

    for tok in tokens:
        # Check question-word status independently (even for phrase tokens)
        if not tok.is_question_word and tok.word in question_words:
            tok.is_question_word = True

        # Skip tokens already scored by phrase matching
        if tok.confidence > 0.3 or tok.score != 0.0:
            continue

        # Mark question words with appropriate label
        if tok.word in question_words:
            tok.label = "question"
            tok.confidence = 0.7

        # Lexicon lookup
        if tok.word in lexicon:
            entry = lexicon[tok.word]
            tok.score = entry.score
            tok.label = entry.label
            tok.confidence = entry.confidence
            tok.emphasis = entry.emphasis
            tok.pos_hint = entry.pos_hint
        # else: stays at defaults (0.0 score, "neutral", 0.3 confidence)

    return tokens


# ──────────────────────────────────────────────────────────────
# Stage 5: Negation & Modifier Adjustment
# ──────────────────────────────────────────────────────────────

_NEGATION_DAMPEN_FACTOR = -0.85  # partial flip, not full inversion


def apply_negation_and_modifiers(
    tokens: List[_RawToken],
    negation_window: int = 3,
) -> List[_RawToken]:
    """
    Apply negation flipping and intensifier/diminisher scaling.

    Negation logic:
      - When a negation word is encountered, a window of `negation_window`
        tokens ahead is marked as negated.
      - Negated tokens have their score multiplied by NEGATION_DAMPEN_FACTOR
        (-0.85), producing a dampened polarity flip.
      - Double negation: if a token is in an active negation window and is
        itself a negation word, the window resets (cancels out).

    Modifier logic:
      - If a token is an intensifier (e.g., "very"), the NEXT scored token
        gets its |score| and emphasis scaled by the intensifier factor.
      - If a token is a diminisher (e.g., "slightly"), same but < 1.0 factor.

    Args:
        tokens: Token list with lexicon scores applied.
        negation_window: How many tokens ahead a negation word affects.

    Returns:
        Same list with adjusted scores.
    """
    lex = _get_lexicon()
    negation_words = lex.NEGATION_WORDS
    intensifiers = lex.INTENSIFIERS
    diminishers = lex.DIMINISHERS

    n = len(tokens)

    # --- Pass 1: Mark negation windows ---
    negation_remaining = 0
    negation_source = ""

    for i, tok in enumerate(tokens):
        if tok.word in negation_words:
            if negation_remaining > 0:
                # Double negation — cancel the window
                negation_remaining = 0
                negation_source = ""
            else:
                negation_remaining = negation_window
                negation_source = tok.word
            continue

        if negation_remaining > 0:
            tok.is_negated = True
            tok.negation_source = negation_source

            # Apply dampened polarity flip
            if tok.score != 0.0:
                tok.score = _clamp(tok.score * _NEGATION_DAMPEN_FACTOR, -1.0, 1.0)
                # Update label based on new score
                tok.label = _score_to_label(tok.score)

            negation_remaining -= 1

    # --- Pass 2: Apply intensifiers and diminishers ---
    pending_modifier: Optional[float] = None
    pending_modifier_word: str = ""

    for i, tok in enumerate(tokens):
        # Check if this token is a modifier
        if tok.word in intensifiers:
            pending_modifier = intensifiers[tok.word]
            pending_modifier_word = tok.word
            continue
        elif tok.word in diminishers:
            pending_modifier = diminishers[tok.word]
            pending_modifier_word = tok.word
            continue

        # Apply pending modifier to this token
        if pending_modifier is not None and tok.score != 0.0:
            # Scale the absolute magnitude while preserving sign
            sign = 1.0 if tok.score >= 0 else -1.0
            tok.score = _clamp(
                sign * abs(tok.score) * pending_modifier, -1.0, 1.0
            )
            tok.emphasis = _clamp(tok.emphasis * pending_modifier, 0.0, 1.0)
            tok.confidence = _clamp(
                tok.confidence + 0.1 if pending_modifier > 1.0 else tok.confidence,
                0.1, 1.0
            )
            tok.intensifier_applied = pending_modifier_word
            tok.label = _score_to_label(tok.score)

            pending_modifier = None
            pending_modifier_word = ""
        elif pending_modifier is not None:
            # Modifier followed by a neutral/unknown word — reset
            pending_modifier = None
            pending_modifier_word = ""

    return tokens


# ──────────────────────────────────────────────────────────────
# Stage 6: Sentence Aggregation
# ──────────────────────────────────────────────────────────────

def aggregate_sentence(
    tokens: List[_RawToken],
    original_text: str,
) -> SentimentResult:
    """
    Compute sentence-level sentiment and build final SentimentResult.

    Scoring:
      sentence_score = confidence-weighted mean of token scores.

    Label priority:
      1. Question (ends with ? or starts with question word)
      2. Emphasis (contains ! and max emphasis > 0.7)
      3. Score-based label (very_positive / positive / neutral / negative / very_negative)

    Confidence boosting:
      - Exclamation marks boost emphasis of adjacent tokens.

    Args:
        tokens: Fully scored token list.
        original_text: Original (un-preprocessed) input text.

    Returns:
        Complete SentimentResult.
    """
    # --- Detect sentence-level signals ---
    stripped = original_text.strip()
    ends_with_question = stripped.endswith("?")
    has_exclamation = "!" in stripped
    exclamation_count = stripped.count("!")

    has_question_word = any(t.is_question_word for t in tokens)

    is_question = ends_with_question or (
        has_question_word and not has_exclamation
    )

    # --- Apply punctuation-based emphasis boost ---
    if has_exclamation:
        punct_boost = min(1.0 + 0.2 * exclamation_count, 2.0)
        for tok in tokens:
            if tok.emphasis > 0.0 or abs(tok.score) > 0.3:
                tok.emphasis = _clamp(tok.emphasis * punct_boost, 0.0, 1.0)

    # --- Confidence-weighted sentence score ---
    total_weighted_score = 0.0
    total_confidence = 0.0
    max_emphasis = 0.0

    for tok in tokens:
        total_weighted_score += tok.score * tok.confidence
        total_confidence += tok.confidence
        max_emphasis = max(max_emphasis, tok.emphasis)

    sentence_score = (
        total_weighted_score / total_confidence if total_confidence > 0 else 0.0
    )
    sentence_score = _clamp(sentence_score, -1.0, 1.0)

    # --- Sentence label (priority order) ---
    if is_question:
        sentence_label = "question"
    elif has_exclamation and max_emphasis > 0.7:
        sentence_label = "emphasis"
    else:
        sentence_label = _score_to_label(sentence_score)

    # --- Build SentimentToken objects ---
    sentiment_tokens = []
    for tok in tokens:
        metadata: Dict = {}
        if tok.negation_source:
            metadata["negation_source"] = tok.negation_source
        if tok.intensifier_applied:
            metadata["intensifier_applied"] = tok.intensifier_applied

        sentiment_tokens.append(SentimentToken(
            word=tok.word,
            sentiment_score=round(tok.score, 4),
            sentiment_label=tok.label,
            confidence=round(tok.confidence, 4),
            pos_tag=tok.pos_hint,
            is_negated=tok.is_negated,
            emphasis=round(tok.emphasis, 4),
            entity_type="",
            metadata=metadata,
        ))

    return SentimentResult(
        tokens=sentiment_tokens,
        sentence_score=round(sentence_score, 4),
        sentence_label=sentence_label,
        is_question=is_question,
        source_text=original_text,
    )


# ──────────────────────────────────────────────────────────────
# Helper functions
# ──────────────────────────────────────────────────────────────

def _clamp(value: float, lo: float, hi: float) -> float:
    """Clamp a value to [lo, hi]."""
    return max(lo, min(hi, value))


def _score_to_label(score: float) -> str:
    """
    Convert a continuous score to a categorical label.

    Uses the same thresholds as sentiment_config.score_to_label
    but with additional anger/concerned/surprise handled by the
    lexicon directly (those labels come from entry data, not score).
    """
    if score >= 0.7:
        return "very_positive"
    elif score >= 0.3:
        return "positive"
    elif score > -0.3:
        return "neutral"
    elif score > -0.7:
        return "negative"
    else:
        return "very_negative"


# ──────────────────────────────────────────────────────────────
# Main Analyzer Class
# ──────────────────────────────────────────────────────────────

class LexiconSentimentAnalyzer:
    """
    Production-ready, lexicon-based sentiment analyzer.

    Conforms to SentimentAnalyzerProtocol. Stateless — all analysis
    state is local to each analyze() call.

    Features:
      - 500+ word curated lexicon with sign-language-relevant vocabulary
      - Multiword phrase matching (longest-match-first)
      - Negation window detection with dampened polarity flip
      - Intensifier/diminisher scaling
      - Question and emphasis detection (punctuation + word cues)
      - Confidence-weighted sentence scoring
      - Optional NLP enrichment (spaCy, NLTK, TextBlob) via nlp_integration

    Usage:
        analyzer = LexiconSentimentAnalyzer()
        result = analyzer.analyze("I am not happy about this terrible situation!")
        print(result.sentence_score)   # negative
        print(result.is_question)      # False
        for tok in result.tokens:
            print(f"{tok.word}: {tok.score} ({tok.label})")

    Args:
        negation_window: Number of tokens ahead a negation word affects.
            Default 3.
        enable_nlp: Whether to attempt NLP enrichment if libraries are
            available. Default True.
    """

    def __init__(
        self,
        negation_window: int = 3,
        enable_nlp: bool = True,
    ):
        self._negation_window = negation_window
        self._enable_nlp = enable_nlp

        # Pre-validate the lexicon on first instantiation (fast, one-time)
        _get_lexicon().validate_lexicon()

    def analyze(self, text: str) -> SentimentResult:
        """
        Analyze text and return sentiment data.

        Conforms to SentimentAnalyzerProtocol.

        Args:
            text: Any UTF-8 string (including empty).

        Returns:
            SentimentResult with fully populated token and sentence data.
            Never returns None. Never raises on valid UTF-8 input.
        """
        # Handle empty/whitespace input
        if not text or not text.strip():
            return SentimentResult(
                tokens=[],
                sentence_score=0.0,
                sentence_label="neutral",
                is_question=False,
                source_text=text or "",
            )

        original_text = text

        # Stage 1: Preprocess
        cleaned = preprocess_text(text)
        if not cleaned:
            return SentimentResult(
                tokens=[],
                sentence_score=0.0,
                sentence_label="neutral",
                is_question=False,
                source_text=original_text,
            )

        # Stage 2: Tokenize
        tokens = tokenize(cleaned)
        if not tokens:
            return SentimentResult(
                tokens=[],
                sentence_score=0.0,
                sentence_label="neutral",
                is_question=False,
                source_text=original_text,
            )

        # Stage 3: Phrase matching
        tokens = match_phrases(tokens)

        # Stage 4: Lexicon lookup
        tokens = apply_lexicon(tokens)

        # Stage 5: Negation & modifiers
        tokens = apply_negation_and_modifiers(
            tokens, negation_window=self._negation_window
        )

        # Stage 6: Sentence aggregation
        result = aggregate_sentence(tokens, original_text)

        # Optional: NLP enrichment
        if self._enable_nlp:
            result = self._try_nlp_enrichment(result)

        return result

    def _try_nlp_enrichment(self, result: SentimentResult) -> SentimentResult:
        """
        Attempt NLP enrichment if libraries are available.

        Failures are silently caught — enrichment is strictly optional.
        """
        try:
            from pipeline.nlp_integration import enrich_result
            return enrich_result(result)
        except (ImportError, Exception):
            # NLP not available or failed — return unchanged
            return result


class AutoSentimentAnalyzer:
    """
    Auto-detecting analyzer that uses the best available backend.

    Selection order:
      1. NLP-enriched LexiconSentimentAnalyzer (if spaCy/NLTK available)
      2. Lexicon-only LexiconSentimentAnalyzer (always available)

    This class is a thin wrapper — it delegates to LexiconSentimentAnalyzer
    with NLP enrichment enabled.
    """

    def __init__(self):
        self._inner = LexiconSentimentAnalyzer(enable_nlp=True)

    def analyze(self, text: str) -> SentimentResult:
        """Analyze text using the best available backend."""
        return self._inner.analyze(text)
