import { useState, useEffect, useMemo, useRef } from 'react';
import { processVideo, processVideoGlb, getJobStatus, getResult, downloadResult, downloadGlb, downloadTranscript, previewGlb, previewMotion } from '../api';
import SigningAvatar from '../components/SigningAvatar';
import GrammarPlan from '../components/GrammarPlan';
import DiscourseTimeline from '../components/DiscourseTimeline';
import VideoPlayer from '../components/VideoPlayer';
import UploadZone from '../components/UploadZone';
import Stepper from '../components/Stepper';
import Card from '../components/Card';
import Button from '../components/Button';
import { goTo } from '../navigate';
import { link } from '../site';
import { Download, RotateCcw } from 'lucide-react';

export default function ProcessPage() {
  const initialJob = new URLSearchParams(window.location.search).get('job');
  const [jobId, setJobId] = useState(initialJob);
  const [status, setStatus] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [isProcessing, setIsProcessing] = useState(Boolean(initialJob));
  const [renderGlb, setRenderGlb] = useState(false);
  const mediaRef = useRef(null);
  const [mediaTime, setMediaTime] = useState(0);
  const [mediaDuration, setMediaDuration] = useState(0);
  const [mediaPlaying, setMediaPlaying] = useState(false);

  const processingSteps = [
    { key: 'starting', label: 'Starting', description: 'Getting ready' },
    { key: 'downloading', label: 'Downloading', description: 'Reading your file' },
    { key: 'extracting_audio', label: 'Extracting audio', description: 'Separating speech from the video' },
    { key: 'transcribing', label: 'Transcribing', description: 'Converting speech to text' },
    { key: 'detecting_speakers', label: 'Detecting speakers', description: 'Finding speaker turns in the audio' },
    { key: 'extracting', label: 'Extracting phrases', description: 'Finding the key phrases' },
    ...(renderGlb ? [{ key: 'rendering_model', label: 'Building the avatar', description: 'Animating the supported sentences' }] : []),
  ];

  // Polling effect
  useEffect(() => {
    if (!jobId || !isProcessing) return;

    const pollInterval = setInterval(async () => {
      try {
        const statusData = await getJobStatus(jobId);
        setStatus(statusData);

        if (statusData.status === 'done') {
          const resultData = await getResult(jobId);
          setResult(resultData);
          setIsProcessing(false);
          clearInterval(pollInterval);
        } else if (statusData.status === 'error') {
          setError(statusData.message || 'Processing failed');
          setIsProcessing(false);
          clearInterval(pollInterval);
        } else if (statusData.status === 'not_found') {
          setError('This job was not found. Please upload the video again.');
          setIsProcessing(false);
        }
      } catch (err) {
        setError(err.response?.data?.detail || 'Lost connection while checking progress. Please try again.');
        setIsProcessing(false);
      }
    }, 2500);

    return () => clearInterval(pollInterval);
  }, [jobId, isProcessing]);

  const handleFileSelect = async (file) => {
    if (isProcessing) return;
    setIsProcessing(true);
    setError(null);
    setResult(null);
    setStatus(null);

    try {
      const response = renderGlb
        ? await processVideoGlb(file, null)
        : await processVideo(file, null);

      setJobId(response.job_id);
      window.history.replaceState({}, '', link(`/process?job=${encodeURIComponent(response.job_id)}`));
      setIsProcessing(true);
      setStatus({ status: 'processing', step: 'starting', message: 'Starting...' });
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to start processing');
      setIsProcessing(false);
    }
  };

  const handleUrlSubmit = async (url) => {
    setError(null);
    setResult(null);
    setStatus(null);

    try {
      const response = renderGlb
        ? await processVideoGlb(null, url)
        : await processVideo(null, url);

      setJobId(response.job_id);
      setIsProcessing(true);
      setStatus({ status: 'processing', step: 'starting', message: 'Starting...' });
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to start processing');
    }
  };

  const handleReset = () => {
    window.history.replaceState({}, '', link('/process'));
    setJobId(null);
    setStatus(null);
    setResult(null);
    setError(null);
    setIsProcessing(false);
    setMediaTime(0);
    setMediaDuration(0);
    setMediaPlaying(false);
  };

  const getCurrentStepIndex = () => {
    if (!status) return 0;
    return Math.max(0, processingSteps.findIndex(s => s.key === status.step));
  };

  const isGlbResult = Boolean(result?.glb_url);
  const plan = result?.grammar_plan || result?.animation?.grammar_plan;
  const planTimeline = <DiscourseTimeline plan={plan} mediaTime={mediaTime} speakerDetection={result?.speaker_detection}
    onSeek={result?.video_source?.type === 'upload' && mediaDuration > 0 ? time => {
      if (mediaRef.current) mediaRef.current.currentTime = time;
    } : undefined} />;
  const currentWord = result?.animation?.timeline?.find(item => mediaTime >= item.source_start && mediaTime < item.source_end);
  const isReferencePreview = result?.render_status === 'reference_preview';
  const isComponentPreview = result?.render_status === 'component_preview';
  const faceCues = useMemo(() => isReferencePreview || isComponentPreview
    ? (plan?.clauses || []).flatMap(clause => clause.nonmanuals || []).filter(cue => cue.curve)
    : [], [isReferencePreview, isComponentPreview, plan]);
  const activeFaceCue = faceCues.find(cue => mediaTime >= cue.source_start && mediaTime < cue.source_end);
  const isSentencePreview = result?.render_status === 'sentence_preview';
  const showsSigningLocations = result?.animation?.timeline?.some(unit => unit.signing_target);
  const signingLocations = [...(plan?.discourse?.signing_space?.locations || [])]
    .sort((a, b) => b.bearing - a.bearing);
  const signingTarget = currentWord?.signing_target;

  return (
    <div className="wrap min-h-[70vh] py-10 lg:py-14">
      <div>
        {/* Main States */}
        {!isProcessing && !result ? (
          // Upload State
          <div className="grid items-start gap-10 lg:grid-cols-[1fr_1.15fr] lg:gap-16">
            <div>
              <h1>Turn a video into signing</h1>
              <p className="mt-4 max-w-[34rem] text-lg">
                Upload a short clip in English. Signify writes the transcript, plans each sentence in ISL, and lines it all up with your video.
              </p>
              <label className="mt-7 flex max-w-[30rem] cursor-pointer items-start gap-3 rounded-lg bg-mist p-4">
                <input type="checkbox" className="mt-1 shrink-0" checked={renderGlb} onChange={event => setRenderGlb(event.target.checked)} />
                <span>
                  <span className="block font-semibold">Build an avatar preview</span>
                  The avatar signs the sentences it supports, in time with the video. This takes longer.
                </span>
              </label>
              <p className="mt-6">
                No video? <a href={link('/library')} onClick={event => goTo(event, '/library', 'library')} className="text-link">Try the sign library</a>, which needs no API key.
              </p>
            </div>
            <div>
              <UploadZone
                allowYoutube={false}
                onFileSelect={handleFileSelect}
                onUrlSubmit={handleUrlSubmit}
                isLoading={isProcessing}
              />
              {error && <p role="alert" className="mt-5 rounded-lg bg-red-50 px-4 py-3 font-medium text-red-800">{error}</p>}
            </div>
          </div>
        ) : isProcessing ? (
          // Processing State
          <div className="grid items-start gap-10 lg:grid-cols-[1fr_1.15fr] lg:gap-16">
            <div>
              <h1>Working on your video</h1>
              <p className="mt-4 max-w-[34rem] text-lg">This usually takes 1 to 3 minutes. Keep this page open, or come back to the same link later.</p>
              <div className="mt-8 h-3 max-w-[34rem] overflow-hidden rounded-full bg-gray-100" role="progressbar" aria-label="Overall progress"
                aria-valuemin={0} aria-valuemax={processingSteps.length} aria-valuenow={getCurrentStepIndex()}>
                <div className="h-full bg-teal-700 transition-all duration-500" style={{ width: `${((getCurrentStepIndex() + 1) / processingSteps.length) * 100}%` }} />
              </div>
              <p className="mt-2 font-semibold">Step {getCurrentStepIndex() + 1} of {processingSteps.length}</p>
            </div>
            <Stepper steps={processingSteps} currentStep={getCurrentStepIndex()} />
          </div>
        ) : (
          // Results State
          <div>
            <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
              <h1>Your video, planned in ISL</h1>
              <Button onClick={handleReset} variant="secondary"><RotateCcw size={18} /> Use another video</Button>
            </div>
            <div className="mb-8 max-w-[56rem] space-y-1 rounded-lg bg-amber-100 px-5 py-4" role="status">
              <p>These sentence plans cover simple grammar only and need review by a fluent ISL signer.</p>
              <p>Timing is estimated for each clause. When a sentence needs something Signify cannot sign yet, it is marked instead of silently losing meaning.</p>
              {result.is_demo && <p className="font-bold">Demo data: this transcript is a fixed sample, not speech from your recording.</p>}
              {result.render_status === 'failed' && <p className="font-bold">Avatar unavailable: {result.render_error}. Your transcript is still available below.</p>}
              {result.planning_error && <p className="font-bold">{result.planning_error} Your transcript is available below.</p>}
            </div>
            {plan?.discourse
              ? <details className="mb-4"><summary className="text-link">Full grammar analysis</summary><GrammarPlan plan={plan} /></details>
              : <GrammarPlan plan={plan} />}
            {isGlbResult ? (
              // GLB Results
              <div className="space-y-6">
                {/* Original video and 3D Avatar Side-by-Side */}
                <div className="grid grid-cols-1 items-start lg:grid-cols-2 gap-6">
                  <Card>
                    <h2 className="mb-4 text-2xl">
                      Original video
                    </h2>
                    <div className="bg-ink rounded-lg overflow-hidden">
                      <VideoPlayer result={result} jobId={result.job_id} mediaRef={mediaRef} onTimeUpdate={event => setMediaTime(event.currentTarget.currentTime)} onLoadedMetadata={event => setMediaDuration(event.currentTarget.duration)} onPlaybackChange={setMediaPlaying} />
                    </div>
                  </Card>

                  <Card>
                    <h2 className="mb-4 text-2xl">
                      {isComponentPreview ? 'Partial signing preview' : isReferencePreview ? 'Signing-space preview' : isSentencePreview ? 'Supported sentence preview' : 'Signing avatar'}
                    </h2>
                    {isComponentPreview && <p className="mb-3 text-sm text-gray-700">
                      Supported phrases and resolved pointing. The hands rest during missing phrases.
                      Slow playback to inspect short phrases. Signer review is pending.
                    </p>}
                    {isReferencePreview && <p className="mb-3 text-sm text-gray-700">
                      {faceCues.length > 0
                        ? 'Resolved pointing and experimental face and head cues on the female avatar. Full sentence signing is pending.'
                        : 'Resolved pronoun references only. The avatar rests between previews.'}
                    </p>}
                    {activeFaceCue && <p className="mb-2 text-sm text-gray-700">Face and head cue · {activeFaceCue.scope}</p>}
                    {isSentencePreview && <p className="mb-3 text-sm text-gray-700">
                      Supported sentences with resolved pointing. The avatar rests during the other sentences.
                    </p>}
                      <div className="">
                        <SigningAvatar url={previewGlb(result.job_id, result.generated_at)} motionUrl={result.animation?.motion_profile ? previewMotion(result.job_id) : null} mediaRef={mediaRef} timeline={result.animation?.timeline} fps={result.animation?.fps} faceCues={faceCues} />
                    </div>
                    {showsSigningLocations && <div className="mt-3 space-y-2 text-sm">
                      <p>{signingTarget
                        ? `${signingTarget.speaker} · ${currentWord.word.toUpperCase()} → ${signingTarget.members.map(member => member.label).join(' and ')}`
                        : 'No active reference'}</p>
                      <ul aria-label="Signing locations from viewer left to right" className="flex flex-wrap gap-2">
                        {signingLocations.map(location => <li key={location.id}
                          className={`rounded border px-2 py-1 ${signingTarget?.members.some(member => member.id === location.id) ? 'border-teal-700 bg-teal-50 font-semibold' : 'border-gray-200'}`}>
                          {location.label}
                        </li>)}
                      </ul>
                    </div>}
                  </Card>
                </div>
                {planTimeline}

                <Card>
                  <p className="font-semibold">Use the video controls to play, pause, or seek both views.</p>
                  <div className="flex items-center gap-4 my-3">
                    <Button onClick={async () => {
                      if (!mediaRef.current) return;
                      if (mediaPlaying) mediaRef.current.pause();
                      else {
                        try { await mediaRef.current.play(); }
                        catch { setError('Playback could not start. Try the video controls.'); }
                      }
                    }}>{mediaPlaying ? 'Pause both' : 'Play both'}</Button>
                    <input type="range" aria-label="Playback position" min="0" max={mediaDuration || 0} step="0.1" value={mediaTime} disabled={!mediaDuration} className="flex-1" onChange={event => {
                      const time = Number(event.target.value);
                      if (mediaRef.current) mediaRef.current.currentTime = time;
                      setMediaTime(time);
                    }} />
                    <span>{mediaTime.toFixed(1)} / {mediaDuration.toFixed(1)} s</span>
                  </div>
                  {isComponentPreview && <label className="flex items-center gap-2 text-sm mb-3">
                    Playback speed
                    <select className="rounded border p-1" defaultValue="1" onChange={event => {
                      if (mediaRef.current) mediaRef.current.playbackRate = Number(event.target.value);
                    }}>
                      <option value="1">1×</option>
                      <option value="0.5">0.5×</option>
                      <option value="0.25">0.25×</option>
                    </select>
                  </label>}
                  {error && <p role="alert">{error}</p>}
                  <p>Current word: {currentWord?.word || '—'} {currentWord?.unsupported ? '(unsupported — avatar resting)' : ''}</p>
                  <p>Missing motions: {(plan?.missing_motions ?? result.animation?.signs_missing ?? []).join(', ') || 'None'}</p>
                </Card>

                <Card>
                  <h2 className="mb-4 text-2xl">
                    Transcript
                  </h2>
                  <div className="max-h-64 overflow-y-auto">
                    <p className="max-w-[46rem] text-lg leading-relaxed whitespace-pre-wrap">
                      {result.transcript}
                    </p>
                  </div>
                </Card>

                <Card>
                  <h2 className="mb-4 text-2xl">
                    Key phrases
                  </h2>
                  <div className="space-y-2 max-h-64 overflow-y-auto">
                    {result.key_units?.slice(0, 20).map((unit, index) => (
                      <div
                        key={index}
                        className="flex items-center justify-between border-b border-line py-2.5"
                      >
                        <span className="font-medium text-gray-900">
                          {unit.text}
                        </span>
                        <span className="tabular-nums text-gray-700">
                          {(unit.importance * 100).toFixed(0)}%
                        </span>
                      </div>
                    ))}
                  </div>
                </Card>

                {/* Downloads */}
                {result.animation?.motion_profile && <div className="flex flex-wrap gap-6 [&_a]:font-semibold [&_a]:underline">
                  <a href={previewMotion(result.job_id)} download={`${result.job_id}.motion.json`}>Download motion JSON</a>
                  <a href="/avatars/pixiv-female.vrm" download>Download avatar VRM</a>
                </div>}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <a
                    href={downloadTranscript(result.job_id)}
                    download
                    className="btn btn-secondary"
                  >
                    <Download size={20} />
                    Download transcript
                  </a>
                  <a
                    href={downloadGlb(result.job_id)}
                    download
                    className="btn btn-secondary"
                  >
                    <Download size={20} />
                    Download avatar GLB
                  </a>
                  <a
                    href={downloadResult(result.job_id)}
                    download
                    className="btn btn-secondary"
                  >
                    <Download size={20} />
                    Download JSON
                  </a>
                </div>
              </div>
            ) : (
              // Text Results
              <div className="space-y-6">
                <Card>
                  <h2 className="mb-4 text-2xl">
                    Original video
                  </h2>
                  <div className="bg-ink rounded-lg overflow-hidden">
                    <VideoPlayer result={result} jobId={result.job_id} mediaRef={mediaRef}
                      onTimeUpdate={event => setMediaTime(event.currentTarget.currentTime)}
                      onLoadedMetadata={event => setMediaDuration(event.currentTarget.duration)} />
                  </div>
                </Card>
                {planTimeline}

                <Card>
                  <h2 className="mb-4 text-2xl">
                    Transcript
                  </h2>
                  <div className="max-h-96 overflow-y-auto">
                    <p className="max-w-[46rem] text-lg leading-relaxed whitespace-pre-wrap">
                      {result.transcript}
                    </p>
                  </div>
                </Card>

                <Card>
                  <h2 className="mb-4 text-2xl">
                    Key phrases
                  </h2>
                  <div className="space-y-2 max-h-96 overflow-y-auto">
                    {result.key_units?.slice(0, 20).map((unit, index) => (
                      <div
                        key={index}
                        className="flex items-center justify-between border-b border-line py-2.5"
                      >
                        <span className="font-medium text-gray-900">
                          {unit.text}
                        </span>
                        <span className="tabular-nums text-gray-700">
                          {(unit.importance * 100).toFixed(0)}%
                        </span>
                      </div>
                    ))}
                  </div>
                </Card>

                {/* Downloads */}
                <div className="flex flex-wrap gap-4">
                  <a
                    href={downloadTranscript(result.job_id)}
                    download
                    className="btn btn-primary"
                  >
                    <Download size={20} />
                    Download transcript
                  </a>
                  <a
                    href={downloadResult(result.job_id)}
                    download
                    className="btn btn-secondary"
                  >
                    <Download size={20} />
                    Download JSON
                  </a>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
