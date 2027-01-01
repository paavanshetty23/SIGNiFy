import { useState } from 'react';
import { Download, Mail } from 'lucide-react';
import Button from './Button';
import { savedReviews } from '../staticApi';
import { mailLink } from '../reviewMail.mjs';

/** On the website, answers stay in the visitor's browser until they email them to the team. */
export default function SendReviews({ signs, reviewer, signer }) {
  const [message, setMessage] = useState('');
  const count = (signs || []).filter((sign) => sign.review).length;
  const download = () => {
    const data = { schema_version: 1, sent_on: new Date().toISOString(), reviewer, signer, signs: savedReviews() };
    const name = (reviewer || 'reviewer').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'reviewer';
    const anchor = document.createElement('a');
    anchor.download = `signify-review-${name}.json`;
    anchor.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 1)], { type: 'application/json' }));
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(anchor.href), 5000);
    return anchor.download;
  };
  const email = (app) => {
    const { href, complete } = mailLink(app, savedReviews(), reviewer, signer);
    const file = complete ? null : download();
    if (app === 'gmail') window.open(href, '_blank', 'noopener');
    else window.location.href = href;
    setMessage(complete ? 'Your email is filled in. Press Send there to finish.'
      : `You have many answers, so they were saved as ${file}. Attach that file to the email, then press Send.`);
  };
  return (
    <section aria-label="Send your review" className="flex flex-wrap items-center gap-x-5 gap-y-3 rounded-xl bg-mint px-5 py-4">
      <div className="min-w-[16rem] flex-1">
        <p className="font-bold">{count ? `You have reviewed ${count} ${count === 1 ? 'sign' : 'signs'}` : 'How to review'}</p>
        <p>{count ? 'When you are done, email your answers to the Signify team. Until then they stay in this browser.' : 'Choose Approve, Needs fixing or Reject for each sign. Then email your answers to us from here.'}</p>
        {message && <p role="status" className="mt-1 font-semibold">{message}</p>}
      </div>
      {count > 0 && (
        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={() => email('gmail')}><Mail size={16} /> Send with Gmail</Button>
          <Button size="sm" variant="secondary" onClick={() => email('mail')}><Mail size={16} /> Other email app</Button>
          <Button size="sm" variant="secondary" onClick={() => setMessage(`Saved as ${download()}.`)}><Download size={16} /> Download file</Button>
        </div>
      )}
    </section>
  );
}
