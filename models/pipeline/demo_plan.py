"""Conservative ISL demonstration plan, not a grammatical ISL translator.

Token timings are estimates within Whisper segments. Existing motions require
signer review; this allowlist does not certify their linguistic correctness.
"""
import math
import re

from .reference_catalog import load_catalog

DEMO_VOCABULARY = frozenset(entry["word"] for entry in load_catalog()["entries"])


def _vocabulary():
    """Catalogue words, plus usable motion files when SIGNIFY_MOTION_SOURCE is set."""
    from signs.motion_files import available_words, requested_source
    source = requested_source()
    return DEMO_VOCABULARY | available_words(source) if source else DEMO_VOCABULARY


def build_demo_plan(text, segments):
    if not segments:
        raise ValueError("Timestamped transcription segments are required for synchronized playback.")
    words = []
    vocabulary = _vocabulary()
    previous_end = 0.0
    for segment in segments:
        start, end = float(segment["start"]), float(segment["end"])
        if not math.isfinite(start) or not math.isfinite(end) or start < previous_end or end <= start:
            raise ValueError("Transcription segments must have ordered, finite, positive time ranges.")
        previous_end = end
        tokens = re.findall(r"[^\W_]+(?:['’][^\W_]+)*", segment.get("text", "").lower())
        units = []
        index = 0
        while index < len(tokens):
            if tokens[index:index + 2] == ["thank", "you"]:
                units.append(("thank you", 2))
                index += 2
            else:
                units.append((tokens[index], 1))
                index += 1
        offset = 0
        for word, count in units:
            words.append({
                "word": word,
                "source_start": start + (end - start) * offset / len(tokens),
                "source_end": start + (end - start) * (offset + count) / len(tokens),
                "unsupported": word not in vocabulary,
            })
            offset += count
    if not words:
        raise ValueError("No words found in transcription segments.")
    # Never silently omit transcript material if the provider returns partial segments.
    normalize = lambda value: re.findall(r"[^\W_]+(?:['’][^\W_]+)*", value.lower())
    if normalize(text) != normalize(" ".join(s.get("text", "") for s in segments)):
        raise ValueError("Segment text does not match the transcript; synchronized rendering was skipped.")
    return words
