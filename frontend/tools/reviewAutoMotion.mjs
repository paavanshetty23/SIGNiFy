// Play every exported auto sign on the real VRM skeleton and check its mechanics.
// Run after tools/export_motion.py: node frontend/tools/reviewAutoMotion.mjs
// For Blender exports: node frontend/tools/reviewAutoMotion.mjs review/auto
import fs from 'node:fs';
import { MathUtils, Quaternion } from 'three';
import { VRMSigningRig } from '../src/avatar/vrmSigningRig.mjs';
import { skeletonFromVrm } from './vrmSkeleton.mjs';

const folder = new URL('../../data/auto-motion/' + (process.argv[2] ?? 'export') + '/', import.meta.url);
const avatar = fs.readFileSync(new URL('../public/avatars/pixiv-female.vrm', import.meta.url));
const failures = [];
const names = fs.readdirSync(folder).filter(f => f.endsWith('.motion.json')).map(f => f.replace('.motion.json', ''));
for (const name of names) {
  const profile = JSON.parse(fs.readFileSync(new URL(`${name}.motion.json`, folder)));
  const { timeline } = JSON.parse(fs.readFileSync(new URL(`${name}.metadata.json`, folder)));
  const rig = new VRMSigningRig(skeletonFromVrm(avatar), profile, { timeline });
  const previous = new Map();
  let arm = 0, finger = 0, finite = true;
  for (let frame = 1; frame <= profile.frames.length; frame++) {
    rig.apply(frame / profile.fps);
    for (const [bone, node] of Object.entries(rig.nodes)) {
      const rotation = node.getWorldQuaternion(new Quaternion());
      finite &&= rotation.toArray().every(Number.isFinite);
      if (previous.has(bone)) {
        const step = MathUtils.radToDeg(rotation.angleTo(previous.get(bone)));
        if (/Thumb|Index|Middle|Ring|Little/.test(bone)) finger = Math.max(finger, step);
        else if (/Arm|Hand/.test(bone)) arm = Math.max(arm, step);
      }
      previous.set(bone, rotation);
    }
  }
  if (!finite || arm > 35 || finger > 50) failures.push(`${name}: finite=${finite} arm ${arm.toFixed(0)}° finger ${finger.toFixed(0)}° per frame`);
}
console.log(`${names.length - failures.length}/${names.length} signs pass the VRM motion checks`);
failures.forEach(line => console.log('  ' + line));
