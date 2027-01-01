import { useEffect, useMemo, useRef, useState } from 'react';
import { Play, Pause, Search, Download, ExternalLink } from 'lucide-react';
import { api, getJobStatus, getResult, previewGlb, previewMotion, downloadGlb } from '../api';
import SigningAvatar from '../components/SigningAvatar';
import GrammarPlan from '../components/GrammarPlan';
import SignTrace from '../components/SignTrace';
import Button from '../components/Button';
import signTraces from '../data/signTraces.json';
import { goTo } from '../navigate';
import { link, SITE } from '../site';

const TWO_HANDED_WORDS = new Set([
  'help', 'sorry', 'happy', 'friend', 'home', 'school', 'sleep', 'fine',
  'want', 'read', 'book', 'banana', 'teacher', 'love', 'we', 'computer', 'play', 'bring',
  'husband', 'children', 'meet', 'carry', 'create', 'live', 'study',
  'doctor', 'hospital', 'need', 'family', 'time', 'stand', 'small',
]);
const TONES = [
  ['auto', 'Detect from the sentence'], ['neutral', 'Neutral'], ['happy', 'Happy'], ['playful', 'Playful, joking'], ['sad', 'Sad'],
  ['angry', 'Angry'], ['worried', 'Worried'], ['surprised', 'Surprised'],
];
const QUICK_PHRASES = [
  'I am fine.', 'Today I read book.', 'I want apple.', 'Yesterday I went school.', 'Friend comes home.',
];

// The list still works from the bundled traces while the backend is off.
const OFFLINE_ENTRIES = signTraces.map(({ word }) => ({ id: word, word }));

export default function LibraryPage() {
  const initialWord = new URLSearchParams(window.location.search).get('word') || 'hello';
  const [catalog, setCatalog] = useState(null);
  const [selectedWord, setSelectedWord] = useState(initialWord);
  const [text, setText] = useState(initialWord);
  const [mode, setMode] = useState('grammar');
  const [tone, setTone] = useState('auto');
  const [search, setSearch] = useState('');
  const [handFilter, setHandFilter] = useState('all');
  const [showReference, setShowReference] = useState(false);
  const [jobId, setJobId] = useState(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [time, setTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const timeRef = useRef(0);

  const duration = result?.animation?.duration_seconds || 0;
  const selected = catalog?.entries.find((entry) => entry.word === selectedWord);

  const filteredEntries = useMemo(() => {
    return (catalog?.entries || OFFLINE_ENTRIES).filter((entry) => {
      const q = search.trim().toLowerCase();
      const matchesQuery = !q || entry.word.toLowerCase().includes(q) || entry.reference?.title.toLowerCase().includes(q);
      const isTwo = TWO_HANDED_WORDS.has(entry.word);
      const matchesHands = handFilter === 'all' || (handFilter === 'two' ? isTwo : !isTwo);
      return matchesQuery && matchesHands;
    });
  }, [catalog, search, handFilter]);

  useEffect(() => {
    const controller = new AbortController();
    api
      .get('/isl-library', { signal: controller.signal })
      .then((response) => setCatalog(response.data))
      .catch(() => {
        if (!controller.signal.aborted) setError(SITE ? 'The sign list could not be downloaded. Check your connection, then reload.'
          : 'The Signify backend is not running, so animations and reference videos are unavailable. Start it with tools/start_backend.ps1, then reload.');
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!jobId) return;
    let stopped = false;
    let timer;
    async function poll() {
      try {
        const status = await getJobStatus(jobId);
        if (stopped) return;
        if (status.status === 'done') {
          const data = await getResult(jobId);
          if (!stopped) {
            setResult(data);
            setBusy(false);
            setJobId(null);
          }
        } else if (status.status === 'error' || status.status === 'not_found') {
          setError(status.message || 'Preview failed');
          setBusy(false);
          setJobId(null);
        } else {
          timer = setTimeout(poll, 1000);
        }
      } catch (err) {
        if (!stopped) {
          setError(err.response?.data?.detail || err.message);
          setBusy(false);
          setJobId(null);
        }
      }
    }
    poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [jobId]);

  useEffect(() => {
    timeRef.current = time;
  }, [time]);

  useEffect(() => {
    if (!playing) return;
    const started = performance.now();
    const initial = timeRef.current;
    let request;
    const tick = (now) => {
      const next = Math.min(duration, initial + (now - started) / 1000);
      setTime(next);
      if (next >= duration) setPlaying(false);
      else request = requestAnimationFrame(tick);
    };
    request = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(request);
  }, [playing, duration]);

  async function renderPreview(nextMode = mode) {
    setMode(nextMode);
    setBusy(true);
    setPlaying(false);
    setResult(null);
    setTime(0);
    setError('');
    try {
      const response = await api.post('/preview-text', { text, mode: nextMode, tone });
      setJobId(response.data.job_id);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Could not start preview');
      setBusy(false);
    }
  }

  const current = result?.animation?.timeline?.find(
    (item) => time >= item.start_frame / result.animation.fps && time < item.end_frame / result.animation.fps
  );

  const usedTone = result?.animation?.grammar_plan?.tone;
  const chooseSign = (word) => {
    setSelectedWord(word);
    setText(word);
    setShowReference(false);
    setPlaying(false);
    setResult(null);
    setTime(0);
    window.history.replaceState({}, '', link(`/library?word=${encodeURIComponent(word)}`));
  };
  const tracking = selected?.motion_review.full_clip_tracking;

  return (
    <div className="wrap py-10 lg:py-14">
      <header className="mb-8 flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <h1>Sign library</h1>
          <p className="mt-3 max-w-[40rem] text-lg">Pick a sign or type a sentence, then compare the avatar with the original ISL video.</p>
        </div>
        <a href={link('/review')} onClick={(event) => goTo(event, '/review', 'review')} className="text-link">Review converted signs, including new words</a>
      </header>

      {error && (
        <p role="alert" className="mb-6 rounded-lg bg-red-50 px-4 py-3 font-medium text-red-800">
          {typeof error === 'string' ? error : 'Invalid input. Enter up to 300 characters.'}
        </p>
      )}

      <div className="grid items-start gap-8 lg:grid-cols-[340px_minmax(0,1fr)] lg:gap-10">
        <aside className="lg:sticky lg:top-20">
          <div className="relative">
            <Search size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search signs"
              aria-label="Search reference vocabulary"
              className="w-full py-2 pl-10 pr-3"
            />
          </div>
          <div className="my-3 flex gap-1" role="group" aria-label="Filter by hands">
            {[
              { id: 'all', label: 'All' },
              { id: 'single', label: 'One hand' },
              { id: 'two', label: 'Two hands' },
            ].map((tab) => (
              <button key={tab.id} type="button" aria-pressed={handFilter === tab.id} onClick={() => setHandFilter(tab.id)} className="toggle">
                {tab.label}
              </button>
            ))}
            <span className="ml-auto self-center text-gray-600">{filteredEntries.length} signs</span>
          </div>
          <div className="grid max-h-[21rem] grid-cols-3 gap-1 overflow-y-auto rounded-xl border border-line p-2 sm:grid-cols-5 lg:max-h-[calc(100vh-13.5rem)] lg:grid-cols-3" aria-label="Reference vocabulary">
            {filteredEntries.map((entry) => (
              <button
                key={entry.id}
                type="button"
                aria-pressed={selectedWord === entry.word}
                disabled={busy}
                onClick={() => chooseSign(entry.word)}
                className={`trace-host rounded-lg px-1 pb-1.5 pt-2 text-center disabled:opacity-60 ${selectedWord === entry.word ? 'bg-mint' : 'hover:bg-mist'}`}
              >
                <SignTrace word={entry.word} className="mx-auto w-16" bodyClass={selectedWord === entry.word ? 'fill-white' : 'fill-teal-100'} />
                <span className="mt-1 block text-base font-semibold first-letter:uppercase leading-tight">{entry.word}</span>
              </button>
            ))}
            {!filteredEntries.length && <p className="col-span-full p-4">No sign matches “{search}”.</p>}
          </div>
        </aside>

        <div className="min-w-0">
          <section aria-label="Text to sign" className="rounded-xl bg-mist p-5 sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
              <label className="text-xl font-bold" htmlFor="preview-text">What should the avatar sign?</label>
              <div className="flex gap-1" role="group" aria-label="Preview mode">
                {[['grammar', 'Sentence'], ['vocabulary', 'Word by word']].map(([value, label]) => (
                  <button key={value} type="button" aria-pressed={mode === value} disabled={busy} onClick={() => setMode(value)} className="toggle">{label}</button>
                ))}
              </div>
            </div>
            <div className="mt-3 flex flex-col gap-3 sm:flex-row">
              <textarea
                id="preview-text"
                className="min-h-[3.5rem] flex-1 resize-y px-4 py-3 text-xl leading-snug"
                value={text}
                maxLength={300}
                rows={1}
                disabled={busy}
                onChange={(event) => setText(event.target.value)}
              />
              <Button onClick={() => renderPreview()} disabled={busy || !text.trim()} className="sm:self-start sm:py-4">
                {busy ? 'Building…' : 'Build animation'}
              </Button>
            </div>
            <p className="mt-2 text-gray-700">
              {mode === 'vocabulary'
                ? 'Shows each sign in the order you type it. This is not ISL grammar.'
                : 'Animates only sentences the ISL grammar planner supports.'}
            </p>
            <label className="mt-3 flex flex-wrap items-center gap-2">
              Tone of the sentence
              <select value={tone} disabled={busy} onChange={(event) => setTone(event.target.value)} className="px-2 py-1.5">
                {TONES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </label>
            <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1">
              <span>Try:</span>
              {QUICK_PHRASES.map((phrase) => (
                <button key={phrase} type="button" disabled={busy} onClick={() => setText(phrase)} className="text-link">{phrase}</button>
              ))}
            </div>
          </section>

          <div className="mt-8 grid items-start gap-8 xl:grid-cols-2">
            <section aria-label="Avatar preview" className="min-w-0">
              <h2 className="mb-3 text-2xl">{result?.text ? `Avatar: ${result.text}` : 'Avatar'}</h2>
              {result?.render_status === 'plan_only' ? (
                <>
                  <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-amber-100 px-4 py-3">
                    <p className="font-semibold">This sentence can&rsquo;t be animated yet.</p>
                    <Button size="sm" disabled={busy} onClick={() => renderPreview('vocabulary')}>Show word by word</Button>
                  </div>
                  <GrammarPlan plan={result.grammar_plan} />
                </>
              ) : result?.animation ? (
                <div className="space-y-4">
                  <SigningAvatar
                    url={previewGlb(result.job_id, result.job_id)}
                    motionUrl={result.animation.motion_profile ? previewMotion(result.job_id) : null}
                    timeline={result.animation.timeline}
                    playbackTime={time}
                  />
                  <div className="flex items-center gap-3">
                    <Button
                      size="sm"
                      onClick={() => {
                        if (time >= duration) {
                          timeRef.current = 0;
                          setTime(0);
                        }
                        setPlaying((value) => !value);
                      }}
                    >
                      {playing ? <Pause size={16} /> : <Play size={16} />}
                      {playing ? 'Pause' : 'Play'}
                    </Button>
                    <input
                      type="range"
                      aria-label="Animation position"
                      className="min-w-0 flex-1 cursor-pointer"
                      min="0"
                      max={duration}
                      step="0.01"
                      value={time}
                      onChange={(event) => {
                        setPlaying(false);
                        setTime(Number(event.target.value));
                      }}
                    />
                    <span className="whitespace-nowrap tabular-nums">{time.toFixed(1)} / {duration.toFixed(1)} s</span>
                  </div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p>
                      Signing now: <strong className="inline-block first-letter:uppercase">{current?.word || 'resting'}</strong>
                      {current?.unsupported ? ' (no sign yet, resting)' : ''}
                    </p>
                    {!SITE && <a href={downloadGlb(result.job_id)} className="text-link inline-flex items-center gap-1.5"><Download size={16} /> Download GLB</a>}
                  </div>
                  <p>
                    Tone: <strong>{usedTone ? usedTone.name : 'each sign’s own expression'}</strong>
                    {usedTone && usedTone.reason !== 'chosen' ? ` (from “${usedTone.reason}”)` : ''}
                  </p>
                  <p className="text-gray-700">
                    Words without a sign: {[...new Set(result.animation.signs_missing)].join(', ') || 'none'}. References used:{' '}
                    {result.animation.references.map((entry) => entry.word).join(', ') || 'none'}.
                  </p>
                </div>
              ) : (
                <div className="trace-host flex h-[420px] flex-col items-center justify-center rounded-xl bg-mint p-6 text-center" aria-live="polite">
                  <SignTrace word={selectedWord} className="h-64" bodyClass="fill-white" />
                  <p className="mt-4 max-w-[20rem] font-semibold">
                    {busy ? (SITE ? 'Building the animation. The first one takes longer, because the sentence engine is downloading.' : 'Building the animation…') : <>This is the path the hands take for “{selectedWord}”. Build the animation to see it signed.</>}
                  </p>
                </div>
              )}
            </section>

            <section aria-label="Original reference" className="min-w-0">
              <h2 className="mb-3 text-2xl">Reference video: <span className="inline-block first-letter:uppercase">{selectedWord}</span></h2>
              {selected ? (
                <>
                  <div className="flex aspect-video items-center justify-center overflow-hidden rounded-xl bg-ink">
                    {showReference && selected.reference.format === 'mp4' ? (
                      <video className="h-full w-full" controls playsInline src={selected.reference.url}
                        aria-label={`ISL reference: ${selected.word}`} />
                    ) : showReference ? (
                      <iframe
                        className="h-full w-full"
                        title={`ISL reference: ${selected.word}`}
                        src={`https://www.youtube.com/embed/${selected.reference.video_id}`}
                        allow="fullscreen"
                        allowFullScreen
                      />
                    ) : (
                      <Button onClick={() => setShowReference(true)} variant="accent"><Play size={18} /> Load the original video</Button>
                    )}
                  </div>
                  <p className="mt-3">
                    “{selected.reference.title}” by {selected.reference.publisher}. The sign runs from {selected.motion_review.reference_start_seconds} to {selected.motion_review.reference_end_seconds} s.{' '}
                    <a className="text-link inline-flex items-center gap-1" href={selected.reference.url} target="_blank" rel="noreferrer">Open original <ExternalLink size={14} /></a>
                  </p>
                  <h3 className="mt-6">How it moves</h3>
                  <ul className="mt-2 list-disc space-y-1 pl-5">
                    {selected.motion_review.observations.map((note) => <li key={note}>{note}</li>)}
                  </ul>
                  <p className="mt-3 text-gray-700">
                    Tracked in {tracking?.source_frames ?? '?'} frames: right hand in {tracking?.right_hand_frames ?? '?'}, left hand in {tracking?.left_hand_frames ?? '?'}. This measures detection, not whether the sign is correct.
                  </p>
                </>
              ) : (
                <div className="flex aspect-video items-center justify-center rounded-xl bg-mist p-6 text-center">
                  {catalog ? `“${selectedWord}” is not in the library yet.` : error ? (SITE ? 'Reload the page to see the reference video.' : 'Start the backend to load the reference video.') : 'Loading…'}
                </div>
              )}
            </section>
          </div>
        </div>
      </div>

      <div className="mt-14 max-w-[56rem] space-y-2 border-t border-line pt-6 text-base text-gray-700">
        <p>
          <strong className="text-ink">No signer has approved these signs yet.</strong> Full clips were tracked to refine wrist paths, finger bends and head movement. Depth, palm orientation, thumb contact and mouth expressions still need review by an ISL signer. Joining isolated signs does not produce grammatical ISL.
        </p>
        {catalog && (
          <p>
            {catalog.attribution} {catalog.usage.summary}{' '}
            <a href={catalog.usage.terms_url} className="underline" target="_blank" rel="noreferrer">Source usage statement (FAQ Q23)</a>
          </p>
        )}
      </div>
    </div>
  );
}
