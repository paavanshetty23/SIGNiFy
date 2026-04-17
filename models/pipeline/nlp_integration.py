"""
NLP Integration — optional enrichment layer for the sentiment engine.

Auto-detects installed NLP libraries and enhances SentimentResult tokens
with additional information (POS tags, named entities, secondary sentiment
signals). All integrations are strictly optional and fail gracefully.

Supported backends (in priority order):
  1. spaCy  — POS tagging, named entity recognition
  2. NLTK   — VADER sentiment (secondary signal)
  3. TextBlob — polarity/subjectivity (secondary signal)

Design contracts:
  - All imports are LAZY (only when first used, not at module load).
  - enrich_result() never raises — failures return the input unchanged.
  - Enrichment MUST NOT overwrite token.word (identity).
  - Enrichment SHOULD NOT overwrite sentiment_score unless higher confidence.
  - Enrichment MAY update: pos_tag, entity_type, confidence, metadata.

Performance:
  - Cold start: < 2s (dominated by spaCy model loading).
  - Per-call: < 50ms (after cold start).
"""

from __future__ import annotations

import logging
from typing import List, Optional

from pipeline.sentiment_adapter import SentimentResult, SentimentToken

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────
# Backend availability detection
# ──────────────────────────────────────────────────────────────

_spacy_nlp = None  # cached spaCy pipeline
_spacy_checked = False

_nltk_vader = None  # cached VADER analyzer
_nltk_checked = False

_textblob_checked = False
_textblob_available = False


def _try_load_spacy():
    """Try to load spaCy with the small English model. One-shot."""
    global _spacy_nlp, _spacy_checked
    if _spacy_checked:
        return _spacy_nlp
    _spacy_checked = True
    try:
        import spacy
        _spacy_nlp = spacy.load("en_core_web_sm")
        logger.info("[NLP] spaCy loaded (en_core_web_sm)")
    except (ImportError, OSError) as e:
        logger.debug(f"[NLP] spaCy not available: {e}")
        _spacy_nlp = None
    return _spacy_nlp


def _try_load_vader():
    """Try to load NLTK's VADER sentiment analyzer. One-shot."""
    global _nltk_vader, _nltk_checked
    if _nltk_checked:
        return _nltk_vader
    _nltk_checked = True
    try:
        from nltk.sentiment import SentimentIntensityAnalyzer
        _nltk_vader = SentimentIntensityAnalyzer()
        logger.info("[NLP] NLTK VADER loaded")
    except (ImportError, LookupError) as e:
        logger.debug(f"[NLP] NLTK VADER not available: {e}")
        _nltk_vader = None
    return _nltk_vader


def _try_check_textblob():
    """Check if TextBlob is importable. One-shot."""
    global _textblob_checked, _textblob_available
    if _textblob_checked:
        return _textblob_available
    _textblob_checked = True
    try:
        import textblob  # noqa: F401
        _textblob_available = True
        logger.info("[NLP] TextBlob available")
    except ImportError:
        _textblob_available = False
        logger.debug("[NLP] TextBlob not available")
    return _textblob_available


# ──────────────────────────────────────────────────────────────
# Main enrichment function
# ──────────────────────────────────────────────────────────────

def enrich_result(result: SentimentResult) -> SentimentResult:
    """
    Enrich a SentimentResult with NLP-derived data.

    Tries each available backend in order: spaCy → NLTK → TextBlob.
    Enrichment is additive — it only fills in missing data, never
    overwrites existing high-confidence scores.

    Args:
        result: The SentimentResult to enrich.

    Returns:
        The same (or enriched) SentimentResult. Never raises.
    """
    if not result.tokens:
        return result

    try:
        result = _enrich_with_spacy(result)
    except Exception as e:
        logger.debug(f"[NLP] spaCy enrichment failed: {e}")

    try:
        result = _enrich_with_vader(result)
    except Exception as e:
        logger.debug(f"[NLP] VADER enrichment failed: {e}")

    try:
        result = _enrich_with_textblob(result)
    except Exception as e:
        logger.debug(f"[NLP] TextBlob enrichment failed: {e}")

    return result


# ──────────────────────────────────────────────────────────────
# spaCy enrichment — POS tags and named entities
# ──────────────────────────────────────────────────────────────

def _enrich_with_spacy(result: SentimentResult) -> SentimentResult:
    """Add POS tags and entity types from spaCy."""
    nlp = _try_load_spacy()
    if nlp is None:
        return result

    text = result.source_text
    if not text:
        text = " ".join(t.word for t in result.tokens)

    doc = nlp(text)

    # Build a word → spaCy token map (best-effort alignment)
    spacy_map = {}
    for spacy_tok in doc:
        key = spacy_tok.text.lower().strip(".,!?;:'\"")
        if key and key not in spacy_map:
            spacy_map[key] = spacy_tok

    for tok in result.tokens:
        clean_word = tok.word.lower()
        if clean_word in spacy_map:
            stok = spacy_map[clean_word]

            # Fill in POS tag if empty
            if not tok.pos_tag:
                tok.pos_tag = stok.pos_

            # Fill in entity type if empty and entity exists
            if not tok.entity_type and stok.ent_type_:
                tok.entity_type = stok.ent_type_

            # Add spaCy metadata
            tok.metadata["spacy_lemma"] = stok.lemma_
            tok.metadata["spacy_dep"] = stok.dep_

    return result


# ──────────────────────────────────────────────────────────────
# NLTK VADER enrichment — secondary sentiment signal
# ──────────────────────────────────────────────────────────────

def _enrich_with_vader(result: SentimentResult) -> SentimentResult:
    """Add VADER compound score as secondary signal in metadata."""
    vader = _try_load_vader()
    if vader is None:
        return result

    text = result.source_text or " ".join(t.word for t in result.tokens)
    scores = vader.polarity_scores(text)

    # Store VADER scores as metadata on the result
    # We don't override the lexicon scores — VADER is a secondary signal
    for tok in result.tokens:
        tok.metadata["vader_compound"] = scores["compound"]

    # If our sentence score is very neutral but VADER has a strong opinion,
    # nudge our confidence down (we might be missing something)
    vader_compound = scores["compound"]
    if abs(result.sentence_score) < 0.15 and abs(vader_compound) > 0.5:
        for tok in result.tokens:
            if tok.confidence > 0.5:
                tok.metadata["vader_conflict"] = True

    return result


# ──────────────────────────────────────────────────────────────
# TextBlob enrichment — polarity and subjectivity
# ──────────────────────────────────────────────────────────────

def _enrich_with_textblob(result: SentimentResult) -> SentimentResult:
    """Add TextBlob polarity/subjectivity as metadata."""
    if not _try_check_textblob():
        return result

    from textblob import TextBlob

    text = result.source_text or " ".join(t.word for t in result.tokens)
    blob = TextBlob(text)

    polarity = blob.sentiment.polarity       # [-1.0, 1.0]
    subjectivity = blob.sentiment.subjectivity  # [0.0, 1.0]

    for tok in result.tokens:
        tok.metadata["textblob_polarity"] = round(polarity, 4)
        tok.metadata["textblob_subjectivity"] = round(subjectivity, 4)

    return result


# ──────────────────────────────────────────────────────────────
# Diagnostic utility
# ──────────────────────────────────────────────────────────────

def available_backends() -> List[str]:
    """
    Return a list of available NLP backend names.

    Useful for diagnostics and logging.
    """
    backends = []
    if _try_load_spacy() is not None:
        backends.append("spacy")
    if _try_load_vader() is not None:
        backends.append("nltk_vader")
    if _try_check_textblob():
        backends.append("textblob")
    return backends
