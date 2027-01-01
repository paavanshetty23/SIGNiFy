import { alignedMediaTime, clauseAtMediaTime } from '../discourseTiming.mjs';

const relationship = {
  reason: 'Gives a reason for the previous clause',
  result: 'Gives the result of the previous clause',
  contrast: 'Contrasts with the previous clause',
  sequence: 'Follows the previous clause in time',
  speaker_change: 'Speaker changed',
};

function clock(seconds) {
  const tenths = Math.round(seconds * 10);
  return `${Math.floor(tenths / 600)}:${((tenths % 600) / 10).toFixed(1).padStart(4, '0')}`;
}

export default function DiscourseTimeline({ plan, mediaTime, onSeek, speakerDetection }) {
  if (!plan?.discourse || !plan.clauses?.length) return null;
  const timed = plan.discourse.clock === 'video_estimate';
  const incoming = new Map(plan.discourse.relations.map(link => [link.to_clause, link]));
  const activeId = timed ? clauseAtMediaTime(plan.clauses, mediaTime)?.id : undefined;
  const alignedTime = alignedMediaTime(mediaTime);
  const currentSpeakers = timed
    ? [...new Set((speakerDetection?.turns || [])
        .filter(turn => alignedTime >= turn.start && alignedTime < turn.end)
        .map(turn => turn.speaker))]
    : [];
  const uncovered = timed ? speakerDetection?.uncovered_overlaps ?? [] : [];
  const references = new Map();
  for (const reference of plan.discourse.context?.references || []) {
    const id = reference.mention.clause_id;
    if (!references.has(id)) references.set(id, []);
    references.get(id).push(reference);
  }
  return <section aria-label="ISL plan timeline" className="card space-y-3 p-5 sm:p-6">
    <h2 className="text-2xl">ISL plan timeline</h2>
    {timed && <p className="text-base text-gray-600">Clause times follow transcription timestamps.</p>}
    {speakerDetection?.status === 'detected' && <p className="text-base text-gray-700">
      {currentSpeakers.length ? `Detected at playback position: ${currentSpeakers.join(' and ')}`
        : 'No detected speaker at the current playback position.'}
    </p>}
    {speakerDetection?.status === 'unavailable' && <p className="text-base text-gray-600">Automatic speaker detection was unavailable for this recording.</p>}
    {uncovered.length > 0 && <details className="text-base text-gray-700">
      <summary className="cursor-pointer font-medium">Overlapping speech without attributed transcript ({uncovered.length})</summary>
      <ul className="mt-2 space-y-1">
        {uncovered.map(({ start, end, speaker, overlaps }) => <li key={`${start}-${end}-${speaker}-${overlaps}`}>
          {onSeek ? <button type="button" className="underline text-teal-800" onClick={() => onSeek(start)}
            aria-label={`Jump to overlapping speech at ${clock(start)}`}>{clock(start)}</button> : clock(start)}
          {' '}{speaker} overlaps {overlaps}
        </li>)}
      </ul>
    </details>}
    <ol className="space-y-2">
      {plan.clauses.map(clause => {
        const link = incoming.get(clause.id);
        const active = clause.id === activeId;
        return <li key={clause.id} aria-current={active ? 'step' : undefined}
          className={`rounded-lg border p-3 ${active ? 'border-ink bg-mint' : 'border-line'}`}>
          <div className="flex gap-2 flex-wrap items-baseline text-base">
            {timed && (onSeek
              ? <button type="button" className="underline text-teal-800" aria-label={`Jump to clause ${clause.id+1} at ${clock(clause.source_start)}`} onClick={() => onSeek(clause.source_start)}>{clock(clause.source_start)}</button>
              : <span>{clock(clause.source_start)}</span>)}
            {clause.speaker && <span className="font-medium">{clause.speaker}</span>}
            {link && <span className="text-gray-600">{relationship[link.kind]}{link.marker && ` (“${link.marker.original}”)`}</span>}
          </div>
          <p className="font-medium">{clause.source_text}</p>
          {clause.gloss && <p className="text-xl font-bold">{clause.gloss}</p>}
          {references.has(clause.id) && <ul aria-label="Context references" className="mt-2 space-y-1 text-base">
            {references.get(clause.id).map(reference => <li key={reference.mention.char_start}>
              <span className="font-medium">“{reference.mention.text}”</span>
              {reference.status === 'supplied_speaker' && <span> refers to speaker {reference.speaker}.</span>}
              {reference.status === 'proposed' && <span> may refer to </span>}
              {reference.status === 'ambiguous' && <span> has multiple possible references: </span>}
              {reference.status === 'unresolved' && <span> needs context.</span>}
              {reference.candidates.map((candidate, index) => <span key={candidate.char_start}>
                {index > 0 && ' or '}
                {timed && onSeek
                  ? <button type="button" className="underline text-teal-800" aria-label={`Jump to evidence for ${reference.mention.text}: ${candidate.text}`}
                      onClick={() => onSeek(candidate.source_start)}>{candidate.text}</button>
                  : <span>{candidate.text}</span>}
              </span>)}
              {timed && onSeek && reference.signing_target && <button type="button" className="ml-2 underline text-teal-800"
                aria-label={`Jump to pronoun ${reference.mention.text} at ${clock(reference.mention.source_start)}`}
                onClick={() => onSeek(reference.mention.source_start)}>{clock(reference.mention.source_start)}</button>}
            </li>)}
          </ul>}
          {clause.review_status === 'needs_review' && <p className="text-base text-amber-900">
            {clause.issues[0]?.message || `Missing motions: ${clause.missing_motions.join(', ')}`}
          </p>}
        </li>;
      })}
    </ol>
  </section>;
}

