import { lazy, Suspense, useState } from 'react';
import { Pause, Play, Rotate3d } from 'lucide-react';
import { goTo } from '../navigate';
import { link, SITE } from '../site';
import poster from '../imgs/avatar-hello.webp';

const AvatarStage = lazy(() => import('../components/AvatarStage'));
const WORDS = ['hello', 'thank you', 'please', 'sorry', 'help', 'water', 'food', 'happy', 'friend', 'home', 'school', 'book'];

export default function HeroSection() {
  const [word, setWord] = useState(WORDS[0]);
  const [playing, setPlaying] = useState(() => !window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const [touring, setTouring] = useState(true);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);

  const choose = (next) => {
    setWord(next);
    setTouring(false);
    setPlaying(true);
  };
  const showNext = () => {
    if (touring) setWord((current) => WORDS[(WORDS.indexOf(current) + 1) % WORDS.length]);
  };

  return (
    <section className="hero overflow-hidden">
      <div className="wrap grid lg:grid-cols-[1fr_1.12fr]">
        <div className="pt-10 lg:self-end lg:pb-10 lg:pt-12">
          <h1 className="hero-title">See English signed in Indian Sign Language.</h1>
          <p className="mt-6 max-w-[34rem] text-xl leading-snug">
            Signify {SITE ? 'turns simple English sentences' : 'turns text and short videos'} into signing by a 3D avatar. Each sign is built from a published ISL reference video.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <a href={link('/library')} onClick={(event) => goTo(event, '/library', 'library')} className="btn btn-primary text-lg">Browse the signs</a>
            {SITE
              ? <a href={link('/review')} onClick={(event) => goTo(event, '/review', 'review')} className="btn btn-secondary text-lg">Review the signs</a>
              : <a href={link('/process')} onClick={(event) => goTo(event, '/process', 'process')} className="btn btn-secondary text-lg">Upload a video</a>}
          </div>
        </div>

        <div className="relative mt-4 h-[min(100vw,560px)] lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:mt-0 lg:h-[min(calc(100svh-4rem),820px)] lg:min-h-[640px]">
          <div className="absolute inset-0 lg:-right-10">
            {!ready && <img src={poster} alt="" className="absolute inset-0 h-full w-full object-contain object-bottom" />}
            {!failed && (
              <Suspense fallback={null}>
                <AvatarStage word={word} playing={playing} faceFront={!touring} onReady={() => setReady(true)} onSignEnd={showNext} onError={() => setFailed(true)} />
              </Suspense>
            )}
          </div>
          <div className="pointer-events-none absolute inset-x-0 bottom-6 flex flex-col items-center gap-2">
            <div className="pointer-events-auto flex items-stretch">
              <p className="caption first-letter:uppercase">{failed ? 'Hello' : word}</p>
              {!failed && (
                <button type="button" onClick={() => setPlaying((value) => !value)} aria-label={playing ? 'Pause signing' : 'Play signing'}
                  className="flex w-14 items-center justify-center bg-white hover:bg-mist">
                  {playing ? <Pause size={22} fill="currentColor" strokeWidth={0} /> : <Play size={22} fill="currentColor" strokeWidth={0} />}
                </button>
              )}
            </div>
            {ready && <p className="flex items-center gap-2 rounded-md bg-mint/90 px-2.5 py-0.5 text-base font-semibold"><Rotate3d size={18} aria-hidden="true" />Drag to turn her</p>}
          </div>
        </div>
        {!failed && (
          <div className="self-start py-8 lg:col-start-1 lg:row-start-2 lg:pb-16 lg:pt-0">
            <p className="mb-3 font-semibold" id="hero-words">Pick a word and watch her sign it</p>
            <div className="hero-words flex flex-wrap gap-2" role="group" aria-labelledby="hero-words">
              {WORDS.map((item) => (
                <button key={item} type="button" aria-pressed={item === word} onClick={() => choose(item)}>{item}</button>
              ))}
            </div>
            <p className="mt-4">These are prototype signs. No fluent signer has reviewed them yet.</p>
          </div>
        )}
      </div>
    </section>
  );
}
