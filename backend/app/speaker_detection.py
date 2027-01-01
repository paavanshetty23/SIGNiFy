"""Offline diarization and conservative alignment to transcription timecodes."""
import argparse
import asyncio
import json
import logging
import math
import os
from pathlib import Path
import re
import sys
import wave

logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]
SEGMENTATION = 'sherpa-onnx-pyannote-segmentation-3-0/model.onnx'
EMBEDDING = 'wespeaker_en_voxceleb_CAM++.onnx'
WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.UNICODE)
SENTENCE_BOUNDARY = re.compile(r'[.!?]')


def _speaker_for(start, end, turns):
    duration = end - start
    if duration <= 0:
        return None
    overlaps = {}
    for turn in turns:
        overlap = max(0, min(end, turn['end']) - max(start, turn['start']))
        overlaps[turn['speaker']] = overlaps.get(turn['speaker'], 0) + overlap
    ranked = sorted(overlaps.items(), key=lambda item: item[1], reverse=True)
    if not ranked:
        return None
    speaker, coverage = ranked[0]
    rival = ranked[1][1] if len(ranked) > 1 else 0
    return speaker if coverage >= duration * .55 and coverage - rival >= duration * .25 else None


def _normalized(text):
    return [match.group().casefold().replace('’', "'") for match in WORD.finditer(text)]


def _timed_words(segments, words):
    flat = [(token, word.get('start'), word.get('end')) for word in words
            for token in _normalized(word.get('word', ''))]
    expected = [value for segment in segments for value in _normalized(segment['text'])]
    return flat if expected == [value for value, _, _ in flat] else []


def short_utterances(segments, words):
    """Find short, punctuated utterances using word times, independent of wording."""
    timed = _timed_words(segments, words)
    if not timed:
        return []
    text = ' '.join(segment['text'] for segment in segments)
    position, windows = 0, []
    for utterance in SENTENCE_BOUNDARY.split(text)[:-1]:
        count = len(_normalized(utterance))
        first, position = position, position + count
        if not 1 <= count <= 5:
            continue
        start, end = timed[first][1], timed[position-1][2]
        if (isinstance(start, (int, float)) and isinstance(end, (int, float))
                and math.isfinite(start) and math.isfinite(end) and 0 <= start and .30 <= end-start <= 1.25):
            windows.append((start, end))
    return windows


def attach_speakers(segments, words, turns):
    """Split at timed word boundaries, retaining every original transcript token."""
    flat = _timed_words(segments, words)
    output, position = [], 0
    for segment in segments:
        if segment.get('speaker'):
            output.append(segment)
            position += len(_normalized(segment['text']))
            continue
        text = segment['text']
        matches = list(WORD.finditer(text))
        timed = flat[position:position+len(matches)]
        position += len(matches)
        valid = timed and all(
            isinstance(a, (float, int)) and isinstance(b, (float, int))
            and math.isfinite(a) and math.isfinite(b) and b >= a
            for _, a, b in timed
        ) and any(a < b for _, a, b in timed)
        if not valid:
            speaker = _speaker_for(segment['start'], segment['end'], turns)
            # A coarse segment can mix speakers even if one predominates.
            mixed = len({turn['speaker'] for turn in turns
                         if min(segment['end'], turn['end'])-max(segment['start'], turn['start']) > .15}) > 1
            output.append(dict(segment, speaker=None if mixed else speaker))
            continue
        labels = [_speaker_for(a, b, turns) for _, a, b in timed]
        # Some recognizers emit a zero-width token immediately before a timed
        # word. Keep the other word clocks and place that token with its neighbor.
        next_timed = max(i for i, (_, a, b) in enumerate(timed) if a < b)
        for i in range(len(timed)-1, -1, -1):
            _, a, b = timed[i]
            if a < b:
                next_timed = i
            else:
                labels[i] = labels[next_timed]
        splits = [0] + [i for i in range(1, len(labels)) if labels[i] != labels[i-1]] + [len(labels)]
        output_start = len(output)
        for lo, hi in zip(splits, splits[1:]):
            left = matches[lo].start() if lo else 0
            right = matches[hi].start() if hi < len(matches) else len(text)
            start = max(segment['start'], timed[lo][1]) if lo else segment['start']
            end = min(segment['end'], timed[hi-1][2]) if hi < len(matches) else segment['end']
            # Overlapping ASR word intervals cannot form two planner ranges.
            if hi < len(matches):
                end = min(end, timed[hi][1])
            if end <= start or (lo and start < output[-1]['end']):
                del output[output_start:]
                output.append(dict(segment, speaker=None))
                break
            word_times = [(max(start, a), min(end, b)) for _, a, b in timed[lo:hi]]
            fragment = dict(segment, text=text[left:right], start=start, end=end, speaker=labels[lo])
            if all(a <= b for a, b in word_times):
                fragment['word_times'] = word_times
            output.append(fragment)
    return output


async def detect_speakers(audio_path, utterances=()):
    model_dir = Path(os.getenv('SPEAKER_MODEL_DIR', str(ROOT / 'data/speaker-models')))
    if not all((model_dir / model).is_file() for model in (SEGMENTATION, EMBEDDING)):
        return {'status': 'unavailable', 'turns': []}
    local_python = ROOT / '.tools/motion-env/Scripts/python.exe'
    python = os.getenv('SPEAKER_PYTHON') or (str(local_python) if local_python.is_file() else sys.executable)
    try:
        process = await asyncio.create_subprocess_exec(
            python, str(Path(__file__).resolve()), str(audio_path), str(model_dir), '--refine',
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(json.dumps(utterances).encode()), timeout=180)
        except (asyncio.TimeoutError, asyncio.CancelledError):
            if process.returncode is None:
                process.kill()
            await process.communicate()
            raise
        if process.returncode != 0:
            logger.warning('Local speaker detection failed: %s', stderr.decode(errors='replace')[-800:])
            return {'status': 'unavailable', 'turns': []}
        turns = json.loads(stdout)
        return {'status': 'detected' if turns else 'no_speech', 'turns': turns}
    except (OSError, ValueError, asyncio.TimeoutError) as error:
        logger.warning('Local speaker detection unavailable: %s', error)
        return {'status': 'unavailable', 'turns': []}


def _brief_switches(turns, windows, embed, similarity):
    """Recheck isolated short utterances embedded inside a longer labeled turn."""
    candidates = [(a, b, active[0]) for a, b in windows
                  if len(active := [t for t in turns if t['start'] < b and t['end'] > a]) == 1
                  and active[0]['start'] < a and b < active[0]['end']]
    if not candidates:
        return turns
    anchors = {}
    for turn in sorted(turns, key=lambda t: t['end']-t['start'], reverse=True):
        vectors = anchors.setdefault(turn['speaker'], [])
        if len(vectors) >= 18:
            continue
        a = turn['start'] + .25
        while a+2.25 <= turn['end'] and len(vectors) < 18:
            if not any(t['speaker'] != turn['speaker'] and t['start'] < a+2 and t['end'] > a for t in turns):
                vector = embed(a, a+2)
                if vector is not None:
                    vectors.append(vector)
            a += 2
    anchors = {speaker: values for speaker, values in anchors.items() if len(values) >= 2}
    if len(anchors) < 2:
        return turns
    anchors = {speaker: sum(values)/len(values) for speaker, values in anchors.items()}

    def match(start, end):
        vector = embed(start, end)
        if vector is None:
            return None, 0, 0
        scores = sorted(((similarity(vector, anchor), speaker) for speaker, anchor in anchors.items()), reverse=True)
        (score, speaker), (runner_up, _) = scores[:2]
        return speaker, score, score-runner_up

    result = list(turns)
    for a, b, original in candidates:
        assigned = original['speaker']
        if assigned not in anchors:
            continue
        speaker, score, margin = match(a, b)
        if speaker == assigned and score >= .40:
            continue
        if speaker in {None, assigned} or score < .45 or margin < .20:
            # ASR boundaries can drift by a fraction of a second. Require
            # corroboration from two neighboring crops before changing a label.
            alternate = None
            for shift in (-.4, -.3, -.2, .2, .3, .4, .5):
                if not (original['start'] <= a+shift and b+shift <= original['end']):
                    continue
                candidate, confidence, lead = match(a+shift, b+shift)
                if candidate not in {None, assigned} and confidence >= .38 and lead >= .20:
                    if candidate == speaker and score >= .38 and margin >= .20 and abs(shift) <= .2 and confidence >= .45:
                        break
                    if alternate and candidate == alternate[0] and abs(shift-alternate[1]) <= .11:
                        if max(confidence, alternate[2]) >= .45:
                            speaker = candidate
                            break
                    alternate = (candidate, shift, confidence)
            else:
                continue
        for index, turn in enumerate(result):
            if turn['speaker'] == assigned and turn['start'] < a and b < turn['end']:
                result[index:index+1] = [dict(turn, end=a), {'start': a, 'end': b, 'speaker': speaker}, dict(turn, start=b)]
                break
    return sorted(result, key=lambda turn: turn['start'])


def uncovered_overlaps(turns, segments):
    """Expose detected overlap whose shorter voice has no transcript attribution."""
    events, active = [], []
    for turn in sorted(turns, key=lambda t: t['start']):
        active = [other for other in active if other['end'] > turn['start']]
        for other in active:
            short, long = sorted((turn, other), key=lambda t: t['end']-t['start'])
            start, end = max(short['start'], long['start']), min(short['end'], long['end'])
            if short['speaker'] == long['speaker'] or end-start < .25:
                continue
            aligned = any(s.get('speaker') == short['speaker']
                          and min(end, s['end'])-max(start, s['start']) >= .15 for s in segments)
            if not aligned:
                events.append({'start': start, 'end': end, 'speaker': short['speaker'], 'overlaps': long['speaker']})
        active.append(turn)
    return sorted(events, key=lambda event: event['start'])


def infer(audio_path, model_dir, utterances=()):
    import numpy as np
    import sherpa_onnx

    config = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(
                model=str(model_dir / SEGMENTATION), window_shift_ratio=.1,
            ),
            num_threads=2,
        ),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(model_dir / EMBEDDING), num_threads=2),
        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=-1, threshold=.65),
        min_duration_on=.3,
        min_duration_off=.3,
    )
    if not config.validate():
        raise ValueError('Invalid speaker segmentation or embedding model configuration')
    model = sherpa_onnx.OfflineSpeakerDiarization(config)
    with wave.open(str(audio_path), 'rb') as audio:
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, model.sample_rate):
            raise ValueError('Expected mono PCM16 audio at the diarizer sample rate')
        samples = np.frombuffer(audio.readframes(audio.getnframes()), dtype='<i2').astype(np.float32) / 32768
    labels, turns = {}, []
    for span in model.process(samples).sort_by_start_time():
        if not math.isfinite(span.start) or not math.isfinite(span.end) or span.end <= span.start:
            continue
        speaker = labels.setdefault(span.speaker, f'Speaker {len(labels)+1}')
        turns.append({'start': max(0, span.start), 'end': span.end, 'speaker': speaker})
    if not utterances:
        return turns
    extractor = sherpa_onnx.SpeakerEmbeddingExtractor(config.embedding)

    def embed(start, end):
        stream = extractor.create_stream()
        stream.accept_waveform(model.sample_rate, samples[round(start*model.sample_rate):round(end*model.sample_rate)])
        stream.input_finished()
        if extractor.is_ready(stream):
            vector = np.asarray(extractor.compute(stream))
            norm = np.linalg.norm(vector)
            if norm > 0:
                return vector/norm
        return None

    return _brief_switches(turns, utterances, embed, lambda vector, mean: vector @ mean / max(np.linalg.norm(mean), 1e-8))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('audio_path', type=Path)
    parser.add_argument('model_dir', type=Path)
    parser.add_argument('--refine', action='store_true')
    args = parser.parse_args()
    print(json.dumps(infer(args.audio_path, args.model_dir, json.load(sys.stdin) if args.refine else ())))
