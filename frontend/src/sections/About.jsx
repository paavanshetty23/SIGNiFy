import logo from '../imgs/logo.svg';
import { goTo } from '../navigate';
import { link } from '../site';

const CREATORS = [
  { name: 'Paavan A Shetty', url: 'https://www.linkedin.com/in/paavan-shetty-419667259/' },
  { name: 'N Sathya Pramodh', url: 'https://www.linkedin.com/in/sathya-pramodh-606877259/' },
  { name: 'Pavithra N Bisaleri', url: 'https://www.linkedin.com/in/pavithra-n-bisaleri11/' },
  { name: 'Yashwini R', url: 'https://www.linkedin.com/in/yashwini-raghavendran-044109313/' },
];

const LIMITS = [
  ['It does not guess.', 'If a word has no sign yet, Signify tells you and the avatar rests.'],
  ['It covers simple sentences.', 'When a sentence is beyond the planner, you see what is missing and can still view it word by word.'],
  ['It needs signers.', 'The movements come from reference videos, but no fluent ISL signer has approved them yet.'],
];

export default function About() {
  return (
    <>
      <section id="limits" className="wrap grid gap-10 py-20 lg:grid-cols-[1.2fr_1fr] lg:py-28">
        <div>
          <h2>What it can’t do yet</h2>
          <p className="mt-5 max-w-[30rem] text-lg">
            A wrong sign is worse than no sign, so Signify is open about its gaps. If you sign ISL, your review is the most useful thing you can give it.
          </p>
          <a href={link('/review')} onClick={(event) => goTo(event, '/review', 'review')} className="btn btn-primary mt-7">Review the signs</a>
        </div>
        <dl className="max-w-[36rem] space-y-7">
          {LIMITS.map(([title, detail]) => (
            <div key={title}>
              <dt className="text-2xl font-bold leading-tight">{title}</dt>
              <dd className="mt-1.5 text-lg text-gray-700">{detail}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section id="about" className="bg-mist">
        <div className="wrap grid gap-10 py-20 lg:grid-cols-[1.2fr_1fr] lg:py-24">
          <div>
            <img src={logo} alt="" width="190" height="212" className="mb-6" />
            <h2>Made by four students</h2>
            <p className="mt-5 max-w-[32rem] text-lg">
              Signify is a college project about making spoken video easier to follow for deaf and hard-of-hearing people in India.
            </p>
            <a href="https://github.com/paavanshetty23/SIGNiFy" target="_blank" rel="noopener noreferrer" className="text-link mt-5 inline-block">See the code on GitHub</a>
          </div>
          <ul className="self-end">
            {CREATORS.map(({ name, url }) => (
              <li key={name} className="border-t-2 border-teal-200 last:border-b-2">
                <a href={url} target="_blank" rel="noopener noreferrer" aria-label={`${name} on LinkedIn`}
                  className="block py-3.5 text-2xl font-bold hover:bg-teal-100 sm:text-3xl">{name}</a>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </>
  );
}
