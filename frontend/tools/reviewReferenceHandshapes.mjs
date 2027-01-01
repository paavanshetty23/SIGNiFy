import assert from 'node:assert/strict';
import fs from 'node:fs';
import { MathUtils, Quaternion, Vector3 } from 'three';
import { VRMSigningRig } from '../src/avatar/vrmSigningRig.mjs';
import { skeletonFromVrm } from './vrmSkeleton.mjs';

const exports = new URL('../../data/vocabulary-review/', import.meta.url);
const avatar = fs.readFileSync(new URL('../public/avatars/pixiv-female.vrm', import.meta.url));
const words = process.argv.length > 2 ? process.argv.slice(2) : ['see', 'love', 'he', 'she', 'we', 'they'];
const report = {};
for (const word of words) {
  const read = suffix => JSON.parse(fs.readFileSync(new URL(`${word}.${suffix}.json`, exports)));
  const profile = read('motion');
  const { timeline, frame_count: frameCount } = read('metadata');
  assert.equal(timeline[0].word, word);
  assert.equal(profile.frames.length, frameCount);
  const rig = new VRMSigningRig(skeletonFromVrm(avatar), profile, { timeline });
  const previous = new Map();
  let fingerStep = 0;
  for (let frame = 1; frame <= frameCount; frame++) {
    rig.apply(frame / profile.fps);
    for (const [bone, node] of Object.entries(rig.nodes)) {
      if (!/Thumb|Index|Middle|Ring|Little/.test(bone)) continue;
      const rotation = node.getWorldQuaternion(new Quaternion());
      assert.ok(rotation.toArray().every(Number.isFinite), `${word}: ${bone} at frame ${frame}`);
      if (previous.has(bone)) fingerStep = Math.max(fingerStep, MathUtils.radToDeg(rotation.angleTo(previous.get(bone))));
      previous.set(bone, rotation);
    }
  }
  assert.ok(fingerStep < 50, `${word}: ${fingerStep.toFixed(1)}° finger rotation in one frame`);
  report[word] = { frames: frameCount, fingerStepDeg: +fingerStep.toFixed(1) };

  const unit = timeline[0];
  const seek = phase => rig.apply((unit.start_frame + phase * (unit.motion_end_frame - unit.start_frame)) / profile.fps);
  const position = bone => rig.nodes[bone].getWorldPosition(new Vector3());
  if (word === 'husband') {
    const tip = finger => rig.nodes.head.worldToLocal(rig.tip('right' + finger + 'Distal'));
    seek(.12);
    const open = tip('Index').distanceTo(tip('Thumb'));
    seek(.18);
    const index = tip('Index'), thumb = tip('Thumb');
    const closed = index.distanceTo(thumb);
    const center = index.clone().lerp(thumb, .5);
    assert.ok(open > .03 && closed < .018, 'HUSBAND needs a distinct thumb and index closure');
    assert.ok(center.distanceTo(new Vector3(-.027, .012, .11)) < .012, 'Missed the upper lip');
    seek(.28);
    const separation = position('rightHand').y - position('leftHand').y;
    seek(.46);
    const right = rig.tip('rightMiddleDistal'), left = rig.tip('leftMiddleDistal');
    const overlap = right.x - left.x;
    const gap = right.y - left.y;
    assert.ok(separation > .10 && overlap > .05 && gap > 0 && gap < .015, 'HUSBAND hands must meet horizontally');
    assert.ok(Math.abs(right.z - left.z) < .015, 'HUSBAND hands are separated in depth');
    report[word].thumbIndexMm = [open, closed].map(v => Math.round(1000*v));
    report[word].middleFingertipsMm = {overlap: Math.round(overlap*1000), verticalGap: Math.round(gap*1000)};
  }
  if (word === 'see') {
    const holds = [.37, .50, .63].map(phase => {
      seek(phase);
      const wrist = position('rightHand');
      const index = rig.tip('rightIndexDistal');
      const middle = rig.tip('rightMiddleDistal');
      const ring = rig.tip('rightRingDistal');
      return { spread: index.distanceTo(middle), reach: index.distanceTo(wrist) - ring.distanceTo(wrist), depth: index.z };
    });
    assert.ok(holds.every(pose => pose.spread > .028 && pose.reach > .026), JSON.stringify(holds));
    assert.ok(holds[2].depth - holds[0].depth > .10, JSON.stringify(holds));
    report.see.vSpreadMm = holds.map(pose => Math.round(pose.spread * 1000));
    report.see.forwardTravelMm = Math.round((holds[2].depth - holds[0].depth) * 1000);
  }
  if (word === 'love') {
    seek(.48);
    const left = position('leftHand'), right = position('rightHand');
    const center = position('chest');
    assert.ok(left.x < center.x && right.x > center.x, 'LOVE wrists must cross the torso midline');
    assert.ok(right.z - left.z > .015, 'LOVE right wrist must lead in depth');
    for (const side of ['left', 'right']) {
      const base = position(side + 'IndexProximal');
      assert.ok(rig.tip(side + 'IndexDistal').distanceTo(base) < .06, 'LOVE index should remain folded');
    }
    report.love.wristDepthOffsetMm = Math.round((right.z - left.z) * 1000);
  }
  if (['he', 'she', 'they'].includes(word)) {
    const phases = { he: [.54], she: [.58], they: [.36, .47, .62] }[word];
    const directions = phases.map(phase => {
      seek(phase);
      const index = rig.tip('rightIndexDistal');
      const wrist = position('rightHand');
      const middle = rig.tip('rightMiddleDistal');
      assert.ok(index.distanceTo(wrist) - middle.distanceTo(wrist) > .025,
        `${word}: only the index should be extended at phase ${phase}`);
      return index.sub(position('rightIndexProximal')).normalize();
    });
    if (word === 'he') assert.ok(directions[0].x > .4, 'HE should point across the performer');
    if (word === 'she') assert.ok(directions[0].x < -.35, 'SHE should point to the performer’s right');
    if (word === 'they') {
      assert.ok(directions[0].x > .45 && directions[2].x > .45 && directions[1].z > directions[0].z + .20,
        'THEY should sweep from across the torso through a more forward point and return');
    }
    report[word].pointDirections = directions.map(direction => direction.toArray().map(n => +n.toFixed(2)));
  }
  if (word === 'we') {
    seek(.32);
    const open = position('leftHand').distanceTo(position('rightHand'));
    seek(.51);
    const closed = position('leftHand').distanceTo(position('rightHand'));
    assert.ok(open - closed > .15 && closed < .12, 'WE should bring both hands together at the chest');
    report.we.wristSeparationMm = [open, closed].map(distance => Math.round(distance * 1000));
  }
}
console.log(JSON.stringify(report, null, 2));
