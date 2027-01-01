import json
from pathlib import Path
import unittest

import httpx

from backend.app.main import app

FIXTURES = json.loads((Path(__file__).parent / 'fixtures/discourse_context.json').read_text(encoding='utf-8'))


class DiscourseContextTests(unittest.IsolatedAsyncioTestCase):
    async def plan(self, segments):
        text = ' '.join(segment['text'] for segment in segments)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            response = await client.post('/api/plan-isl', json={'text': text, 'segments': segments})
        self.assertEqual(response.status_code, 200)
        plan = response.json()
        references = plan['discourse']['context']['references']
        for reference in references:
            for span in [reference['mention'], *reference['candidates']]:
                clause = plan['clauses'][span['clause_id']]
                self.assertGreaterEqual(span['source_start'], clause['source_start'])
                self.assertLessEqual(span['source_end'], clause['source_end'])
                self.assertEqual(text[span['char_start']:span['char_end']], span['text'])
        return plan, references

    async def test_conversation_tracks_speaker_and_backward_evidence(self):
        plan, refs = await self.plan(FIXTURES['conversation'])
        self.assertEqual([c['speaker'] for c in plan['clauses']], ['Asha', 'Dev', 'Asha'])
        self.assertEqual([c['source_start'] for c in plan['clauses']], [0.5, 4.5, 8.3])
        she, first_person, that = refs
        self.assertEqual((she['status'], she['candidates'][0]['text']), ('proposed', 'Maya'))
        self.assertEqual(first_person['speaker'], 'Asha')
        self.assertEqual(that['status'], 'ambiguous')
        self.assertEqual({c['text'] for c in that['candidates']}, {'She drinks water', 'water'})
        self.assertFalse(plan['can_render'])

    async def test_explanation_keeps_sequence_reason_and_ambiguous_person(self):
        plan, refs = await self.plan(FIXTURES['explanation'])
        self.assertEqual([link['kind'] for link in plan['discourse']['relations']], ['sequence', 'reason'])
        entities = [r for r in refs if r['mention']['text'].lower() == 'she']
        self.assertEqual([r['status'] for r in entities], ['proposed', 'proposed', 'proposed', 'ambiguous'])
        self.assertEqual({c['text'] for c in entities[-1]['candidates']}, {'The woman', 'A girl'})
        demonstratives = [r for r in refs if r['mention']['text'] == 'That']
        self.assertEqual([r['status'] for r in demonstratives], ['proposed', 'proposed'])
        self.assertEqual(demonstratives[-1]['candidates'][0]['text'], 'a book')
        self.assertFalse(plan['can_render'])

    async def test_complementizer_and_unresolved_person(self):
        _, refs = await self.plan([{'start': 0, 'end': 3, 'text': 'You know that she is sad.'}])
        self.assertEqual([r['mention']['text'] for r in refs], ['she'])
        self.assertEqual(refs[0]['status'], 'unresolved')

    async def test_reported_description_survives_an_uncertain_word_inside_a_turn(self):
        plan, refs = await self.plan([
            {'start': 0, 'end': 2, 'speaker': 'Speaker 1', 'text': 'A girl named Maya'},
            {'start': 2, 'end': 2.4, 'text': 'said'},
            {'start': 2.4, 'end': 6, 'speaker': 'Speaker 1', 'text': 'school gave her hope and if you imagine that picture, it helps.'},
        ])
        self.assertEqual(len(plan['clauses']), 1)
        self.assertEqual(plan['clauses'][0]['speaker'], 'Speaker 1')
        self.assertEqual(refs[0]['candidates'][0]['text'], 'A girl named Maya')
        self.assertEqual(refs[1]['candidates'][0]['text'], 'school gave her hope')

    async def test_person_reference_attached_to_the_last_family_mention(self):
        _, refs = await self.plan([
            {'start': 0, 'end': 2, 'speaker': 'Speaker 1', 'text': 'I looked up to my sister,'},
            {'start': 2, 'end': 4, 'speaker': 'Speaker 1', 'text': 'my mother for how hard she worked.'},
        ])
        she = next(r for r in refs if r['mention']['text'] == 'she')
        self.assertEqual(she['status'], 'proposed')
        self.assertEqual([e['text'] for e in she['candidates']], ['my mother'])

    async def test_shared_joke_references_are_visible_after_an_interruption(self):
        _, refs = await self.plan([
            {'start': 0, 'end': 2, 'speaker': 'Speaker 1', 'text': 'You go home.'},
            {'start': 2, 'end': 4, 'speaker': 'Speaker 2', 'text': 'Maybe not that character.'},
            {'start': 4, 'end': 6, 'speaker': 'Speaker 1', 'text': 'I had to throw that in there.'},
        ])
        that = [r for r in refs if r['mention']['text'] == 'that']
        self.assertEqual([r['status'] for r in that], ['unresolved', 'unresolved'])

    async def test_action_demonstrative_does_not_point_to_a_nearby_noun(self):
        _, refs = await self.plan([
            {'start': 0, 'end': 2, 'text': 'I looked up to a teacher.'},
            {'start': 2, 'end': 4, 'text': 'How did you do this?'},
        ])
        this = next(r for r in refs if r['mention']['text'] == 'this')
        self.assertEqual(this['status'], 'unresolved')

    async def test_contracted_demonstrative_can_point_to_a_local_reason(self):
        _, refs = await self.plan([{'start': 0, 'end': 5, 'text': "She helped me learn, so maybe that's a good cue."}])
        that = next(r for r in refs if r['mention']['text'] == "that's")
        self.assertEqual(that['status'], 'proposed')
        self.assertEqual(that['candidates'][0]['text'], 'She helped me learn')

    async def test_isolated_pronoun_motions_do_not_enable_unreviewed_dialogue_pointing(self):
        turns = [
            ('Asha', 'Dev is a man.'), ('Dev', 'Maya is a woman.'),
            ('Asha', 'She drinks water.'), ('Maya', 'He drinks water.'),
            ('Dev', 'We drink water.'), ('Asha', 'They drink water.'),
        ]
        plan, refs = await self.plan([
            {'start': i*2.5, 'end': i*2.5+2, 'speaker': speaker, 'text': text}
            for i, (speaker, text) in enumerate(turns)
        ])
        self.assertEqual([c['speaker'] for c in plan['clauses']], [speaker for speaker, _ in turns])
        self.assertEqual([c['source_start'] for c in plan['clauses']], [0, 2.5, 5, 7.5, 10, 12.5])
        by_word = {r['mention']['text']: r for r in refs}
        self.assertEqual([c['text'] for c in by_word['She']['candidates']], ['Maya'])
        self.assertEqual([c['text'] for c in by_word['He']['candidates']], ['Dev'])
        for clause in plan['clauses'][2:4]:
            self.assertEqual(clause['review_status'], 'candidate')
            self.assertTrue(clause['units'][0]['signing_target'])
        for clause in plan['clauses'][4:]:
            self.assertIn('spatial_reference', {issue['code'] for issue in clause['issues']})
            self.assertIn('speaker_perspective', {issue['code'] for issue in clause['issues']})
        self.assertFalse(plan['can_render'])

    async def test_signing_space_keeps_locations_through_three_speaker_handoffs(self):
        segments = json.loads((Path(__file__).parent / 'fixtures/signing_space.json').read_text())
        plan, _ = await self.plan(segments)
        space = plan['discourse']['signing_space']
        targets = [unit['signing_target'] for unit in space['units']]
        self.assertEqual([unit['word'] for unit in space['units']], ['they', 'he', 'she', 'we', 'they', 'we'])
        self.assertEqual([unit['source_start'] for unit in space['units']], [9, 13, 17, 21, 29, 33])
        self.assertEqual([(t['speaker'], [m['label'] for m in t['members']]) for t in targets], [
            ('Asha', ['Dev', 'Maya']), ('Maya', ['Dev']), ('Dev', ['Maya']),
            ('Maya', ['Dev', 'Maya']), ('Dev', ['Asha', 'Maya']), ('Asha', ['Asha', 'Maya']),
        ])
        self.assertEqual(targets[1]['bearings'], targets[3]['bearings'])
        self.assertEqual(targets[2]['bearings'], targets[5]['bearings'])
        self.assertNotEqual(targets[0]['bearings'], targets[4]['bearings'])
        self.assertEqual([c['id'] for c in plan['clauses'] if c['review_status'] == 'candidate'], [3, 4, 5, 6, 8, 9])
        self.assertEqual([u['word'] for u in plan['clauses'][6]['units']], ['we', 'water', 'drink'])
        self.assertEqual(plan['clauses'][6]['units'][0]['signing_target'], targets[3])
        self.assertFalse(plan['can_render'])

    async def test_ambiguous_and_unattributed_references_have_no_point(self):
        plan, refs = await self.plan([
            {'start': 0, 'end': 2, 'speaker': 'Asha', 'text': 'Dev is a man.'},
            {'start': 2, 'end': 4, 'speaker': 'Asha', 'text': 'Ravi is a man.'},
            {'start': 4, 'end': 6, 'speaker': 'Maya', 'text': 'He drinks water.'},
            {'start': 6, 'end': 8, 'text': 'We go home.'},
        ])
        self.assertEqual(refs[0]['status'], 'ambiguous')
        self.assertEqual(refs[1]['status'], 'unresolved')
        self.assertEqual(plan['discourse']['signing_space']['units'], [])

    async def test_reference_preview_crops_a_long_clause_to_the_pronoun(self):
        plan, _ = await self.plan([
            {'start': 0, 'end': 2, 'speaker': 'Asha', 'text': 'Maya is a woman.'},
            {'start': 2, 'end': 22, 'speaker': 'Dev',
             'text': 'I have been thinking all day and I am glad she drinks water every day.'},
        ])
        unit, = plan['discourse']['signing_space']['units']
        at = unit['signing_target']['mention']['source_start']
        self.assertLess(unit['source_start'], at)
        self.assertGreater(unit['source_end'], at)
        self.assertEqual(unit['source_end']-unit['source_start'], 3)

    async def test_we_with_two_eligible_groups_stays_ambiguous(self):
        plan, refs = await self.plan([
            {'start': 0, 'end': 2, 'speaker': 'Maya', 'text': 'I drink water.'},
            {'start': 2, 'end': 4, 'speaker': 'Dev', 'text': 'I drink water.'},
            {'start': 4, 'end': 6, 'speaker': 'Asha', 'text': 'Maya and I drink water.'},
            {'start': 6, 'end': 8, 'speaker': 'Asha', 'text': 'Dev and I go home.'},
            {'start': 8, 'end': 10, 'speaker': 'Asha', 'text': 'We go home.'},
        ])
        we = next(r for r in refs if r['mention']['text'] == 'We')
        self.assertEqual(we['status'], 'ambiguous')
        self.assertEqual({c['text'] for c in we['candidates']}, {'Maya and I', 'Dev and I'})
        self.assertEqual(plan['discourse']['signing_space']['units'], [])

    async def test_collective_groups_bind_distinct_points_in_supported_sentences(self):
        plan, refs = await self.plan([
            {'start': 0, 'end': 2, 'speaker': 'Speaker 1', 'text': 'I play games with my friends.'},
            {'start': 2, 'end': 4, 'speaker': 'Speaker 1', 'text': 'We drink water.'},
            {'start': 4, 'end': 6, 'speaker': 'Speaker 2', 'text': 'I live nearby.'},
            {'start': 6, 'end': 8, 'speaker': 'Speaker 1', 'text': 'These children live nearby.'},
            {'start': 8, 'end': 10, 'speaker': 'Speaker 1', 'text': 'They eat food.'},
            {'start': 10, 'end': 12, 'speaker': 'Speaker 1', 'text': 'We can play later.'},
        ])
        we, they, invitation = [r for r in refs if r['mention']['text'] in {'We', 'They'}]
        self.assertEqual([m['label'] for m in we['signing_target']['members']], ['Speaker 1', 'my friends'])
        self.assertEqual([m['label'] for m in they['signing_target']['members']], ['These children'])
        self.assertNotEqual(we['signing_target']['bearings'], they['signing_target']['bearings'])
        self.assertEqual(invitation['status'], 'unresolved')
        self.assertEqual(plan['clauses'][1]['review_status'], 'candidate')
        self.assertEqual(plan['clauses'][4]['review_status'], 'candidate')

    async def test_resolved_pronoun_does_not_clear_an_unresolved_object(self):
        plan, _ = await self.plan([
            {'start': 0, 'end': 2, 'speaker': 'Dev', 'text': 'Maya is a woman.'},
            {'start': 2, 'end': 4, 'speaker': 'Asha', 'text': 'She likes him.'},
        ])
        clause = plan['clauses'][1]
        self.assertTrue(clause['units'][0]['signing_target'])
        self.assertEqual(sum(i['code'] == 'spatial_reference' for i in clause['issues']), 1)
        self.assertEqual(clause['review_status'], 'needs_review')

    async def test_structured_panel_clauses_keep_scope_missing_motions_and_distinct_targets(self):
        turns = [
            'The bad thing about these computers that we carry around in our pockets is that they create a disconnect from reality.',
            'I play games with my friends.',
            "When my husband's home and we're playing, we bring food, we all meet at my house and then we go.",
        ]
        plan, refs = await self.plan([
            {'start': i*10, 'end': i*10+9, 'text': text, 'speaker': 'Speaker 3'}
            for i, text in enumerate(turns)
        ])
        topic, _, framed = plan['clauses']
        self.assertEqual([part['relation'] for part in topic['structure']], ['topic', 'relative_clause', 'comment'])
        self.assertEqual([part['relation'] for part in framed['structure']],
                         ['temporal_frame', 'temporal_frame', 'main', 'sequence', 'sequence'])
        self.assertIn('DISCONNECT FROM REALITY', topic['missing_motions'])
        self.assertNotIn('BRING', framed['missing_motions'])
        self.assertNotIn('COMPUTER', topic['missing_motions'])
        self.assertNotIn('PLAY', framed['missing_motions'])
        self.assertEqual(topic['review_status'], 'needs_review')
        self.assertEqual(framed['review_status'], 'needs_review')
        for clause, kind in [(topic, 'topic_boundary'), (framed, 'temporal_boundary')]:
            cue, = clause['nonmanuals']
            self.assertEqual(cue['kind'], kind)
            self.assertLess(cue['source_end'], clause['source_end'])
            scope = set(cue['source_token_ids'])
            for unit in clause['units']:
                self.assertEqual(kind in unit['nonmanuals'], bool(scope.intersection(unit['source_token_ids'])))
        they = next(r for r in refs if r['mention']['text'] == 'they')
        we = next(r for r in refs if r['mention']['text'] == 'we' and r['mention']['source_start'] > 20)
        self.assertEqual(they['signing_target']['members'][0]['label'], 'these computers')
        self.assertEqual([m['label'] for m in we['signing_target']['members']], ['Speaker 3', 'my friends'])
        self.assertNotEqual(they['signing_target']['bearings'], we['signing_target']['bearings'])

    async def test_temporal_preview_keeps_supported_parts_and_skips_missing_actions(self):
        from pipeline.signing_space import select_preview

        plan, _ = await self.plan([
            {'start': 0, 'end': 2, 'speaker': 'Dev', 'text': 'I play games with my friends.'},
            {'start': 2, 'end': 14, 'speaker': 'Dev',
             'text': "When my husband's home and we're playing, we bring food, drop off the kids at school, "
                     "we all meet at my house and then we leave."},
        ])
        scope, units = select_preview(plan)
        self.assertEqual(scope, 'component_preview')
        self.assertFalse(plan['can_render'])
        self.assertIn('DROP OFF', plan['missing_motions'])
        self.assertEqual([u['word'] for u in units],
                         'my husband home we play we food bring we all my home meet we leave'.split())
        self.assertTrue(all('signing_target' in u for u in units if u['word'] == 'we'))
        self.assertTrue(all(a['source_end'] <= b['source_start'] for a, b in zip(units, units[1:])))
        parts = plan['clauses'][1]['structure']
        for unit in units:
            part = parts[unit['component_index']]
            self.assertGreaterEqual(unit['source_start'], part['source_start'])
            self.assertLessEqual(unit['source_end'], part['source_end'])
        self.assertGreater(units[8]['source_start'], units[7]['source_end'])

    async def test_temporal_preview_does_not_guess_unresolved_we(self):
        from pipeline.signing_space import select_preview

        plan, _ = await self.plan([
            {'start': 0, 'end': 8, 'speaker': 'Dev',
             'text': "When my husband's home and we're playing, we bring food."},
        ])
        self.assertEqual(select_preview(plan), ('reference_preview', []))
