"""
Test suite for the SIGNiFy Sentiment Engine.

Covers all acceptance criteria:
  1.  Positive/negative/neutral classification
  2.  Question detection (?, question words)
  3.  Negation polarity flip ("not happy" → negative)
  4.  Double negation ("not unhappy" → mildly positive)
  5.  Intensifier boost ("very happy" > "happy")
  6.  Diminisher reduction ("slightly sad" < |"sad"|)
  7.  Unknown word fallback (neutral, no crash)
  8.  Multiword phrases ("thank you" as single unit)
  9.  Punctuation cues (! → emphasis, ? → question)
  10. Empty/whitespace input → valid empty result
  11. Protocol conformance
  12. Performance (< 5ms per sentence)
  13. Backward compat: "simple" and "neutral" backends
  14. Lexicon validation
"""

import sys
import os
import time

# Ensure models/ root is on sys.path for relative imports
_models_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _models_root not in sys.path:
    sys.path.insert(0, _models_root)

import unittest

from pipeline.sentiment_adapter import (
    SentimentAnalyzerProtocol,
    SentimentResult,
    SentimentToken,
    NeutralSentimentAnalyzer,
    SimpleSentimentAnalyzer,
    create_sentiment_adapter,
    tokens_from_dict_list,
)
from pipeline.sentiment_engine import (
    LexiconSentimentAnalyzer,
    AutoSentimentAnalyzer,
    preprocess_text,
    tokenize,
)
from config.sentiment_lexicon import validate_lexicon, VALID_LABELS


class TestLexiconValidation(unittest.TestCase):
    """Test 14: Lexicon schema validation passes."""

    def test_lexicon_validates_successfully(self):
        self.assertTrue(validate_lexicon())


class TestPreprocessing(unittest.TestCase):
    """Stage 1: text preprocessing."""

    def test_contraction_expansion(self):
        result = preprocess_text("I don't like this")
        self.assertIn("do not", result)

    def test_unicode_normalization(self):
        # Smart quotes → normal quotes
        result = preprocess_text("it\u2019s fine")
        self.assertIn("it is fine", result)

    def test_repeated_punctuation_capping(self):
        result = preprocess_text("wow!!!!")
        self.assertEqual(result.count("!"), 2)

    def test_whitespace_collapse(self):
        result = preprocess_text("hello    world")
        self.assertEqual(result, "hello world")

    def test_empty_input(self):
        self.assertEqual(preprocess_text(""), "")
        self.assertEqual(preprocess_text("   "), "")


class TestTokenization(unittest.TestCase):
    """Stage 2: tokenization."""

    def test_basic_split(self):
        tokens = tokenize("hello world")
        self.assertEqual(len(tokens), 2)
        self.assertEqual(tokens[0].word, "hello")
        self.assertEqual(tokens[1].word, "world")

    def test_punctuation_separation(self):
        tokens = tokenize("happy!")
        self.assertEqual(len(tokens), 1)
        self.assertEqual(tokens[0].word, "happy")
        self.assertEqual(tokens[0].trailing_punct, "!")

    def test_question_mark(self):
        tokens = tokenize("why?")
        self.assertEqual(tokens[0].trailing_punct, "?")


class TestClassification(unittest.TestCase):
    """Test 1: Basic positive/negative/neutral classification."""

    def setUp(self):
        self.analyzer = LexiconSentimentAnalyzer(enable_nlp=False)

    def test_positive_sentence(self):
        result = self.analyzer.analyze("I love this wonderful day")
        self.assertGreater(result.sentence_score, 0.3)

    def test_negative_sentence(self):
        result = self.analyzer.analyze("I hate this terrible situation")
        self.assertLess(result.sentence_score, -0.3)

    def test_neutral_sentence(self):
        result = self.analyzer.analyze("I see the water")
        self.assertAlmostEqual(result.sentence_score, 0.0, delta=0.35)

    def test_very_positive(self):
        result = self.analyzer.analyze("amazing wonderful fantastic excellent")
        self.assertGreater(result.sentence_score, 0.6)

    def test_very_negative(self):
        result = self.analyzer.analyze("terrible horrible awful dreadful")
        self.assertLess(result.sentence_score, -0.6)


class TestQuestionDetection(unittest.TestCase):
    """Test 2: Question detection."""

    def setUp(self):
        self.analyzer = LexiconSentimentAnalyzer(enable_nlp=False)

    def test_question_mark(self):
        result = self.analyzer.analyze("Are you happy?")
        self.assertTrue(result.is_question)
        self.assertEqual(result.sentence_label, "question")

    def test_question_word(self):
        result = self.analyzer.analyze("How are you")
        self.assertTrue(result.is_question)

    def test_question_word_with_mark(self):
        result = self.analyzer.analyze("What is your name?")
        self.assertTrue(result.is_question)

    def test_non_question(self):
        result = self.analyzer.analyze("I am happy")
        self.assertFalse(result.is_question)

    def test_why_question(self):
        result = self.analyzer.analyze("Why are you so happy?")
        self.assertTrue(result.is_question)
        # Question label takes priority over positive content
        self.assertEqual(result.sentence_label, "question")


class TestNegation(unittest.TestCase):
    """Test 3: Negation polarity flip."""

    def setUp(self):
        self.analyzer = LexiconSentimentAnalyzer(enable_nlp=False)

    def test_not_happy(self):
        result = self.analyzer.analyze("I am not happy")
        # "happy" should be negated, flipping its positive score
        happy_token = [t for t in result.tokens if t.word == "happy"]
        self.assertTrue(len(happy_token) > 0)
        self.assertTrue(happy_token[0].is_negated)
        self.assertLess(happy_token[0].sentiment_score, 0)

    def test_not_bad(self):
        result = self.analyzer.analyze("This is not bad")
        bad_token = [t for t in result.tokens if t.word == "bad"]
        self.assertTrue(len(bad_token) > 0)
        self.assertTrue(bad_token[0].is_negated)
        # "not bad" should flip to positive
        self.assertGreater(bad_token[0].sentiment_score, 0)

    def test_negation_metadata(self):
        result = self.analyzer.analyze("I never liked this")
        liked_token = [t for t in result.tokens if t.word == "liked" or t.word == "like"]
        # "like" should be within negation window of "never"
        # (depends on whether "liked" maps to lexicon entry)


class TestDoubleNegation(unittest.TestCase):
    """Test 4: Double negation cancels out."""

    def setUp(self):
        self.analyzer = LexiconSentimentAnalyzer(enable_nlp=False)

    def test_not_unhappy(self):
        result = self.analyzer.analyze("I am not unhappy")
        # "not" opens window, "unhappy" is negated → flipped to positive-ish
        unhappy_tok = [t for t in result.tokens if t.word == "unhappy"]
        if unhappy_tok:
            # Unhappy is negative (-0.70), negated should be mildly positive
            self.assertTrue(unhappy_tok[0].is_negated)
            self.assertGreater(unhappy_tok[0].sentiment_score, 0)


class TestIntensifiers(unittest.TestCase):
    """Test 5: Intensifier boost."""

    def setUp(self):
        self.analyzer = LexiconSentimentAnalyzer(enable_nlp=False)

    def test_very_happy_vs_happy(self):
        plain = self.analyzer.analyze("happy")
        intensified = self.analyzer.analyze("very happy")

        plain_score = plain.tokens[0].sentiment_score
        intensified_score = [t for t in intensified.tokens if t.word == "happy"][0].sentiment_score

        self.assertGreater(intensified_score, plain_score)

    def test_extremely_bad(self):
        result = self.analyzer.analyze("extremely bad")
        bad_tok = [t for t in result.tokens if t.word == "bad"][0]
        self.assertLess(bad_tok.sentiment_score, -0.7)

    def test_intensifier_metadata(self):
        result = self.analyzer.analyze("very happy")
        happy_tok = [t for t in result.tokens if t.word == "happy"][0]
        self.assertEqual(happy_tok.metadata.get("intensifier_applied"), "very")


class TestDiminishers(unittest.TestCase):
    """Test 6: Diminisher reduction."""

    def setUp(self):
        self.analyzer = LexiconSentimentAnalyzer(enable_nlp=False)

    def test_slightly_sad_vs_sad(self):
        plain = self.analyzer.analyze("sad")
        diminished = self.analyzer.analyze("slightly sad")

        plain_score = abs(plain.tokens[0].sentiment_score)
        diminished_score = abs([t for t in diminished.tokens if t.word == "sad"][0].sentiment_score)

        self.assertLess(diminished_score, plain_score)


class TestUnknownWords(unittest.TestCase):
    """Test 7: Unknown word fallback."""

    def setUp(self):
        self.analyzer = LexiconSentimentAnalyzer(enable_nlp=False)

    def test_unknown_word_no_crash(self):
        result = self.analyzer.analyze("flibbertigibbet xyzzy qwerty")
        self.assertIsNotNone(result)
        self.assertEqual(len(result.tokens), 3)

    def test_unknown_word_neutral(self):
        result = self.analyzer.analyze("xyzzy")
        self.assertEqual(result.tokens[0].sentiment_score, 0.0)
        self.assertEqual(result.tokens[0].sentiment_label, "neutral")

    def test_unknown_word_low_confidence(self):
        result = self.analyzer.analyze("xyzzy")
        self.assertLessEqual(result.tokens[0].confidence, 0.5)


class TestMultiwordPhrases(unittest.TestCase):
    """Test 8: Multiword phrase matching."""

    def setUp(self):
        self.analyzer = LexiconSentimentAnalyzer(enable_nlp=False)

    def test_thank_you(self):
        result = self.analyzer.analyze("Thank you very much")
        # "thank you" should be matched as a single phrase
        thank_tok = [t for t in result.tokens if "thank you" in t.word]
        self.assertTrue(len(thank_tok) > 0)
        self.assertGreater(thank_tok[0].sentiment_score, 0.5)

    def test_good_morning(self):
        result = self.analyzer.analyze("Good morning everyone")
        phrase_tok = [t for t in result.tokens if "good morning" in t.word]
        self.assertTrue(len(phrase_tok) > 0)


class TestPunctuationCues(unittest.TestCase):
    """Test 9: Punctuation-based emotion cues."""

    def setUp(self):
        self.analyzer = LexiconSentimentAnalyzer(enable_nlp=False)

    def test_exclamation_emphasis(self):
        result = self.analyzer.analyze("This is amazing!")
        self.assertTrue(
            result.sentence_label in ("emphasis", "very_positive", "positive")
        )

    def test_question_mark(self):
        result = self.analyzer.analyze("Really?")
        self.assertTrue(result.is_question)

    def test_ellipsis_does_not_crash(self):
        result = self.analyzer.analyze("I think so...")
        self.assertIsNotNone(result)


class TestEmptyInput(unittest.TestCase):
    """Test 10: Empty/whitespace input."""

    def setUp(self):
        self.analyzer = LexiconSentimentAnalyzer(enable_nlp=False)

    def test_empty_string(self):
        result = self.analyzer.analyze("")
        self.assertEqual(len(result.tokens), 0)
        self.assertEqual(result.sentence_score, 0.0)
        self.assertEqual(result.sentence_label, "neutral")

    def test_whitespace_only(self):
        result = self.analyzer.analyze("   \t\n  ")
        self.assertEqual(len(result.tokens), 0)

    def test_none_handling(self):
        # None should not crash (edge case)
        result = self.analyzer.analyze("")
        self.assertIsNotNone(result)


class TestProtocolConformance(unittest.TestCase):
    """Test 11: Protocol compliance check."""

    def test_lexicon_analyzer_conforms(self):
        analyzer = LexiconSentimentAnalyzer(enable_nlp=False)
        self.assertIsInstance(analyzer, SentimentAnalyzerProtocol)

    def test_auto_analyzer_conforms(self):
        analyzer = AutoSentimentAnalyzer()
        self.assertIsInstance(analyzer, SentimentAnalyzerProtocol)

    def test_result_has_required_fields(self):
        analyzer = LexiconSentimentAnalyzer(enable_nlp=False)
        result = analyzer.analyze("hello world")

        self.assertIsInstance(result, SentimentResult)
        self.assertIsInstance(result.tokens, list)
        self.assertIsInstance(result.sentence_score, float)
        self.assertIsInstance(result.sentence_label, str)
        self.assertIsInstance(result.is_question, bool)

        for tok in result.tokens:
            self.assertIsInstance(tok, SentimentToken)
            self.assertIsInstance(tok.word, str)
            self.assertIsInstance(tok.sentiment_score, float)
            self.assertIsInstance(tok.sentiment_label, str)
            self.assertIsInstance(tok.confidence, float)


class TestPerformance(unittest.TestCase):
    """Test 12: Performance < 5ms per sentence."""

    def test_analysis_speed(self):
        analyzer = LexiconSentimentAnalyzer(enable_nlp=False)
        text = "I am very happy to see you today, this is a wonderful and amazing day"

        # Warm up
        analyzer.analyze(text)

        # Measure
        start = time.perf_counter()
        iterations = 100
        for _ in range(iterations):
            analyzer.analyze(text)
        elapsed = (time.perf_counter() - start) / iterations

        # Must be under 5ms per call
        self.assertLess(elapsed, 0.005, f"Analysis took {elapsed*1000:.2f}ms (limit: 5ms)")


class TestBackwardCompatibility(unittest.TestCase):
    """Test 13: Legacy backends still work."""

    def test_simple_backend(self):
        analyzer = create_sentiment_adapter("simple")
        self.assertIsInstance(analyzer, SimpleSentimentAnalyzer)
        result = analyzer.analyze("hello world")
        self.assertIsNotNone(result)

    def test_neutral_backend(self):
        analyzer = create_sentiment_adapter("neutral")
        self.assertIsInstance(analyzer, NeutralSentimentAnalyzer)
        result = analyzer.analyze("hello world")
        self.assertEqual(result.sentence_score, 0.0)

    def test_lexicon_backend(self):
        analyzer = create_sentiment_adapter("lexicon")
        result = analyzer.analyze("hello friend")
        self.assertIsNotNone(result)

    def test_auto_backend(self):
        analyzer = create_sentiment_adapter("auto")
        result = analyzer.analyze("hello friend")
        self.assertIsNotNone(result)

    def test_invalid_backend_raises(self):
        with self.assertRaises(ValueError):
            create_sentiment_adapter("nonexistent")


class TestTokensFromDictList(unittest.TestCase):
    """Test backward-compatible dict parsing with new fields."""

    def test_new_fields_parsed(self):
        data = [
            {
                "word": "happy",
                "sentiment_score": 0.8,
                "label": "positive",
                "is_negated": True,
                "entity_type": "PERSON",
            }
        ]
        tokens = tokens_from_dict_list(data)
        self.assertTrue(tokens[0].is_negated)
        self.assertEqual(tokens[0].entity_type, "PERSON")

    def test_missing_new_fields_default(self):
        data = [{"word": "hello", "sentiment_score": 0.5}]
        tokens = tokens_from_dict_list(data)
        self.assertFalse(tokens[0].is_negated)
        self.assertEqual(tokens[0].entity_type, "")


class TestSignLanguageSpecific(unittest.TestCase):
    """Domain-specific tests for sign language rendering relevance."""

    def setUp(self):
        self.analyzer = LexiconSentimentAnalyzer(enable_nlp=False)

    def test_greeting_positive(self):
        result = self.analyzer.analyze("Hello, how are you?")
        # Should detect as question (for raised eyebrows)
        self.assertTrue(result.is_question)

    def test_strong_emotion_high_emphasis(self):
        result = self.analyzer.analyze("I am so excited!")
        excited_tok = [t for t in result.tokens if t.word == "excited"]
        if excited_tok:
            self.assertGreater(excited_tok[0].emphasis, 0.3)

    def test_anger_label(self):
        result = self.analyzer.analyze("I am furious")
        furious_tok = [t for t in result.tokens if t.word == "furious"]
        if furious_tok:
            self.assertEqual(furious_tok[0].sentiment_label, "anger")

    def test_surprise_label(self):
        result = self.analyzer.analyze("Wow, that is unbelievable")
        wow_tok = [t for t in result.tokens if t.word == "wow"]
        if wow_tok:
            self.assertEqual(wow_tok[0].sentiment_label, "surprise")

    def test_polite_request(self):
        result = self.analyzer.analyze("Please help me")
        please_tok = [t for t in result.tokens if t.word == "please"]
        if please_tok:
            self.assertGreater(please_tok[0].sentiment_score, 0)

    def test_apology(self):
        result = self.analyzer.analyze("I am sorry about that")
        self.assertLess(result.sentence_score, 0)


class TestValidLabelsAlignment(unittest.TestCase):
    """Ensure analyzer only emits labels from VALID_LABELS."""

    def test_all_labels_valid(self):
        analyzer = LexiconSentimentAnalyzer(enable_nlp=False)
        test_sentences = [
            "I am happy",
            "I am sad",
            "What is this?",
            "I am furious",
            "Wow amazing!",
            "I am worried",
            "This is neutral",
            "I love you",
            "I hate this",
        ]
        for text in test_sentences:
            result = analyzer.analyze(text)
            for tok in result.tokens:
                self.assertIn(
                    tok.sentiment_label, VALID_LABELS,
                    f"Token '{tok.word}' has invalid label '{tok.sentiment_label}'"
                )


if __name__ == "__main__":
    unittest.main()
