// Turns a visitor's answers into an email to the Signify team. tools/import_reviews.py reads the same text back.
export const LABEL = { approve: 'Approved', fix: 'Needs fixing', reject: 'Rejected' };
const TEAM = ['paavanshetty2004', 'gmail.com'].join('@');
// Longer links are cut off by some mail apps and by Gmail.
const LIMITS = { mail: 1900, gmail: 7000 };

export function reviewText(reviews, reviewer, signer) {
  const lines = Object.entries(reviews).map(([word, { decision, note }]) => {
    const clean = (note || '').replace(/\s+/g, ' ').trim();
    return `- ${word}: ${LABEL[decision]}${clean ? ` | ${clean}` : ''}`;
  });
  return [`Reviewer: ${reviewer.trim() || 'not given'}`, `Fluent ISL signer: ${signer ? 'yes' : 'no'}`, '', ...lines].join('\n');
}

/** The link that opens a filled-in email. complete is false when the answers are too long and must be attached. */
export function mailLink(app, reviews, reviewer, signer) {
  const count = Object.keys(reviews).length;
  const subject = `Signify ISL review: ${count} ${count === 1 ? 'sign' : 'signs'}${reviewer.trim() ? ` by ${reviewer.trim()}` : ''}`;
  const build = (body) => (app === 'gmail'
    ? `https://mail.google.com/mail/?view=cm&fs=1&to=${encodeURIComponent(TEAM)}&su=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`
    : `mailto:${TEAM}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body.replace(/\n/g, '\r\n'))}`);
  const full = build(reviewText(reviews, reviewer, signer));
  if (full.length <= LIMITS[app]) return { href: full, complete: true };
  return { href: build('My answers are in the file that Signify just downloaded. I have attached it to this email.'), complete: false };
}
