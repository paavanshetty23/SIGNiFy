import unittest

from backend.app.speaker_detection import _brief_switches, attach_speakers, short_utterances, uncovered_overlaps
from backend.app.blender_service import BlenderService


class SpeakerAlignmentTests(unittest.TestCase):
    def test_short_utterance_uses_transcript_punctuation_and_word_clock(self):
        segments = [{'start': 0, 'end': 4, 'text': 'Nice to meet you. Thank you. I am here.'}]
        intervals = [(0,.2),(.2,.3),(.3,.6),(.6,1.4),(2,2.3),(2.3,2.6),(3,3.2),(3.2,3.4),(3.4,3.8)]
        words = [{'word': word.strip('.'), 'start': start, 'end': end}
                 for word, (start, end) in zip(segments[0]['text'].split(), intervals)]
        self.assertEqual(short_utterances(segments, words), [(2, 2.6), (3, 3.8)])

    def test_zero_width_recognition_token_keeps_other_speaker_boundaries(self):
        text = 'Hello. Thank you. I go.'
        intervals = [(0,.6),(1,1.3),(1.3,1.6),(2,2),(2,2.4)]
        words = [{'word': word, 'start': start, 'end': end}
                 for word, (start, end) in zip(text.split(), intervals)]
        segments = [{'start': 0, 'end': 2.4, 'text': text}]
        turns = [{'speaker': 'A', 'start': 0, 'end': 1}, {'speaker': 'B', 'start': 1, 'end': 1.6},
                 {'speaker': 'A', 'start': 1.6, 'end': 2.4}]
        aligned = attach_speakers(segments, words, turns)
        plan = BlenderService().plan_text(text, aligned)
        self.assertEqual([(c['speaker'], c['source_start']) for c in plan['clauses']], [('A',0), ('B',1), ('A',2)])

    def test_brief_voice_switch_splits_the_host_turn_without_filling_overlap(self):
        turns = [{'speaker': 'A', 'start': 0, 'end': 8}, {'speaker': 'B', 'start': 9, 'end': 16},
                 {'speaker': 'B', 'start': 6, 'end': 6.8}]

        def embed(start, end):
            return .9 if start >= 9 or (start,end) == (3,3.6) else .1

        result = _brief_switches(turns, [(3,3.6), (6.1,6.6)], embed,
                                 lambda a, b: 1-abs(a-b))
        self.assertIn({'speaker': 'B', 'start': 3, 'end': 3.6}, result)
        self.assertIn({'speaker': 'A', 'start': 3.6, 'end': 8}, result)
        self.assertEqual(uncovered_overlaps(result, []), [
            {'speaker': 'B', 'overlaps': 'A', 'start': 6, 'end': 6.8},
        ])
        self.assertEqual(uncovered_overlaps(result, [{'speaker': 'B', 'start': 6.2, 'end': 6.6}]), [])

    def test_nearby_audio_can_confirm_a_short_misaligned_reply(self):
        turns = [{'speaker': 'A', 'start': 0, 'end': 8}, {'speaker': 'B', 'start': 9, 'end': 16}]

        def embed(start, end):
            if end-start >= 1.9:
                return 1 if start >= 9 else 0
            return {3: .42, 3.2: .50}.get(round(start, 2), 0)

        def score(vector, anchor):
            return vector if anchor else .1

        result = _brief_switches(turns, [(3, 3.6)], embed, score)
        self.assertIn({'speaker': 'B', 'start': 3, 'end': 3.6}, result)

    def test_one_asr_segment_splits_at_a_timed_speaker_change(self):
        text = 'Hello. You go home.'
        segments = [{'start': 0, 'end': 4, 'text': text}]
        words = [
            {'word': word, 'start': i, 'end': i+.6}
            for i, word in enumerate(['Hello.', 'You', 'go', 'home.'])
        ]
        turns = [{'speaker': 'Speaker 1', 'start': 0, 'end': .8},
                 {'speaker': 'Speaker 2', 'start': 1, 'end': 4}]
        aligned = attach_speakers(segments, words, turns)
        self.assertEqual(''.join(segment['text'] for segment in aligned), text)
        self.assertEqual([segment['speaker'] for segment in aligned], ['Speaker 1', 'Speaker 2'])
        plan = BlenderService().plan_text(text, aligned)
        self.assertEqual(plan['clauses'][1]['source_start'], 1)
        self.assertEqual(plan['discourse']['relations'][0]['kind'], 'speaker_change')
        self.assertFalse(plan['can_render'])

    def test_overlap_is_unassigned_and_inferred_change_survives_the_gap(self):
        text = 'Hello. Yes. You go home.'
        segments = [{'start': 0, 'end': 5, 'text': text}]
        words = [{'word': word, 'start': i, 'end': i+.5}
                 for i, word in enumerate(text.split())]
        turns = [{'speaker': 'Speaker 1', 'start': 0, 'end': 1.6},
                 {'speaker': 'Speaker 2', 'start': 1, 'end': 5}]
        aligned = attach_speakers(segments, words, turns)
        self.assertEqual([segment['speaker'] for segment in aligned], ['Speaker 1', None, 'Speaker 2'])
        plan = BlenderService().plan_text(text, aligned)
        self.assertEqual(plan['discourse']['relations'][0]['kind'], 'speaker_change')
        self.assertFalse(plan['can_render'])

    def test_missing_word_times_do_not_guess_a_boundary(self):
        segments = [{'start': 0, 'end': 4, 'text': 'That is good.'}]
        turns = [{'speaker': 'Speaker 1', 'start': 0, 'end': 2},
                 {'speaker': 'Speaker 2', 'start': 2, 'end': 4}]
        self.assertEqual(attach_speakers(segments, [], turns), [dict(segments[0], speaker=None)])
        self.assertEqual(segments[0].get('speaker'), None)

    def test_clauses_and_reference_evidence_use_word_timestamps(self):
        text = 'A girl is happy. She drinks water.'
        segments = [{'start': 0, 'end': 8, 'text': text}]
        intervals = [(0, .1), (.1, .5), (.5, .8), (.8, 1.3), (5, 5.2), (5.2, 5.5), (5.5, 7.9)]
        words = [{'word': word, 'start': start, 'end': end}
                 for word, (start, end) in zip(text.split(), intervals)]
        aligned = attach_speakers(segments, words, [{'speaker': 'Speaker 1', 'start': 0, 'end': 8}])
        plan = BlenderService().plan_text(text, aligned)
        self.assertEqual([(c['source_start'], c['source_end']) for c in plan['clauses']], [(0, 1.3), (5, 7.9)])
        she = plan['discourse']['context']['references'][0]
        self.assertEqual(she['mention']['source_start'], 5)
        self.assertEqual(she['candidates'][0]['source_end'], .5)
