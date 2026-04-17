"""
Sentiment Adapter — pluggable interface for sentiment analysis data.

This module defines the contract between the (yet-to-be-built) sentiment
analyzer and the 3D rendering pipeline. Any sentiment system that produces
data conforming to `SentimentToken` can be used.

Design rationale:
- The sentiment analyzer doesn't exist yet, so we use a Protocol (structural
  typing) rather than a base class. This means any object with the right
  attributes works — no inheritance required.
- Default/mock implementations are provided for testing and development.
- The adapter pattern allows swapping sentiment backends without touching
  the animation code.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Protocol, runtime_checkable


# ──────────────────────────────────────────────────────────────
# Data Models
# ──────────────────────────────────────────────────────────────

@dataclass
class SentimentToken:
    """
    A single word/token with its sentiment information.

    This is the primary data contract between the sentiment analyzer
    and the rendering system. If you're building the sentiment analyzer,
    produce a list of these.
    """

    word: str                          # The word/token text
    sentiment_score: float = 0.0       # Continuous score: -1.0 (very negative) to 1.0 (very positive)
    sentiment_label: str = "neutral"   # Categorical: "positive", "negative", "neutral", "question", etc.
    confidence: float = 1.0            # How confident the analyzer is (0.0 to 1.0)

    # Optional metadata (extensible for future requirements)
    pos_tag: str = ""                  # Part of speech: "NOUN", "VERB", "ADJ", etc.
    is_negated: bool = False           # Whether this token is negated
    emphasis: float = 0.0              # Extra emphasis (0.0 to 1.0)
    entity_type: str = ""              # Named entity type if applicable

    # Additional free-form metadata for forward compatibility
    metadata: Dict = field(default_factory=dict)

    # Convenience aliases for downstream consumers
    @property
    def score(self) -> float:
        return self.sentiment_score

    @property
    def label(self) -> str:
        return self.sentiment_label


@dataclass
class SentimentResult:
    """
    Complete sentiment analysis result for.a sentence or phrase.

    Includes both token-level and sentence-level sentiment.
    """

    tokens: List[SentimentToken]
    sentence_score: float = 0.0        # Overall sentence sentiment
    sentence_label: str = "neutral"    # Overall sentence label
    is_question: bool = False          # Whether the sentence is a question

    # Source metadata
    source_text: str = ""              # Original full text
    language: str = ""                 # Detected language code


# ──────────────────────────────────────────────────────────────
# Sentiment Analyzer Protocol (Interface)
# ──────────────────────────────────────────────────────────────

@runtime_checkable
class SentimentAnalyzerProtocol(Protocol):
    """
    Protocol that any sentiment analyzer must conform to.

    Implement this interface when building the sentiment analyzer.
    No inheritance needed — just implement the `analyze` method.
    """

    def analyze(self, text: str) -> SentimentResult:
        """Analyze text and return sentiment data."""
        ...


# ──────────────────────────────────────────────────────────────
# Default / Mock Implementations
# ──────────────────────────────────────────────────────────────

class NeutralSentimentAnalyzer:
    """
    Mock analyzer that assigns neutral sentiment to everything.
    Use this when no real sentiment analyzer is available.
    """

    def analyze(self, text: str) -> SentimentResult:
        words = text.strip().split()
        tokens = [
            SentimentToken(
                word=w.strip(".,!?;:\"'"),
                sentiment_score=0.0,
                sentiment_label="neutral",
            )
            for w in words if w.strip(".,!?;:'\"")
        ]
        return SentimentResult(
            tokens=tokens,
            sentence_score=0.0,
            sentence_label="neutral",
            source_text=text,
        )


class SimpleSentimentAnalyzer:
    """
    Simple keyword-based sentiment analyzer for development/testing.
    NOT for production — just maps known words to sentiment values.
    """

    POSITIVE_WORDS = {
        "hello": 0.7, "hi": 0.6, "good": 0.7, "great": 0.9,
        "thank": 0.8, "thanks": 0.8, "please": 0.5, "love": 0.9,
        "happy": 0.9, "wonderful": 0.95, "nice": 0.6, "welcome": 0.7,
        "yes": 0.5, "beautiful": 0.8, "friend": 0.7, "help": 0.5,
    }

    NEGATIVE_WORDS = {
        "sorry": -0.5, "no": -0.3, "bad": -0.7, "sad": -0.8,
        "angry": -0.8, "hate": -0.9, "pain": -0.7, "wrong": -0.6,
        "hurt": -0.7, "sick": -0.6, "tired": -0.4, "afraid": -0.6,
        "danger": -0.7, "problem": -0.5, "stop": -0.4,
    }

    QUESTION_WORDS = {"what", "where", "when", "who", "why", "how", "which"}

    def analyze(self, text: str) -> SentimentResult:
        words = text.lower().strip().split()
        tokens = []
        total_score = 0.0
        is_question = text.strip().endswith("?")

        for w in words:
            clean = w.strip(".,!?;:\"'")
            if not clean:
                continue

            score = 0.0
            label = "neutral"

            if clean in self.POSITIVE_WORDS:
                score = self.POSITIVE_WORDS[clean]
                label = "positive" if score < 0.7 else "very_positive"
            elif clean in self.NEGATIVE_WORDS:
                score = self.NEGATIVE_WORDS[clean]
                label = "negative" if score > -0.7 else "very_negative"
            elif clean in self.QUESTION_WORDS:
                label = "question"

            token = SentimentToken(
                word=clean,
                sentiment_score=score,
                sentiment_label=label,
            )
            tokens.append(token)
            total_score += score

        avg_score = total_score / len(tokens) if tokens else 0.0
        sentence_label = "question" if is_question else (
            "positive" if avg_score > 0.3 else
            "negative" if avg_score < -0.3 else
            "neutral"
        )

        return SentimentResult(
            tokens=tokens,
            sentence_score=avg_score,
            sentence_label=sentence_label,
            is_question=is_question,
            source_text=text,
        )


# ──────────────────────────────────────────────────────────────
# Adapter Factory
# ──────────────────────────────────────────────────────────────

def create_sentiment_adapter(
    backend: str = "lexicon"
) -> SentimentAnalyzerProtocol:
    """
    Factory function to create the appropriate sentiment analyzer.

    Args:
        backend: Which analyzer backend to use.
            - "lexicon"  — Production lexicon-based analyzer with 500+ words,
                           negation handling, intensifiers, phrase matching.
                           (DEFAULT)
            - "auto"     — Automatically picks the best available backend.
                           Uses lexicon + NLP enrichment if spaCy/NLTK
                           are installed, otherwise lexicon-only.
            - "simple"   — Legacy keyword-based analyzer (dev/testing).
            - "neutral"  — All-neutral mock (dev/testing).

    Returns:
        An object conforming to SentimentAnalyzerProtocol.
    """
    if backend == "neutral":
        return NeutralSentimentAnalyzer()
    elif backend == "simple":
        return SimpleSentimentAnalyzer()
    elif backend == "lexicon":
        from pipeline.sentiment_engine import LexiconSentimentAnalyzer
        return LexiconSentimentAnalyzer(enable_nlp=False)
    elif backend == "auto":
        from pipeline.sentiment_engine import AutoSentimentAnalyzer
        return AutoSentimentAnalyzer()
    else:
        raise ValueError(
            f"Unknown sentiment backend: '{backend}'. "
            f"Available: 'lexicon', 'auto', 'simple', 'neutral'."
        )


def tokens_from_dict_list(data: List[Dict]) -> List[SentimentToken]:
    """
    Convert a list of dictionaries to SentimentToken objects.
    Useful for parsing JSON input from the API.

    Accepts flexible key names for forward compatibility:
        - "word" or "text" or "token"
        - "sentiment" or "sentiment_score" or "score"
        - "label" or "sentiment_label"
    """
    tokens = []
    for item in data:
        word = item.get("word") or item.get("text") or item.get("token", "")
        score = item.get("sentiment_score") or item.get("sentiment") or item.get("score", 0.0)
        label = item.get("sentiment_label") or item.get("label", "neutral")

        tokens.append(SentimentToken(
            word=str(word),
            sentiment_score=float(score),
            sentiment_label=str(label),
            confidence=float(item.get("confidence", 1.0)),
            pos_tag=str(item.get("pos_tag", "")),
            is_negated=bool(item.get("is_negated", False)),
            emphasis=float(item.get("emphasis", 0.0)),
            entity_type=str(item.get("entity_type", "")),
            metadata=item.get("metadata", {}),
        ))

    return tokens
