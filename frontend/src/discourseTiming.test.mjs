import test from 'node:test';
import assert from 'node:assert/strict';
import { clauseAtMediaTime } from './discourseTiming.mjs';

test('context follows the current clause across forward and backward seeks and silence', () => {
  const clauses = [
    {id: 0, source_start: .5, source_end: 3.2},
    {id: 1, source_start: 4.5, source_end: 7.2},
    {id: 2, source_start: 8.3, source_end: 11},
  ];
  assert.equal(clauseAtMediaTime(clauses, 8.3)?.id, 2);
  assert.equal(clauseAtMediaTime(clauses, 4.5)?.id, 1);
  assert.equal(clauseAtMediaTime(clauses, 4.499999)?.id, 1);
  assert.equal(clauseAtMediaTime(clauses, 3.2), undefined);
  assert.equal(clauseAtMediaTime(clauses, .5)?.id, 0);
  assert.equal(clauseAtMediaTime(clauses, 11), undefined);
});
