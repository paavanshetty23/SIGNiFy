"""
Regression tests for render lookup normalization and fallback behavior.
"""

import os
import sys
import unittest

_models_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _models_root not in sys.path:
    sys.path.insert(0, _models_root)

from pipeline.render_pipeline import _normalize_tokens_for_render
from pipeline.sentiment_adapter import create_sentiment_adapter
from signs import get_registry
from signs.sign_library import SignDefinition, SignFrame, SignRegistry


class TestRenderLookupNormalization(unittest.TestCase):
    def setUp(self):
        self.registry = get_registry()

    def _tokens_from_text(self, text: str):
        adapter = create_sentiment_adapter("lexicon")
        result = adapter.analyze(text)
        words = []
        for tok in result.tokens:
            for sub in tok.word.split():
                words.append(
                    {
                        "word": sub,
                        "sentiment_score": tok.score,
                        "sentiment_label": tok.label,
                        "emphasis": tok.emphasis,
                        "confidence": tok.confidence,
                        "is_negated": tok.is_negated,
                        "entity_type": tok.entity_type,
                        "pos_tag": tok.pos_tag,
                    }
                )
        return words

    def test_made_lemma_normalizes_to_make(self):
        normalized = _normalize_tokens_for_render([{"word": "made"}])
        self.assertEqual(len(normalized), 1)
        self.assertEqual(normalized[0]["lemma"], "make")

    def test_stopword_filtering(self):
        normalized = _normalize_tokens_for_render(
            [{"word": "the"}, {"word": "president"}, {"word": "a"}]
        )
        self.assertEqual([t["word"] for t in normalized], ["president"])

    def test_exact_sentence_regression_has_high_coverage(self):
        text = "the usa president Trump made a bold statement"
        normalized = _normalize_tokens_for_render(self._tokens_from_text(text))

        found = []
        missing = []
        for token in normalized:
            sign_def, _, _ = self.registry.lookup_candidates(
                [token["word"], token.get("lemma", "")],
                language="isl",
                fallback_languages=["asl", "bsl"],
            )
            if sign_def:
                found.append(token["word"])
            else:
                missing.append(token["word"])

        # Required words should resolve in ISL after expansion.
        self.assertIn("usa", found)
        self.assertIn("president", found)
        self.assertIn("made", found)
        self.assertIn("bold", found)
        self.assertIn("statement", found)

        # Proper noun remains available for fingerspelling fallback.
        self.assertIn("trump", missing)

    def test_lookup_candidates_resolve_lemma_and_fallback_language(self):
        reg = SignRegistry()
        reg.register(
            SignDefinition(
                word="make",
                language="asl",
                frames=[SignFrame(time=0.0), SignFrame(time=1.0)],
            )
        )

        sign_def, matched_word, matched_language = reg.lookup_candidates(
            ["made", "make"], language="isl", fallback_languages=["asl"]
        )
        self.assertIsNotNone(sign_def)
        self.assertEqual(matched_word, "make")
        self.assertEqual(matched_language, "asl")


if __name__ == "__main__":
    unittest.main()
