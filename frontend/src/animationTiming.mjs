// Warp animation intervals to monotonic output intervals. Grammar plans allocate
// these by clause; original token spans may be reordered and are provenance only.
// Gaps hold the previous pose; seeking and playback rate follow the media clock.
export function animationTimeAt(time, timeline = [], fps = 30) {
  let held = 0;
  for (const item of timeline) {
    const start = item.start_frame / fps;
    const end = item.end_frame / fps;
    if (time < item.source_start) return held;
    if (time < item.source_end) {
      const fraction = (time - item.source_start) / (item.source_end - item.source_start);
      return start + fraction * (end - start);
    }
    held = end;
  }
  return held;
}

export function faceCueAt(time, cues) {
  const cue = cues.find(item => item.curve && time >= item.source_start && time < item.source_end);
  if (!cue) return undefined;
  const phase = (time - cue.source_start) / (cue.source_end - cue.source_start);
  const end = cue.curve.findIndex(([point]) => point > phase);
  if (end < 1) return undefined;
  const [lo, browLo, pitchLo] = cue.curve[end - 1];
  const [hi, browHi, pitchHi] = cue.curve[end];
  const weight = (phase - lo) / (hi - lo);
  const blend = weight * weight * (3 - 2 * weight);
  return { brow: browLo + blend * (browHi - browLo), pitch: pitchLo + blend * (pitchHi - pitchLo) };
}
