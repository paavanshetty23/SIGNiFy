/**
 * Builds the two static files the home page and sign library use without a backend:
 *   public/motions/home-signs.json  joint motion for the signs the home page avatar performs
 *   src/data/signTraces.json        fingertip paths for every sign, drawn as small diagrams
 * Source: data/motion-review, written by tools/review_reference_motion.py.
 * Run again after changing authored signs:  node tools/buildHomeMotions.mjs
 */
import fs from 'node:fs';
import path from 'node:path';
import { VRMSigningRig } from '../src/avatar/vrmSigningRig.mjs';
import { skeletonFromVrm } from './vrmSkeleton.mjs';

const HOME_SIGNS = ['hello', 'thank you', 'please', 'sorry', 'help', 'water', 'food', 'happy', 'friend', 'home', 'school', 'book', 'you'];
const root = path.resolve(import.meta.dirname, '../..');
const frontend = path.join(root, 'frontend');
const read = (file) => JSON.parse(fs.readFileSync(path.join(root, 'data/motion-review', file)));
const motion = read('review.motion.json');
const units = read('review.metadata.json').timeline.filter((unit) => !unit.unsupported);
const round = (value, places) => Number(value.toFixed(places));
const framesOf = (unit) => motion.frames.slice(unit.start_frame - 1, unit.end_frame - 1);

// Solve the hands here, once, so visitors' browsers only play finished joint poses.
const avatar = fs.readFileSync(path.join(frontend, 'public/avatars/pixiv-female.vrm'));
// Facial channels creep upwards through the long review export (frown reaches 0.5 by "help"),
// so use the values the same signs have when rendered one at a time, eased in and out.
const WARM = { smile: 0.5, brow_raise: 0.3 };
const SORRY = { mouth_down: 0.15, brow_raise: 0.2, brow_furrow: 0.4, eye_squint: 0.1 };
const FACES = { hello: WARM, 'thank you': WARM, friend: WARM, happy: { smile: 0.9, brow_raise: 0.6, eye_wide: 0.3 }, sorry: SORRY, help: SORRY };
const faceAt = (word, progress) => {
  const edge = Math.min(1, progress / 0.25, (1 - progress) / 0.2);
  const weight = edge * edge * (3 - 2 * edge);
  return Object.fromEntries(Object.entries(FACES[word] || {}).map(([name, value]) => [name, round(value * weight, 2)]));
};
// Soften frame-to-frame jitter, so a path reads as one stroke of the hand.
function soften(points, reach = 4) {
  return points.map((_, index) => {
    const sum = [0, 0, 0];
    let total = 0;
    for (let i = Math.max(0, index - reach); i <= Math.min(points.length - 1, index + reach); i++) {
      const weight = Math.exp(-((i - index) ** 2) / reach);
      total += weight;
      points[i].forEach((value, axis) => { sum[axis] += value * weight; });
    }
    return sum.map((value) => value / total);
  });
}
// Perform a sign on the real avatar, following the point between the index and middle fingertips.
function perform(unit) {
  const unitFrames = framesOf(unit);
  const rig = new VRMSigningRig(skeletonFromVrm(avatar), { ...motion, frames: unitFrames, duration: unitFrames.length / motion.fps },
    { timeline: [{ ...unit, start_frame: 1, end_frame: unitFrames.length + 1 }] });
  const poses = [], tips = { right: [], left: [] };
  unitFrames.forEach((_, index) => {
    rig.apply((index + 1) / motion.fps);
    poses.push(motion.bones.flatMap((name) => rig.nodes[name].quaternion.toArray().map((value) => Math.round(value * 10000))));
    for (const side of ['right', 'left']) {
      tips[side].push(rig.tip(`${side}IndexDistal`).add(rig.tip(`${side}MiddleDistal`)).multiplyScalar(0.5).toArray());
    }
  });
  return { poses, tips: { right: soften(tips.right), left: soften(tips.left) } };
}
const performed = new Map(units.map((unit) => [unit.word, perform(unit)]));

const SCALE = 100, EYES = 1.449;
const homeSigns = HOME_SIGNS.map((word) => {
  if (!performed.has(word)) throw new Error(`No reviewed motion for ${word}`);
  const { poses, tips } = performed.get(word);
  return {
    word,
    poses,
    tips: Object.fromEntries(Object.entries(tips).map(([side, points]) => [side, points.map((point) => point.map((value) => round(value, 4)))])),
    faces: poses.map((_, index) => faceAt(word, index / (poses.length - 1))),
  };
});
fs.mkdirSync(path.join(frontend, 'public/motions'), { recursive: true });
fs.writeFileSync(path.join(frontend, 'public/motions/home-signs.json'),
  JSON.stringify({ fps: motion.fps, bones: motion.bones, signs: homeSigns }));

// Diagram space: 100 x 100, signer facing the viewer, scaled to the figure in SignTrace.jsx.
const project = ([x, y]) => [50 + x * SCALE, 20 - (y - EYES) * SCALE];
function trace(points) {
  const rest = points[0];
  const away = points.map((point) => Math.hypot(point[0] - rest[0], point[1] - rest[1]) > 0.1);
  const first = away.indexOf(true);
  const last = away.lastIndexOf(true);
  if (first < 0) return null;
  const kept = [];
  for (const point of points.slice(first, last + 1)) {
    const next = project(point).map((value) => round(value, 1));
    const previous = kept.at(-1);
    if (!previous || Math.hypot(next[0] - previous[0], next[1] - previous[1]) >= 2) kept.push(next);
  }
  return kept;
}
const signs = units.map(({ word }) => {
  const { tips } = performed.get(word);
  return { word, right: trace(tips.right), left: trace(tips.left) };
});
fs.mkdirSync(path.join(frontend, 'src/data'), { recursive: true });
fs.writeFileSync(path.join(frontend, 'src/data/signTraces.json'), `[\n${signs.map((sign) => JSON.stringify(sign)).join(',\n')}\n]\n`);
console.log(`${homeSigns.length} home signs, ${signs.length} traces`);
