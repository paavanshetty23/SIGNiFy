"""
SIGNiFy Sentiment Analyzer — Interactive Demo

Run from the models/ directory:
    python pipeline/demo_sentiment.py

Or with a custom sentence:
    python pipeline/demo_sentiment.py "I am not happy about this terrible situation!"
"""

import sys
import os

# Ensure models/ root is on sys.path
_models_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _models_root not in sys.path:
    sys.path.insert(0, _models_root)

from pipeline.sentiment_adapter import create_sentiment_adapter


def demo(text: str, backend: str = "lexicon"):
    """Run sentiment analysis on text and print detailed results."""
    print(f"\n{'='*65}")
    print(f"  Input:   \"{text}\"")
    print(f"  Backend: {backend}")
    print(f"{'='*65}")

    analyzer = create_sentiment_adapter(backend)
    result = analyzer.analyze(text)

    # Sentence-level
    print(f"\n  Sentence Score:  {result.sentence_score:+.4f}")
    print(f"  Sentence Label:  {result.sentence_label}")
    print(f"  Is Question:     {result.is_question}")
    print()

    # Token-level table
    header = f"  {'Word':<20} {'Score':>7} {'Label':<16} {'Conf':>5} {'Emph':>5} {'Neg?':<5}"
    print(header)
    print(f"  {'-'*62}")

    for tok in result.tokens:
        neg = "YES" if tok.is_negated else ""
        extra = ""
        if tok.metadata.get("negation_source"):
            extra += f" [neg: {tok.metadata['negation_source']}]"
        if tok.metadata.get("intensifier_applied"):
            extra += f" [int: {tok.metadata['intensifier_applied']}]"

        print(
            f"  {tok.word:<20} {tok.sentiment_score:>+7.3f} "
            f"{tok.sentiment_label:<16} {tok.confidence:>5.2f} "
            f"{tok.emphasis:>5.2f} {neg:<5}{extra}"
        )

    print()


def main():
    # If user passed a sentence as argument, analyze just that
    if len(sys.argv) > 1:
        text = " ".join(sys.argv[1:])
        demo(text)
        return

    # Otherwise, run a batch of demo sentences
    test_sentences = [
        "Hello, how are you?",
        "I love this wonderful day!",
        "I am not happy about this terrible situation.",
        "Thank you very much for your help!",
        "Why are you so sad?",
        "This is extremely important and urgent.",
        "I never liked this boring movie.",
        "Wow, that is absolutely amazing!",
        "I am slightly worried about the test.",
        "Good morning everyone, welcome to the class.",
        "She is not angry, she is just tired.",
        "What is your name?",
    ]

    print("\n" + "="*65)
    print("  SIGNiFy Sentiment Analyzer — Demo")
    print("="*65)

    for text in test_sentences:
        demo(text)

    # Show available backends
    print("\n" + "="*65)
    print("  Available Backends:")
    print("  - lexicon  (production, 500+ words, default)")
    print("  - auto     (lexicon + NLP enrichment if available)")
    print("  - simple   (legacy keyword-based)")
    print("  - neutral  (all-neutral mock)")
    print("="*65)

    print("\n  Usage:")
    print('    python pipeline/demo_sentiment.py "Your sentence here"')
    print()


if __name__ == "__main__":
    main()
