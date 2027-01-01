import assert from 'node:assert/strict';
import fs from 'node:fs';
import { Quaternion, Vector3, MathUtils } from 'three';
import { VRMSigningRig } from '../src/avatar/vrmSigningRig.mjs';
import calibration from '../src/avatar/pixivCalibration.json' with { type: 'json' };
import { skeletonFromVrm } from './vrmSkeleton.mjs';

const folder = new URL('../../data/vocabulary-review/', import.meta.url);
const bytes = fs.readFileSync(new URL('../public/avatars/pixiv-female.vrm', import.meta.url));
const report = {};
for (const name of ['eat', 'drink', 'today', 'tomorrow', 'sentences']) {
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
      assert.ok(rotation.toArray().every(Number.isFinite), bone);
      if (previous.has(bone)) {
        const step = MathUtils.radToDeg(rotation.angleTo(previous.get(bone)));
        if (/Arm$|Hand$/.test(bone)) armStep = Math.max(armStep, step);
        if (/Thumb|Index|Middle|Ring|Little/.test(bone)) fingerStep = Math.max(fingerStep, step);
      }
      previous.set(bone, rotation);
    }
  }
  report[name] = { frames: profile.frames.length, armStep, fingerStep, signs: {} };
  assert.ok(armStep < 35 && fingerStep < 50, `${name}: arm ${armStep}, fingers ${fingerStep}`);
  for (const unit of timeline.filter(unit => ['eat','drink','today','tomorrow'].includes(unit.word))) {
    function seek(phase) {
      const fraction = (phase-(unit.motion_phase_start ?? 0))/((unit.motion_phase_end ?? 1)-(unit.motion_phase_start ?? 0));
      rig.apply((unit.start_frame+fraction*((unit.motion_end_frame ?? unit.end_frame)-unit.start_frame))/profile.fps);
    }
    const lip = new Vector3(...calibration.lip_surface);
    const tip = finger => rig.nodes.head.worldToLocal(rig.tip('right'+finger+'Distal'));
    const indexDirection = () => rig.tip('rightIndexDistal')
      .sub(rig.nodes.rightIndexProximal.getWorldPosition(new Vector3())).normalize();
    let evidence;
    if (unit.word === 'eat') {
      seek(.44);
      const nearestMm = Math.min(...['Index','Middle','Ring'].map(finger => tip(finger).distanceTo(lip)))*1000;
      const mouthOpening = Math.max(...profile.frames.slice(unit.start_frame-1,unit.end_frame).map(frame=>frame.expressions.mouth_open ?? 0));
      assert.ok(nearestMm < 23 && mouthOpening > .15, `${name} EAT: ${nearestMm} mm, mouth ${mouthOpening}`);
      evidence = { nearestMm, mouthOpening };
    } else if (unit.word === 'drink') {
      seek(.44);
      const thumbMm = lip.distanceTo(tip('Thumb'))*1000;
      assert.ok(thumbMm < 23, `${name} DRINK thumb: ${thumbMm} mm`);
      evidence = { thumbMm };
    } else {
      // The temporal signs keep their orientation contrast under clause cropping.
      const sample = phase => { seek(phase); return indexDirection().y; };
      if (unit.word === 'today') {
        const beats = [.31,.45,.60].map(sample);
        assert.ok(beats.every(y=>y<-.55), `${name} TODAY beats: ${beats}`);
        evidence = { downwardIndex: beats };
      } else {
        const up = sample(.23), down = sample(.33);
        assert.ok(up>.15 && down<-.20, `${name} TOMORROW turn: ${up}, ${down}`);
        evidence = { up, down };
      }
    }
    report[name].signs[unit.word] = evidence;
  }
}
fs.writeFileSync(new URL('geometry.json', folder), JSON.stringify(report, null, 2)+'\n');
console.log(JSON.stringify(report, null, 2));
