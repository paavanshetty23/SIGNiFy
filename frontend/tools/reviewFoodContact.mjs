import assert from 'node:assert/strict';
import fs from 'node:fs';
import { Vector3 } from 'three';
import { VRMSigningRig } from '../src/avatar/vrmSigningRig.mjs';
import calibration from '../src/avatar/pixivCalibration.json' with { type: 'json' };
import { skeletonFromVrm } from './vrmSkeleton.mjs';

const [motionPath, metadataPath] = process.argv.slice(2);
if (!motionPath || !metadataPath) {
  throw new Error('Usage: node tools/reviewFoodContact.mjs <motion.json> <metadata.json>');
}
const profile = JSON.parse(fs.readFileSync(motionPath));
const { timeline } = JSON.parse(fs.readFileSync(metadataPath));
const food = timeline.find(unit => unit.word === 'food' && !unit.unsupported);
assert.ok(food, 'Expected a FOOD unit in the export');
const bytes = fs.readFileSync(new URL('../public/avatars/pixiv-female.vrm', import.meta.url));
const rig = new VRMSigningRig(skeletonFromVrm(bytes), profile, { timeline });
const lip = new Vector3(...calibration.lip_surface);
const samples = [];
for (let frame = food.start_frame; frame < food.end_frame; frame++) {
  const time = frame / profile.fps;
  rig.apply(time);
  const tips = ['Thumb', 'Index', 'Middle', 'Ring', 'Little'].map(finger =>
    rig.nodes.head.worldToLocal(rig.tip('right' + finger + 'Distal')));
  const center = tips.reduce((sum, tip) => sum.add(tip), new Vector3()).divideScalar(tips.length);
  samples.push({
    time,
    phase: (food.motion_phase_start ?? 0) + (frame - food.start_frame) /
      ((food.motion_end_frame ?? food.end_frame) - food.start_frame) *
      ((food.motion_phase_end ?? 1) - (food.motion_phase_start ?? 0)),
    alignmentMm: Math.hypot(center.x - lip.x, center.y - lip.y) * 1000,
    clearanceMm: (Math.min(...tips.map(tip => tip.z)) - lip.z) * 1000,
    spreadMm: Math.max(...tips.flatMap(a => tips.map(b => a.distanceTo(b)))) * 1000,
  });
}
function closest(lo, hi) {
  return samples.filter(sample => sample.phase >= lo && sample.phase <= hi)
    .reduce((a, b) => a.clearanceMm < b.clearanceMm ? a : b);
}
const pulses = [closest(.32, .39), closest(.46, .52)];
const retreats = [[.26, .32], [.40, .46]].map(([lo, hi]) => Math.max(
  ...samples.filter(sample => sample.phase >= lo && sample.phase <= hi).map(sample => sample.clearanceMm)));
pulses.forEach((pulse, i) => {
  assert.ok(pulse.alignmentMm <= 6, 'Pulse misses the lip height or center');
  assert.ok(pulse.clearanceMm >= 1 && pulse.clearanceMm <= 9, 'Pulse clips or floats');
  assert.ok(pulse.spreadMm <= 33, 'Fingertips lost their gathered shape');
  assert.ok(retreats[i] - pulse.clearanceMm >= 8, 'Expected a separate retreat before each pulse');
});
console.log(JSON.stringify({ pulses, retreatClearancesMm: retreats }, null, 2));
