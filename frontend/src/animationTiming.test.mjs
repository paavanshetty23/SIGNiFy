import { test } from 'node:test';
import assert from 'node:assert/strict';
import { animationTimeAt, faceCueAt } from './animationTiming.mjs';

const timeline = [
  { source_start: 1, source_end: 3, start_frame: 1, end_frame: 31 },
  { source_start: 4, source_end: 5, start_frame: 31, end_frame: 91 },
];
test('face and head cues ease in and release at the scoped video boundary', () => {
  const cues = [{
    source_start: 2, source_end: 6,
    curve: [[0, 0, 0], [0.25, 0.4, 0.08], [0.75, 0.4, -0.04], [1, 0, 0]],
  }];
  assert.equal(faceCueAt(1, cues), undefined);
  assert.deepEqual(faceCueAt(2, cues), { brow: 0, pitch: 0 });
  assert.deepEqual(faceCueAt(2.5, cues), { brow: 0.2, pitch: 0.04 });
  assert.deepEqual(faceCueAt(5, cues), { brow: 0.4, pitch: -0.04 });
  assert.equal(faceCueAt(6, cues), undefined);
  assert.deepEqual(faceCueAt(3, cues), { brow: 0.4, pitch: 0.08 });
});
test('maps the media clock into each animation interval', () => {
  assert.equal(animationTimeAt(2, timeline), 16 / 30);
  assert.equal(animationTimeAt(4.5, timeline), 61 / 30);
});
test('holds before speech, during gaps, and after the last word', () => {
  assert.equal(animationTimeAt(0, timeline), 0);
  assert.equal(animationTimeAt(3.5, timeline), 31 / 30);
  assert.equal(animationTimeAt(20, timeline), 91 / 30);
});
test('seeking backwards recalculates without accumulating playback drift', () => {
  assert.equal(animationTimeAt(5, timeline), 91 / 30);
  assert.equal(animationTimeAt(1, timeline), 1 / 30);
  assert.equal(animationTimeAt(2, timeline), 16 / 30);
});

test('reordered grammar output follows clause scheduling rather than original token provenance', () => {
  const reordered = [
    { word: 'home', source_start: 0, source_end: 2, start_frame: 1, end_frame: 61, source_spans: [{ source_start: 4, source_end: 6 }] },
    { word: 'go', source_start: 2, source_end: 4, start_frame: 61, end_frame: 121, source_spans: [{ source_start: 2, source_end: 4 }] },
  ];
  assert.ok(Math.abs(animationTimeAt(1, reordered) - 31 / 30) < 1e-12);
  assert.ok(Math.abs(animationTimeAt(3, reordered) - 91 / 30) < 1e-12);
  assert.equal(animationTimeAt(0, reordered), 1 / 30);
});
