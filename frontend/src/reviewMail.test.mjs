import test from 'node:test';
import assert from 'node:assert/strict';
import { mailLink, reviewText } from './reviewMail.mjs';

const reviews = { sorry: { decision: 'fix', note: 'Thumb & chin\nshould touch?' }, 'thank you': { decision: 'approve', note: '' } };

test('answers become readable lines', () => {
  assert.equal(reviewText(reviews, ' Asha ', true), 'Reviewer: Asha\nFluent ISL signer: yes\n\n- sorry: Needs fixing | Thumb & chin should touch?\n- thank you: Approved');
});

test('the links open a filled-in email', () => {
  const gmail = new URL(mailLink('gmail', reviews, 'Asha', true).href);
  assert.equal(gmail.searchParams.get('su'), 'Signify ISL review: 2 signs by Asha');
  assert.equal(gmail.searchParams.get('body'), reviewText(reviews, 'Asha', true));
  const mail = new URL(mailLink('mail', reviews, 'Asha', true).href);
  assert.match(mail.pathname, /^[^@]+@gmail\.com$/);
  assert.equal(mail.searchParams.get('body').replace(/\r/g, ''), reviewText(reviews, 'Asha', true));
});

test('long reviews ask for the file instead of losing answers', () => {
  const many = Object.fromEntries(Array.from({ length: 200 }, (_, i) => [`word${i}`, { decision: 'fix', note: 'x'.repeat(60) }]));
  for (const app of ['mail', 'gmail']) {
    const { href, complete } = mailLink(app, many, '', false);
    assert.equal(complete, false);
    assert.ok(href.length < 1000 && href.includes('attached'));
  }
});
