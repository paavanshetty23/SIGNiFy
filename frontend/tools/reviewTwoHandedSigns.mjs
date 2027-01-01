import assert from 'node:assert/strict';
import fs from 'node:fs';
import { Quaternion, Vector3, MathUtils } from 'three';
import { VRMSigningRig } from '../src/avatar/vrmSigningRig.mjs';
import { skeletonFromVrm } from './vrmSkeleton.mjs';

const folder = new URL('../../data/two-handed-review/', import.meta.url);
const bytes = fs.readFileSync(new URL('../public/avatars/pixiv-female.vrm', import.meta.url));
const CASES = [
  'sorry', 'help', 'happy', 'friend', 'home', 'school', 'sleep', 'fine',
  's_happy_fine', 's_friend_home', 's_school_sleep',
];
const PHASES = {
  sorry: 0.50, help: 0.45, happy: 0.54, friend: 0.50,
  home: 0.50, school: 0.38, sleep: 0.50, fine: 0.58,
};

const report = {};
for (const name of CASES) {
  const read = suffix => JSON.parse(fs.readFileSync(new URL(name + suffix, folder)));
  const profile = read('.motion.json');
  const { timeline } = read('.metadata.json');
  const rig = new VRMSigningRig(skeletonFromVrm(bytes), profile, { timeline });

  let armStep = 0, fingerStep = 0;
  const previous = new Map();
  for (let frame = 1; frame <= profile.frames.length; frame++) {
    rig.apply(frame / profile.fps);
    for (const [bone, node] of Object.entries(rig.nodes)) {
      const rotation = node.getWorldQuaternion(new Quaternion());
      assert.ok(rotation.toArray().every(Number.isFinite), `${name}:${bone}`);
      if (previous.has(bone)) {
        const step = MathUtils.radToDeg(rotation.angleTo(previous.get(bone)));
        if (/Arm$|Hand$/.test(bone)) armStep = Math.max(armStep, step);
        if (/Thumb|Index|Middle|Ring|Little/.test(bone)) fingerStep = Math.max(fingerStep, step);
      }
      previous.set(bone, rotation);
    }
  }
  assert.ok(armStep < 42 && fingerStep < 50, `${name}: armStep=${armStep.toFixed(1)}, fingerStep=${fingerStep.toFixed(1)}`);

  const pos = n => rig.nodes[n].getWorldPosition(new Vector3());
  const rot = n => rig.nodes[n].getWorldQuaternion(new Quaternion());
  const palmN = s => new Vector3(0, 0, 1).applyQuaternion(
    rot(s + 'Hand').multiply(rig.targetRest[s + 'Hand'].rotation.clone().invert()).multiply(rig.palm[s]),
  );
  const mm = (a, b) => a.distanceTo(b) * 1000;

  const signs = {};
  for (const unit of timeline.filter(u => Object.hasOwn(PHASES, u.word))) {
    const start = unit.start_frame;
    const end = unit.motion_end_frame ?? unit.end_frame;
    const pStart = unit.motion_phase_start ?? 0;
    const pEnd = unit.motion_phase_end ?? 1;
    const frac = (PHASES[unit.word] - pStart) / (pEnd - pStart);
    rig.apply((start + frac * (end - start)) / profile.fps);

    const mid = mm(rig.tip('leftMiddleDistal'), rig.tip('rightMiddleDistal'));
    const idx = mm(rig.tip('leftIndexDistal'), rig.tip('rightIndexDistal'));
    const pinky = mm(rig.tip('leftLittleDistal'), rig.tip('rightLittleDistal'));
    const wrist = mm(pos('leftHand'), pos('rightHand'));
    const palmDot = palmN('left').dot(palmN('right'));
    const roll = MathUtils.radToDeg(rig.nodes.head.rotation.z);

    if (unit.word === 'sorry') {
      assert.ok(mid < 15 && idx < 15 && palmDot < -0.95, `${name} SORRY: mid=${mid} idx=${idx} palmDot=${palmDot}`);
      signs.sorry = { midMm: +mid.toFixed(1), idxMm: +idx.toFixed(1), palmDot: +palmDot.toFixed(2) };
    } else if (unit.word === 'school') {
      assert.ok(pinky < 15 && idx > 70 && palmDot > 0.95, `${name} SCHOOL: pinky=${pinky} idx=${idx} palmDot=${palmDot}`);
      signs.school = { pinkyMm: +pinky.toFixed(1), idxMm: +idx.toFixed(1), palmDot: +palmDot.toFixed(2) };
    } else if (unit.word === 'home') {
      const left = rig.tip('leftMiddleDistal'), right = rig.tip('rightMiddleDistal');
      const angle = MathUtils.radToDeg(left.clone().sub(pos('leftHand')).setZ(0)
        .angleTo(right.clone().sub(pos('rightHand')).setZ(0)));
      assert.ok(left.x > right.x && mid < 9 && idx < 15 && angle > 60 && angle < 66,
        `${name} HOME: mid=${mid} idx=${idx} angle=${angle}`);
      signs.home = { midMm: +mid.toFixed(1), idxMm: +idx.toFixed(1), roofDeg: +angle.toFixed(1) };
    } else if (unit.word === 'sleep') {
      assert.ok(mid < 15 && palmDot < -0.95 && roll < -18, `${name} SLEEP: mid=${mid} palmDot=${palmDot} roll=${roll}`);
      signs.sleep = { midMm: +mid.toFixed(1), palmDot: +palmDot.toFixed(2), headRollDeg: +roll.toFixed(1) };
    } else if (unit.word === 'fine') {
      const lRing = mm(rig.tip('leftThumbDistal'), rig.tip('leftIndexDistal'));
      const rRing = mm(rig.tip('rightThumbDistal'), rig.tip('rightIndexDistal'));
      assert.ok(lRing < 20 && rRing < 20 && palmDot > 0.95, `${name} FINE: lRing=${lRing} rRing=${rRing}`);
      signs.fine = { leftRingMm: +lRing.toFixed(1), rightRingMm: +rRing.toFixed(1), palmDot: +palmDot.toFixed(2) };
    } else if (unit.word === 'happy') {
      const lSpan = mm(rig.tip('leftIndexDistal'), rig.tip('leftLittleDistal'));
      const rSpan = mm(rig.tip('rightIndexDistal'), rig.tip('rightLittleDistal'));
      assert.ok(lSpan > 65 && rSpan > 65 && palmDot > 0.95, `${name} HAPPY: lSpan=${lSpan} rSpan=${rSpan}`);
      signs.happy = { leftSpanMm: +lSpan.toFixed(1), rightSpanMm: +rSpan.toFixed(1), palmDot: +palmDot.toFixed(2) };
    } else if (unit.word === 'help') {
      const rBase = pos('rightLittleProximal');
      const lPalm = pos('leftMiddleProximal');
      const gap = mm(rBase, lPalm);
      assert.ok(gap < 48 && wrist < 95, `${name} HELP: rBase->lPalm=${gap} wrist=${wrist}`);
      signs.help = { fistToPalmMm: +gap.toFixed(1), wristMm: +wrist.toFixed(1) };
    } else if (unit.word === 'friend') {
      assert.ok(wrist < 90, `${name} FRIEND: wrist=${wrist}`);
      signs.friend = { wristMm: +wrist.toFixed(1), palmDot: +palmDot.toFixed(2) };
    }
  }
  report[name] = { frames: profile.frames.length, armStep: +armStep.toFixed(1), fingerStep: +fingerStep.toFixed(1), signs };
}
fs.writeFileSync(new URL('geometry.json', folder), JSON.stringify(report, null, 2) + '\n');
console.log('TWO_HAND_VRM_QA_PASS');
console.log(JSON.stringify(report, null, 2));
