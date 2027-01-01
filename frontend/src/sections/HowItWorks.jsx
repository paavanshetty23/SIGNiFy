import { goTo } from '../navigate';
import { link, SITE } from '../site';
import signYou from '../imgs/sign-you.webp';
import signHappy from '../imgs/sign-happy.webp';

export default function HowItWorks() {
  return (
    <section id="how" className="bg-mint">
      <div className="wrap pt-20 lg:pt-28">
        <div className="mb-12 grid items-end gap-6 lg:grid-cols-[1.2fr_1fr]">
          <h2>ISL is not English with hands.</h2>
          <p className="max-w-[36rem] text-lg">
            It has its own word order, and the face does part of the grammar. Signify plans the sentence in ISL first, then moves the avatar. Here is one sentence going through.
          </p>
        </div>

        <div className="sentence">
          <p className="sentence-label font-semibold">In English</p>
          <p className="sentence-word">Are</p>
          <p className="sentence-word">you</p>
          <p className="sentence-word">happy?</p>

          <p className="sentence-label font-semibold">Signs in order</p>
          <p className="leading-snug">No separate sign for “are”</p>
          <p className="sentence-word uppercase">You</p>
          <p className="sentence-word uppercase">Happy</p>

          <p className="sentence-label font-semibold">On the face</p>
          <p className="hidden md:block" />
          <p className="col-span-3 md:col-span-2">
            <span className="block rounded-md bg-ink px-4 py-2.5 leading-snug text-white">Eyes wide, head forward: this is a yes or no question</span>
          </p>

          <p className="sentence-label !pb-0 font-semibold">On the avatar</p>
          <p className="!p-0" />
          <div className="!pb-0 !pl-0"><img src={signYou} alt="Avatar signing YOU, pointing forward" loading="lazy" width="480" height="480" className="block w-full max-w-[380px]" /></div>
          <div className="!pb-0 !pl-0"><img src={signHappy} alt="Avatar signing HAPPY with both hands" loading="lazy" width="480" height="480" className="block w-full max-w-[380px]" /></div>
        </div>
      </div>
      <div className="bg-ink text-white">
        <div className="wrap flex flex-col gap-5 py-9 md:flex-row md:items-center md:justify-between">
          <p className="max-w-[46rem] text-lg">
            {SITE ? 'Do you sign ISL? Play each sign beside its source video and tell us what is right and what is wrong.'
              : 'Have a video instead? Signify transcribes the speech, plans each sentence, and plays the signing in time with your clip.'}
          </p>
          {SITE
            ? <a href={link('/review')} onClick={(event) => goTo(event, '/review', 'review')} className="btn btn-accent shrink-0">Review the signs</a>
            : <a href={link('/process')} onClick={(event) => goTo(event, '/process', 'process')} className="btn btn-accent shrink-0">Upload a video</a>}
        </div>
      </div>
    </section>
  );
}
