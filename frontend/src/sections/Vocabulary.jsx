import { useState } from 'react';
import signTraces from '../data/signTraces.json';
import SignTrace from '../components/SignTrace';
import { goTo } from '../navigate';
import { link } from '../site';

const PREVIEW = 40;

export default function Vocabulary() {
  const [all, setAll] = useState(false);
  const shown = all ? signTraces : signTraces.slice(0, PREVIEW);

  return (
    <section id="signs" className="wrap py-20 lg:py-28">
      <div className="mb-10 grid items-end gap-6 lg:grid-cols-[1.2fr_1fr]">
        <h2>Every sign leaves a line.</h2>
        <div className="max-w-[36rem]">
          <p className="text-lg">
            These are the paths her fingertips take in the {signTraces.length} signs Signify knows, drawn from the same motion data that moves the avatar. Pick one to see its handshape and reference video.
          </p>
          <p className="mt-3 flex flex-wrap gap-x-6 gap-y-1 font-semibold">
            <span className="flex items-center gap-2"><span className="h-1.5 w-7 rounded-full bg-ink" />Right hand</span>
            <span className="flex items-center gap-2"><span className="h-1.5 w-7 rounded-full bg-teal-500" />Left hand</span>
          </p>
        </div>
      </div>
      <ul className="grid grid-cols-3 gap-x-2 gap-y-6 sm:grid-cols-5 lg:grid-cols-8 xl:grid-cols-10">
        {shown.map(({ word }) => {
          const href = `/library?word=${encodeURIComponent(word)}`;
          return (
            <li key={word}>
              <a href={link(href)} onClick={(event) => goTo(event, href, 'library')} className="trace-host block rounded-lg p-1.5 text-center hover:bg-mist">
                <SignTrace word={word} className="mx-auto w-full max-w-[120px]" />
                <span className="mt-1.5 block font-semibold first-letter:uppercase leading-tight">{word}</span>
              </a>
            </li>
          );
        })}
      </ul>
      {!all && (
        <button type="button" onClick={() => setAll(true)} className="btn btn-secondary mt-10">Show all {signTraces.length} signs</button>
      )}
    </section>
  );
}
