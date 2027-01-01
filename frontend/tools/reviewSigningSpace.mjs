import assert from 'node:assert/strict';
import fs from 'node:fs';
import { MathUtils, Quaternion, Vector3 } from 'three';
import { animationTimeAt, faceCueAt } from '../src/animationTiming.mjs';
import { VRMSigningRig } from '../src/avatar/vrmSigningRig.mjs';
import { skeletonFromVrm } from './vrmSkeleton.mjs';

const real = process.argv.includes('--real');
const folder = new URL(real ? '../../data/speaker-review/' : '../../data/signing-space-review/', import.meta.url);
const requestedJob = process.argv.find(arg => arg.startsWith('--job='))?.slice('--job='.length);
const job = requestedJob || (real ? 'speaker-groups' : 'three-speaker-signing-space');
const read = suffix => JSON.parse(fs.readFileSync(new URL(`${job}${suffix}`, folder)));
const result = read('.json');
const profile = read('.motion.json');
const { timeline, fps } = result.animation;
const cues = real ? result.grammar_plan.clauses.flatMap(clause => clause.nonmanuals || []).filter(cue => cue.curve) : [];
const avatar = fs.readFileSync(new URL('../public/avatars/pixiv-female.vrm', import.meta.url));
const rig = new VRMSigningRig(skeletonFromVrm(avatar), profile, { timeline });

function checkPossessiveTransitions() {
  const fingers = Object.entries(rig.nodes).filter(([name]) => /^right(Thumb|Index|Middle|Ring|Little)/.test(name));
  for (const [index, unit] of timeline.entries()) {
    if (!['my', 'husband'].includes(unit.word)) continue;
    const next = timeline[index + 1];
    assert.ok(['husband', 'home'].includes(next.word));
    assert.equal(next.transition, 'candidate_active_pose_bridge');
    const previous = new Map();
    const peaks = { approach: 0, hold: 0, release: 0 };
    const start = timeline[index - 1].motion_end_frame;
    for (let frame = start; frame <= next.start_frame; frame++) {
      rig.apply(frame / fps);
      const phase = frame < unit.start_frame ? 'approach' : frame <= unit.motion_end_frame ? 'hold' : 'release';
      for (const [name, node] of fingers) {
        const rotation = node.getWorldQuaternion(new Quaternion());
        assert.ok(rotation.toArray().every(Number.isFinite));
        if (previous.has(name)) {
          peaks[phase] = Math.max(peaks[phase], MathUtils.radToDeg(rotation.angleTo(previous.get(name))));
        }
        previous.set(name, rotation);
      }
    }
    const label = `${unit.word.toUpperCase()} → ${next.word.toUpperCase()}`;
    assert.ok(Math.max(...Object.values(peaks)) < 40, `${label} ${JSON.stringify(peaks)}`);
    const time = unit.source_end;
    assert.ok(Math.abs(animationTimeAt(time, timeline, fps) * fps - next.start_frame) < 1e-6);
    console.log(`${label} at ${time}s, peak degrees per frame`, peaks);
  }
}

function checkHusbandAtVideoTime() {
  const unit = timeline.find(u => u.word === 'husband');
  const sample = phase => {
    const progress = (phase - unit.motion_phase_start) / (unit.motion_phase_end - unit.motion_phase_start);
    const frame = unit.start_frame + progress * (unit.motion_end_frame - unit.start_frame);
    const time = unit.source_start + (unit.source_end - unit.source_start) *
      (frame - unit.start_frame) / (unit.end_frame - unit.start_frame);
    assert.ok(time > unit.source_start && time < unit.source_end);
    rig.apply(animationTimeAt(time, timeline, fps), faceCueAt(time, cues));
    return time;
  };
  const gap = () => rig.tip('rightThumbDistal').distanceTo(rig.tip('rightIndexDistal'));
  sample(.12);
  const open = gap();
  const lipTime = sample(.18);
  const closed = gap();
  const center = rig.nodes.head.worldToLocal(rig.tip('rightIndexDistal').lerp(rig.tip('rightThumbDistal'), .5));
  assert.ok(open > .03 && closed < .018 && center.distanceTo(new Vector3(-.027, .012, .11)) < .012);
  const meetTime = sample(.46);
  const meet = rig.tip('rightMiddleDistal').sub(rig.tip('leftMiddleDistal'));
  assert.ok(meet.x > .05 && meet.y > 0 && meet.y < .015 && Math.abs(meet.z) < .015);
  sample(.18);
  assert.ok(Math.abs(gap() - closed) < 1e-6);
  console.log('HUSBAND lip and meet', {lipTime, meetTime, open, closed, meet: meet.toArray()});
}

function checkHomeAtVideoTime() {
  const homes = timeline.filter(unit => unit.word === 'home');
  assert.equal(homes.length, 2);
  for (const unit of homes) {
    const previous = timeline[timeline.indexOf(unit) - 1];
    assert.equal(previous.source_end, unit.source_start);
    assert.equal(unit.transition, 'candidate_active_pose_bridge');
    const times = [];
    for (const phase of [.40, .50, .60]) {
      const fraction = (phase - unit.motion_phase_start) / (unit.motion_phase_end - unit.motion_phase_start);
      const frame = unit.start_frame + fraction * (unit.motion_end_frame - unit.start_frame);
      const time = unit.source_start + (unit.source_end - unit.source_start) *
        (frame - unit.start_frame) / (unit.end_frame - unit.start_frame);
      const motion = animationTimeAt(time, timeline, fps);
      assert.ok(Math.abs(motion * fps - frame) < 1e-6);
      rig.apply(motion, faceCueAt(time, cues));
      const left = rig.tip('leftMiddleDistal'), right = rig.tip('rightMiddleDistal');
      const leftSlope = left.clone().sub(rig.nodes.leftHand.getWorldPosition(new Vector3())).setZ(0);
      const rightSlope = right.clone().sub(rig.nodes.rightHand.getWorldPosition(new Vector3())).setZ(0);
      const angle = MathUtils.radToDeg(leftSlope.angleTo(rightSlope));
      assert.ok(angle > 60 && angle < 66, `HOME roof angle ${angle}`);
      assert.ok(left.x > right.x && left.distanceTo(right) < .009, 'HOME tips must approach without crossing');
      assert.ok(Math.abs(left.z-right.z) < .003, 'HOME tips must align in depth');
      assert.ok(rig.tip('leftIndexDistal').distanceTo(rig.tip('rightIndexDistal')) < .015);
      times.push(time.toFixed(3));
    }
    console.log(`${previous.word.toUpperCase()} → HOME at ${unit.source_start}s, roof checked at ${times.join(', ')}s`);
  }
}
const expected = real ? [
  ['Speaker 3', 'they', ['these computers']], ['Speaker 3', 'we', ['Speaker 3', 'my girlfriends']],
] : [
  ['Asha', 'they', ['Dev', 'Maya']], ['Maya', 'he', ['Dev']], ['Dev', 'she', ['Maya']],
  ['Maya', 'we', ['Dev', 'Maya']], ['Dev', 'they', ['Asha', 'Maya']], ['Asha', 'we', ['Asha', 'Maya']],
];
const points = real ? [timeline.find(unit => unit.word === 'they'),
  ...timeline.filter(unit => unit.word === 'we' && (result.render_status === 'component_preview' ||
    unit.signing_target.mention.text.toLowerCase() === 'we')).slice(0, result.render_status === 'component_preview' ? 4 : 1)]
  : timeline.filter(unit => unit.signing_target);
assert.equal(points.length, result.render_status === 'component_preview' ? 5 : expected.length);
assert.ok(points.every(Boolean));
if (real) {
  assert.ok(['reference_preview', 'component_preview'].includes(result.render_status));
  assert.equal(new Set(result.speaker_detection.turns.map(turn => turn.speaker)).size, 3);
  if (result.render_status === 'component_preview') {
    checkPossessiveTransitions();
    checkHusbandAtVideoTime();
    checkHomeAtVideoTime();
    const clause = result.grammar_plan.clauses.find(c => c.features.clause_type === 'temporal_frame');
    const parts = timeline.filter(unit => unit.grammar_clause_id === clause.id);
    assert.deepEqual(parts.map(unit => unit.word),
      'my husband home we play we food bring we all my home meet we leave'.split(' '));
    for (const [i, unit] of parts.entries()) {
      const part = clause.structure[unit.component_index];
      assert.ok(unit.source_start >= part.source_start && unit.source_end <= part.source_end);
      assert.ok(!i || parts[i-1].source_end <= unit.source_start);
      assert.equal(Boolean(unit.transition), i > 0 && parts[i-1].component_index === unit.component_index);
      if (unit.word === 'we') {
        assert.deepEqual(unit.signing_target.members.map(m => m.label), expected[1][2]);
      }
      const clock = (unit.source_start + unit.source_end) / 2;
      const motion = animationTimeAt(clock, timeline, fps);
      assert.ok(motion * fps > unit.start_frame && motion * fps < unit.end_frame);
      rig.apply(motion, faceCueAt(clock, cues));
      assert.ok(rig.tip('rightIndexDistal').toArray().every(Number.isFinite));
    }
    const gap = clause.structure.find(part => part.candidate_gloss.includes('DROP OFF'));
    const rest = animationTimeAt(gap.source_start, timeline, fps);
    assert.equal(animationTimeAt(gap.source_end, timeline, fps), rest);
    console.log(`${parts.length} signs in ${new Set(parts.map(u => u.component_index)).size} timed components. DROP OFF held at rest.`);
  }
} else {
  assert.equal(result.render_status, 'sentence_preview');
  assert.equal(timeline.length, 18);
}
const report = points.map((unit, index) => {
  const { speaker, members, bearings } = unit.signing_target;
  assert.deepEqual([speaker, unit.word, members.map(member => member.label)], expected[real && index > 0 ? 1 : index]);
  const phases = { he: [.59], she: [.59], we: [.83], they: [.37, .65] }[unit.word];
  const samples = phases.map((phase, i) => {
    const fraction = (phase - unit.motion_phase_start) / (unit.motion_phase_end - unit.motion_phase_start);
    assert.ok(fraction >= 0 && fraction <= 1, `${unit.word}: pointing phase was cropped out`);
    const frame = unit.start_frame + fraction * (unit.motion_end_frame - unit.start_frame);
    const time = unit.source_start + (unit.source_end - unit.source_start) *
      (frame - unit.start_frame) / (unit.end_frame - unit.start_frame);
    rig.apply(animationTimeAt(time, timeline, fps), faceCueAt(time, cues));
    const base = rig.nodes.rightIndexProximal.getWorldPosition(new Vector3());
    const direction = rig.tip('rightIndexDistal').sub(base).normalize();
    const actual = Math.atan2(-direction.x, direction.z);
    const target = bearings[i];
    assert.ok(Math.abs(actual - target) < .23,
      `${speaker} ${unit.word} at ${time}: angle ${actual.toFixed(2)}, expected ${target}`);
    return { time: +time.toFixed(2), target, actual: +actual.toFixed(2) };
  });
  return { speaker, pronoun: unit.word, members: members.map(member => member.label), samples };
});
assert.ok(report[0].samples[0].actual < report[0].samples[1].actual);
if (real) assert.notEqual(report[0].samples[0].target, report[1].samples[0].target);
else assert.ok(report[4].samples[0].actual > report[0].samples[0].actual + .2);
// Re-seeking after the last turn uses the same exact pose from the media clock.
const time = report[1].samples[0].time;
const sample = () => {
  rig.apply(animationTimeAt(time, timeline, fps), faceCueAt(time, cues));
  return rig.tip('rightIndexDistal');
};
const first = sample();
rig.apply(profile.duration);
assert.ok(first.distanceTo(sample()) < 1e-8);
for (const cue of cues) {
  const time = (cue.source_start + cue.source_end) / 2;
  const motionTime = animationTimeAt(time, timeline, fps);
  const face = faceCueAt(time, cues);
  assert.ok(face.brow > 0 && Math.abs(face.pitch) > 0);
  rig.apply(motionTime);
  const baseline = rig.nodes.head.quaternion.clone();
  rig.apply(motionTime, face);
  assert.ok(Math.abs(baseline.angleTo(rig.nodes.head.quaternion) - Math.abs(face.pitch)) < 1e-6);
  assert.equal(faceCueAt(cue.source_end, [cue]), undefined);
  rig.apply(motionTime);
  assert.ok(baseline.angleTo(rig.nodes.head.quaternion) < 1e-6);
  console.log(`${cue.kind}: ${cue.source_start}–${cue.source_end}s, verified head modulation and release`);
}
console.log(JSON.stringify(report, null, 2));
