import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { Check, ExternalLink, Search, Wrench, X } from 'lucide-react';
import { api, signMotion } from '../api';
import { SITE } from '../site';
import YouTubeReference from '../components/YouTubeReference';
import VRMViewer from '../components/VRMViewer';
import Card from '../components/Card';

const DECISIONS = {
  approve: { label: 'Approve', done: 'Approved', icon: Check, style: 'bg-teal-700 text-white border-teal-700' },
  fix: { label: 'Needs fixing', done: 'Needs fixing', icon: Wrench, style: 'bg-amber-700 text-white border-amber-700' },
  reject: { label: 'Reject', done: 'Rejected', icon: X, style: 'bg-red-700 text-white border-red-700' },
};
const GRADES = { green: 'bg-teal-100 text-teal-900', amber: 'bg-amber-100 text-amber-900', red: 'bg-red-100 text-red-900' };
const FILTERS = [
  ['new', 'New signs', (sign) => sign.new],
  ['todo', 'Not reviewed', (sign) => !sign.review],
  ['approve', 'Approved', (sign) => sign.review?.decision === 'approve'],
  ['held', 'Not in use', (sign) => !sign.in_use],
  ['all', 'All', () => true],
];
const EMPTY = [];
const SendReviews = lazy(() => import('../components/SendReviews'));

// On the website, clips play from their publisher instead of a local copy.
function online(sign) {
  if (!SITE || !sign?.source.url) return null;
  const id = sign.source.url.match(/[?&]v=([\w-]{11})/)?.[1];
  return id ? { id } : /\.mp4$/.test(sign.source.url) ? { file: sign.source.url } : null;
}

function remembered(key) {
  try { return localStorage.getItem(key) || ''; } catch { return ''; }
}
function remember(key, value) {
  try { localStorage.setItem(key, value); } catch { /* storage is optional */ }
}

export default function ReviewPage() {
  const [signs, setSigns] = useState(null);
  const [switchedOn, setSwitchedOn] = useState(true);
  const [slug, setSlug] = useState(new URLSearchParams(window.location.search).get('sign'));
  const [filter, setFilter] = useState('new');
  const [search, setSearch] = useState('');
  const [note, setNote] = useState('');
  const [reviewer, setReviewer] = useState(() => remembered('signify-reviewer'));
  const [signer, setSigner] = useState(() => remembered('signify-signer') === 'yes');
  const [speed, setSpeed] = useState(0.5);
  const [timeline, setTimeline] = useState(null);
  const [time, setTime] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [videoFailed, setVideoFailed] = useState(null);
  const videoRef = useRef(null);

  async function load() {
    try {
      const { data } = await api.get('/signs');
      setSigns(data.signs);
      setSwitchedOn(data.switched_on);
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not load the signs. Is the backend running?');
    }
  }
  useEffect(() => { load(); }, []);

  const shown = useMemo(() => {
    const test = FILTERS.find(([id]) => id === filter)[2];
    return (signs || EMPTY).filter((sign) => test(sign) && sign.word.includes(search.trim().toLowerCase()));
  }, [signs, filter, search]);
  const sign = signs?.find((item) => item.slug === slug) || shown[0];
  const current = sign?.slug;
  const hasMotion = sign?.has_motion;
  const savedNote = sign?.review?.note || '';

  useEffect(() => { setNote(savedNote); }, [current, savedNote]);
  useEffect(() => {
    setTimeline(null);
    setTime(0);
    if (!current || !hasMotion) return undefined;
    const controller = new AbortController();
    api.get(`/signs/${current}/timeline`, { signal: controller.signal })
      .then(({ data }) => setTimeline(data))
      .catch((err) => { if (!controller.signal.aborted) setError(err.message); });
    return () => controller.abort();
  }, [current, hasMotion]);

  // The video is the clock. Without one, the avatar loops by itself.
  const lead = sign?.video_lead || 0, duration = sign?.duration || 0, clip = videoFailed === current ? null : online(sign);
  const hasVideo = Boolean(sign?.has_video || clip);
  useEffect(() => {
    if (!current) return undefined;
    let request;
    const started = performance.now();
    const tick = (now) => {
      const video = videoRef.current;
      if (hasVideo && video) setTime(video.currentTime + lead);
      else if (!hasVideo) setTime((((now - started) / 1000) * speed) % Math.max(duration, 0.1));
      request = requestAnimationFrame(tick);
    };
    request = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(request);
  }, [current, hasVideo, lead, duration, speed]);
  useEffect(() => { if (videoRef.current) videoRef.current.playbackRate = speed; }, [speed, current]);

  async function decide(decision) {
    setSaving(true);
    setError('');
    try {
      const next = shown[shown.findIndex((item) => item.slug === current) + 1];
      await api.post(`/signs/${current}/review`, { decision, note, reviewer, signer });
      await load();
      if (decision !== 'clear' && next) setSlug(next.slug);
      else setSlug(current);
    } catch (err) {
      setError(err.response?.data?.detail || (SITE && err.message) || 'The decision was not saved.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="wrap space-y-6 py-10 lg:py-14">
      <div>
        <h1>Review converted signs</h1>
        <p className="mt-3 max-w-[40rem] text-lg">
          Play the source video and the avatar together. {SITE ? 'Tell us which signs are right and what is wrong with the others. Every answer helps.' : 'Signs marked Needs fixing or Reject are not used in sentences.'}
        </p>
      </div>

      {SITE && signs && <Suspense fallback={null}><SendReviews signs={signs} reviewer={reviewer} signer={signer} /></Suspense>}
      {!switchedOn && (
        <p className="rounded-lg bg-amber-100 px-4 py-3">
          You can review here, but sentences are still using only the built-in signs. Start the backend with
          SIGNIFY_MOTION_SOURCE set to auto to use converted signs.
        </p>
      )}
      {error && <p role="alert" className="rounded-lg bg-red-50 px-4 py-3 font-medium text-red-800">{String(error)}</p>}

      <div className="grid grid-cols-1 lg:grid-cols-[300px_minmax(0,1fr)] gap-8 items-start">
        <div className="space-y-3">
          <div className="relative">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search signs" aria-label="Search signs"
              className="w-full py-2 pl-9 pr-3" />
          </div>
          <select aria-label="Show" value={filter} onChange={(event) => { setFilter(event.target.value); setSlug(null); }}
            className="w-full px-3 py-2">
            {FILTERS.map(([id, label, test]) => <option key={id} value={id}>{label} ({(signs || EMPTY).filter(test).length})</option>)}
          </select>
          <ul className="max-h-72 lg:max-h-[640px] overflow-y-auto rounded-xl border border-line p-1.5">
            {shown.map((item) => (
              <li key={item.slug}>
                <button type="button" aria-current={item.slug === current} onClick={() => setSlug(item.slug)}
                  className={`w-full flex items-center justify-between gap-2 rounded-md px-3 py-2 text-left font-semibold ${item.slug === current ? 'bg-mint' : 'hover:bg-mist'}`}>
                  <span className="first-letter:uppercase">{item.word}</span>
                  <span className={`px-2 py-0.5 rounded-full text-sm font-medium ${item.review ? 'bg-gray-100 text-gray-700' : GRADES[item.grade]}`}>
                    {item.review ? DECISIONS[item.review.decision].done : item.grade}
                  </span>
                </button>
              </li>
            ))}
            {signs && !shown.length && <li className="px-3 py-4 text-base text-gray-600">No signs here.</li>}
          </ul>
        </div>

        {sign && (
          <Card className="space-y-5">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <h2 className="first-letter:uppercase">{sign.word}</h2>
              <span className={`px-2.5 py-1 rounded-full text-sm font-semibold ${GRADES[sign.grade]}`}>{sign.grade} score</span>
              {sign.review && (
                <span className="text-base text-gray-600">
                  {DECISIONS[sign.review.decision].done} by {sign.review.reviewer || 'unnamed reviewer'}
                  {sign.review.signer ? ' (ISL signer)' : ' (not a signer)'}
                </span>
              )}
            </div>
            {sign.reasons.length > 0 && <p className="text-base text-gray-700">Check: {sign.reasons.join('; ')}</p>}

            <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 items-start">
              <div className="space-y-2">
                {clip?.id ? (
                  <YouTubeReference key={current} ref={videoRef} id={clip.id} speed={speed} title={`Source video for ${sign.word}`} onFail={() => setVideoFailed(current)} />
                ) : hasVideo ? (
                  <video key={current} ref={videoRef} src={clip?.file || `/api/signs/${current}/video`} onError={() => setVideoFailed(current)} className="w-full max-h-[520px] rounded-xl bg-ink"
                    controls autoPlay loop muted playsInline aria-label={`Source video for ${sign.word}`}
                    onLoadedMetadata={(event) => { event.currentTarget.playbackRate = speed; }} />
                ) : <p className="p-6 rounded-xl bg-gray-100 text-base text-gray-700">{SITE ? 'The source video can’t play here. Open the original below; the avatar keeps playing.' : 'The source video is not saved on this computer. Open the original below.'}</p>}
                <div className="flex flex-wrap items-center justify-between gap-2 text-base">
                  <label>Speed{' '}
                    <select value={speed} onChange={(event) => setSpeed(Number(event.target.value))} className="px-2 py-1">
                      {[0.25, 0.5, 1].map((value) => <option key={value} value={value}>{value}×</option>)}
                    </select>
                  </label>
                  {sign.source.url && (
                    <a href={sign.source.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-link">
                      Open original <ExternalLink size={13} />
                    </a>
                  )}
                </div>
                <p className="text-gray-700">“{sign.source.title}” by {sign.source.publisher}</p>
              </div>
              <div>
                {timeline ? <VRMViewer motionUrl={signMotion(current)} timeline={timeline} playbackTime={time} compact />
                  : !hasMotion && <p className="p-6 rounded-xl bg-gray-100 text-base text-gray-700">This sign failed the automatic check, so it has no avatar motion.</p>}
              </div>
            </div>

            <div className="pt-4 border-t border-line space-y-3">
              <label className="block text-base font-medium">What is wrong, if anything?
                <textarea value={note} maxLength={500} rows={2} onChange={(event) => setNote(event.target.value)} className="mt-1 block w-full p-2.5 font-normal" />
              </label>
              <div className="flex flex-wrap items-end gap-4">
                <label className="text-base font-medium">Your name
                  <input value={reviewer} maxLength={80} onChange={(event) => { setReviewer(event.target.value); remember('signify-reviewer', event.target.value); }}
                    className="mt-1 block px-3 py-2 font-normal" />
                </label>
                <label className="flex items-center gap-2 text-base pb-2">
                  <input type="checkbox" checked={signer} onChange={(event) => { setSigner(event.target.checked); remember('signify-signer', event.target.checked ? 'yes' : 'no'); }} />
                  I am a fluent ISL signer
                </label>
              </div>
              <div className="flex flex-wrap gap-2">
                {Object.entries(DECISIONS).map(([id, { label, icon: Icon, style }]) => (
                  <button key={id} type="button" disabled={saving} aria-pressed={sign.review?.decision === id} onClick={() => decide(id)}
                    className={`inline-flex items-center gap-1.5 rounded-lg border-2 px-4 py-2 font-semibold disabled:opacity-50 ${sign.review?.decision === id ? style : 'border-ink bg-white hover:bg-mist'}`}>
                    <Icon size={15} /> {label}
                  </button>
                ))}
                {sign.review && <button type="button" disabled={saving} onClick={() => decide('clear')} className="px-3 py-2 text-base text-gray-700 underline">Clear decision</button>}
              </div>
            </div>
          </Card>
        )}
      </div>
      <p className="text-sm text-gray-700">
        Reference videos belong to their publishers (ISLRTC and FDMSE, RKMVERI) and {SITE ? 'are played from their own pages.' : 'are shown here for local review only.'} No affiliation or endorsement implied.
      </p>
    </div>
  );
}
