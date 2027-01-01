import { useState } from 'react';
import { Download, Share2 } from 'lucide-react';
import Button from './Button';
import { savedReviews } from '../staticApi';

const LABEL = { approve: 'Approved', fix: 'Needs fixing', reject: 'Rejected' };

/** On the website, answers stay in the visitor's browser until they send them. */
export default function SendReviews({ signs, reviewer, signer }) {
  const [message, setMessage] = useState('');
  const count = (signs || []).filter((sign) => sign.review).length;
  const makeFile = () => {
    const data = { schema_version: 1, sent_on: new Date().toISOString(), reviewer, signer, signs: savedReviews() };
    const name = (reviewer || 'reviewer').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'reviewer';
    return new File([JSON.stringify(data, null, 1)], `signify-review-${name}.json`, { type: 'application/json' });
  };
  const download = () => {
    const file = makeFile(), anchor = document.createElement('a');
    anchor.href = URL.createObjectURL(file);
    anchor.download = file.name;
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(anchor.href), 5000);
    setMessage(`Saved as ${file.name}. Send that file to the Signify team.`);
  };
  const share = async () => {
    const reviews = Object.entries(savedReviews());
    const text = [`Signify ISL review by ${reviewer || 'unnamed reviewer'}${signer ? ' (fluent ISL signer)' : ''}`,
      ...reviews.map(([word, review]) => `${word}: ${LABEL[review.decision]}${review.note ? `. ${review.note}` : ''}`)].join('\n');
    try {
      if (navigator.share) { await navigator.share({ title: 'Signify ISL review', text }); setMessage('Shared. Thank you.'); }
      else { await navigator.clipboard.writeText(text); setMessage('Copied. Paste it into a message to the Signify team.'); }
    } catch (error) {
      if (error.name !== 'AbortError') setMessage('Sharing did not work here. Use the file instead.');
    }
  };
  return (
    <section aria-label="Send your review" className="flex flex-wrap items-center gap-x-5 gap-y-3 rounded-xl bg-mint px-5 py-4">
      <div className="min-w-[16rem] flex-1">
        <p className="font-bold">{count ? `You have reviewed ${count} ${count === 1 ? 'sign' : 'signs'}` : 'Your review is saved in this browser only'}</p>
        <p>{count ? 'Send your answers when you are done. Until then they stay in this browser.' : 'Choose Approve, Needs fixing or Reject for each sign, then send your answers from here.'}</p>
        {message && <p role="status" className="mt-1 font-semibold">{message}</p>}
      </div>
      {count > 0 && (
        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={share}><Share2 size={16} /> Share answers</Button>
          <Button size="sm" variant="secondary" onClick={download}><Download size={16} /> Download file</Button>
        </div>
      )}
    </section>
  );
}
