import * as THREE from 'three';

// The hands as solid shapes: a capsule (a line with thickness) for every finger bone, four
// for the palm and two for the forearm. Radii in metres, measured on the bundled avatar's skin.
const RADII = {
  Thumb: [.0115, .0092, .0066], Index: [.0084, .0076, .0062], Middle: [.0086, .0077, .0064], Ring: [.0082, .0070, .0058], Little: [.0076, .0063, .0052],
};
const PALM = .0112, PALM_DROP = .0035;
// The forearm narrows towards the wrist: start, end, radius.
const FOREARM = [[.2, .55, .026], [.55, 1, .0185]];
const FINGERS = ['Thumb', 'Index', 'Middle', 'Ring', 'Little'];
const parts = finger => (finger === 'Thumb' ? ['Metacarpal', 'Proximal', 'Distal'] : ['Proximal', 'Intermediate', 'Distal']);
const V = () => new THREE.Vector3();

// One camera sees left, right, up and down well but depth badly. Parting hands mostly in
// depth therefore keeps the sign looking like its video.
const TRUST = new THREE.Vector3(.6, .6, 1);

export function handCapsules(rig, side) {
  const at = name => rig.nodes[name].getWorldPosition(V());
  const wrist = at(side+'Hand'), result = [];
  const palm = new THREE.Vector3(0, 0, 1).applyQuaternion(
    rig.nodes[side+'Hand'].getWorldQuaternion(new THREE.Quaternion()).multiply(rig.targetRest[side+'Hand'].rotation.clone().invert()).multiply(rig.palm[side]));
  for (const finger of FINGERS) {
    const names = parts(finger).map(part => side+finger+part), points = [...names.map(at), rig.tip(names[2])];
    for (let i = 0; i < 3; i++) result.push({finger, part: i, a: points[i], b: points[i+1], r: RADII[finger][i]});
    if (finger !== 'Thumb') {
      const drop = palm.clone().multiplyScalar(PALM_DROP);
      result.push({finger: 'Palm', part: FINGERS.indexOf(finger), a: wrist.clone().lerp(points[0], .18).add(drop), b: points[0].clone().add(drop), r: PALM});
    }
  }
  const elbow = at(side+'LowerArm');
  FOREARM.forEach(([from, to, r], part) => result.push({finger: 'Forearm', part, a: elbow.clone().lerp(wrist, from), b: elbow.clone().lerp(wrist, to), r, from, to}));
  return result;
}

const d1 = V(), d2 = V(), r0 = V();
// Closest points between two line segments.
export function closest(p, q, outA, outB) {
  d1.subVectors(p.b, p.a); d2.subVectors(q.b, q.a); r0.subVectors(p.a, q.a);
  const a = d1.lengthSq(), e = d2.lengthSq(), f = d2.dot(r0), c = d1.dot(r0), b = d1.dot(d2), denominator = a*e-b*b;
  const clamp = value => Math.min(1, Math.max(0, value));
  let s = denominator > 1e-12 ? clamp((b*f-c*e)/denominator) : .5, t = (b*s+f)/e;
  if (t < 0) { t = 0; s = clamp(-c/a); } else if (t > 1) { t = 1; s = clamp((b-c)/a); }
  outA.copy(p.a).addScaledVector(d1, s); outB.copy(q.a).addScaledVector(d2, t);
  return outA.distanceTo(outB);
}

const pa = V(), pb = V();
export function overlaps(left, right, shift = null, slack = 0) {
  const found = [];
  for (const p of left) for (const q of right) {
    const moved = shift ? {a: q.a.clone().add(shift), b: q.b.clone().add(shift)} : q;
    const distance = closest(p, moved, pa, pb), depth = p.r+q.r-slack-distance;
    if (depth > 0) found.push({p, q, depth, distance, normal: pb.clone().sub(pa)});
  }
  return found;
}

const clamp = THREE.MathUtils.clamp;
const Q = () => new THREE.Quaternion();
const isFinger = name => /^(left|right)(Thumb|Index|Middle|Ring|Little)/.test(name);
const soft = (p, q) => (p.finger === 'Palm' || q.finger === 'Palm' ? .0015 : .001);

function pose(rig, index) {
  rig.profile.bones.forEach((name, i) => {
    const q = Q().fromArray(rig.cache.rotations[index], i*4), node = rig.nodes[name];
    if (!isFinger(name)) q.premultiply(node.parent.getWorldQuaternion(Q()).invert());
    node.quaternion.copy(q);
    node.updateWorldMatrix(false, true);
  });
}

// Turn a joint so that a point further along the finger moves by `push`.
function nudge(node, point, push, most = .2) {
  const origin = node.getWorldPosition(V()), from = point.clone().sub(origin), to = from.clone().add(push);
  if (from.length() < .006) return;
  const turn = Q().setFromUnitVectors(from.normalize(), to.normalize()), angle = 2*Math.acos(clamp(Math.abs(turn.w), 0, 1));
  if (angle > most) turn.slerp(Q(), 1-most/angle);
  const parent = node.parent.getWorldQuaternion(Q());
  node.quaternion.premultiply(parent).premultiply(turn).premultiply(parent.invert());
  node.updateWorldMatrix(false, true);
}

// Pairs inside one hand that can really run into each other. Neighbouring knuckles and the
// thumb's own base always overlap a little, as they do under real skin.
export function ownOverlaps(capsules) {
  const found = [];
  for (let i = 0; i < capsules.length; i++) for (let j = i+1; j < capsules.length; j++) {
    const p = capsules[i], q = capsules[j];
    if (p.finger === q.finger || p.finger === 'Forearm' || q.finger === 'Forearm') continue;
    const palm = p.finger === 'Palm' ? p : q.finger === 'Palm' ? q : null, digit = palm === p ? q : p;
    if (palm ? digit.part === 0 || (digit.finger === 'Thumb' && digit.part === 1) : p.part === 0 && q.part === 0) continue;
    const distance = closest(p, q, pa, pb), depth = p.r+q.r-distance-.002;
    if (depth > 0) found.push({p, q, palm, digit, depth, distance, at: (palm === p ? pb : pa).clone(), other: pb.clone(), normal: pb.clone().sub(pa)});
  }
  return found.sort((a, b) => b.depth-a.depth);
}

function partFingers(rig, side) {
  let worst = 0;
  for (let round = 0; round < 8; round++) {
    const capsules = handCapsules(rig, side), hits = ownOverlaps(capsules);
    if (round === 0) worst = hits[0]?.depth ?? 0;
    if (!hits.length) break;
    const palmSide = new THREE.Vector3(0, 0, 1).applyQuaternion(
      rig.nodes[side+'Hand'].getWorldQuaternion(Q()).multiply(rig.targetRest[side+'Hand'].rotation.clone().invert()).multiply(rig.palm[side]));
    for (const hit of hits.slice(0, 3)) {
      if (hit.palm) {
        // A fingertip inside the palm: open that finger.
        const push = palmSide.clone().multiplyScalar(hit.depth*1.1);
        nudge(rig.nodes[side+hit.digit.finger+parts(hit.digit.finger)[Math.min(1, hit.digit.part)]], hit.at, push);
      } else if (hit.p.finger === 'Thumb') {
        // The thumb lies over the other fingers, on the palm side. Its fleshy base hardly
        // moves, so there the finger gives way instead.
        const away = hit.normal.clone().multiplyScalar(-1/Math.max(hit.distance, 1e-5));
        away.addScaledVector(palmSide, hit.distance < .005 ? 2 : .6).normalize();
        const give = [0, .6, 1][hit.p.part];
        if (give) nudge(rig.nodes[side+'Thumb'+(hit.p.part === 2 ? 'Proximal' : 'Metacarpal')], hit.at, away.multiplyScalar(hit.depth*give));
        if (give < 1) nudge(rig.nodes[side+hit.q.finger+(hit.q.part ? 'Intermediate' : 'Proximal')], hit.other, palmSide.clone().multiplyScalar(hit.depth*(1-give)*1.1));
      } else {
        const away = hit.normal.clone().multiplyScalar(hit.depth*.55/Math.max(hit.distance, 1e-5));
        nudge(rig.nodes[side+hit.p.finger+'Proximal'], hit.at, away.clone().negate());
        nudge(rig.nodes[side+hit.q.finger+'Proximal'], hit.other, away);
      }
    }
  }
  return worst;
}

const DIRECTIONS = [];
for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) for (const z of [-1, 0, 1]) if (x || y || z) DIRECTIONS.push(new THREE.Vector3(x, y, z).normalize());
const effort = vector => (vector.x/TRUST.x)**2+(vector.y/TRUST.y)**2+(vector.z/TRUST.z)**2;

// How far the right hand must move along `direction`, from `start`, to come clear of the left.
function clearance(left, right, direction, start, limit = .11) {
  const a = V(), b = V(), qa = {a: V(), b: V()};
  let travel = 0;
  for (let step = 0; step < 24; step++) {
    let next = 0;
    for (const q of right) {
      // A forearm moves less the nearer it is to the elbow.
      const near = q.from ?? 1, far = q.to ?? 1;
      qa.a.copy(q.a).addScaledVector(start, near).addScaledVector(direction, travel*near);
      qa.b.copy(q.b).addScaledVector(start, far).addScaledVector(direction, travel*far);
      for (const p of left) {
        const reach = p.r+q.r-soft(p, q);
        // Cheap rejection before the exact distance.
        if (p.a.distanceTo(qa.a) > reach+p.length+q.length) continue;
        const distance = closest(p, qa, a, b), depth = reach-distance;
        if (depth > 2e-4) next = Math.max(next, depth/Math.max(.35, b.sub(a).dot(direction)/Math.max(distance, 1e-6)));
      }
    }
    if (!next) return travel;
    travel += next;
    if (travel > limit) return limit;
  }
  return travel;
}

function smoothTrack(track, sigma) {
  const radius = Math.ceil(sigma*2.5);
  return track.map((_, i) => {
    const sum = V(); let total = 0;
    for (let k = -radius; k <= radius; k++) {
      const weight = Math.exp(-.5*(k/sigma)**2);
      sum.addScaledVector(track[clamp(i+k, 0, track.length-1)], weight); total += weight;
    }
    return sum.divideScalar(total);
  });
}
const widen = (track, radius) => track.map((_, i) => {
  let best = track[i];
  for (let k = -radius; k <= radius; k++) { const other = track[i+k]; if (other && other.lengthSq() > best.lengthSq()) best = other; }
  return best.clone();
});

// The smallest smooth movement that keeps two solid hands apart in every frame.
export function separation(frames) {
  const zero = V(), none = frames.map(() => V());
  const need = frames.map(({left, right}) => (overlaps(left, right, null, .0015).length ? DIRECTIONS.map(d => d.clone().multiplyScalar(clearance(left, right, d, zero))) : null));
  if (!need.some(Boolean)) return none;
  // Pick one way out per frame, preferring the cheapest that agrees with its neighbours.
  let cost = DIRECTIONS.map(() => 0), from = [];
  const at = (i, k) => (need[i] ? need[i][k] : zero);
  for (let i = 0; i < frames.length; i++) {
    const next = [], back = [];
    DIRECTIONS.forEach((_, k) => {
      let best = Infinity, which = k;
      if (i) for (let j = 0; j < DIRECTIONS.length; j++) {
        // A change of side costs something even across a short gap in the contact.
        const value = cost[j]+6*at(i, k).distanceToSquared(at(i-1, j))+(j === k ? 0 : 2e-5);
        if (value < best) { best = value; which = j; }
      } else best = 0;
      next.push(best+effort(at(i, k))); back.push(which);
    });
    cost = next; from.push(back);
  }
  let k = cost.indexOf(Math.min(...cost));
  const path = [];
  for (let i = frames.length-1; i >= 0; i--) { path[i] = k; k = from[i][k]; }
  let shift = smoothTrack(widen(frames.map((_, i) => at(i, path[i])), 2), 1.6);
  for (let round = 0; round < 3; round++) {
    const extra = frames.map(({left, right}, i) => {
      const way = shift[i].length() > .004 ? shift[i].clone().normalize() : DIRECTIONS[path[i]];
      return shift[i].lengthSq() || need[i] ? way.clone().multiplyScalar(clearance(left, right, way, shift[i], .05)) : V();
    });
    if (!extra.some(v => v.length() > 5e-4)) break;
    const smooth = round < 2 ? smoothTrack(widen(extra, 1), 1.2) : smoothTrack(extra, .7);
    shift = shift.map((v, i) => v.add(smooth[i]));
  }
  return shift;
}

// Move one wrist and keep the elbow's side, the forearm turn and the hand's direction.
function moveWrist(rig, side, offset) {
  const names = [side+'UpperArm', side+'LowerArm', side+'Hand'], [upper, lower, hand] = names.map(name => rig.nodes[name]);
  const [origin, elbow, wrist] = [upper, lower, hand].map(node => node.getWorldPosition(V()));
  const turns = [upper, lower, hand].map(node => node.getWorldQuaternion(Q()));
  const a = origin.distanceTo(elbow), b = elbow.distanceTo(wrist), delta = wrist.clone().add(offset).sub(origin);
  const reach = clamp(delta.length(), Math.abs(a-b)+.001, a+b-.0005), way = delta.normalize();
  const along = (a*a-b*b+reach*reach)/(2*reach), height = Math.sqrt(Math.max(0, a*a-along*along));
  const pole = elbow.clone().sub(origin); pole.addScaledVector(way, -pole.dot(way));
  if (pole.lengthSq() < 1e-8) return;
  const bend = origin.clone().addScaledVector(way, along).addScaledVector(pole.normalize(), height), end = origin.clone().addScaledVector(way, reach);
  const swing = (x, y) => Q().setFromUnitVectors(x.normalize(), y.normalize());
  turns[0].premultiply(swing(elbow.clone().sub(origin), bend.clone().sub(origin)));
  turns[1].premultiply(swing(wrist.clone().sub(elbow), end.clone().sub(bend)));
  [upper, lower, hand].forEach((node, i) => {
    node.quaternion.copy(node.parent.getWorldQuaternion(Q()).invert().multiply(turns[i]));
    node.updateWorldMatrix(false, true);
  });
}

// Treat the baked hands as hard objects: they may touch, but not share space.
export function solidifyHands(rig) {
  const {rotations, wrists} = rig.cache, bones = rig.profile.bones, count = rotations.length;
  const digits = bones.map((name, i) => [name, i]).filter(([name]) => isFinger(name));
  // 1. Fingers of one hand against each other, the thumb and the palm.
  const save = index => digits.forEach(([name, i]) => rig.nodes[name].quaternion.toArray(rotations[index], i*4));
  // Each correction is spread over its neighbours so that a finger never jumps, then checked again.
  for (const reach of [4, 3, 3, 2, 2]) {
    const before = rotations.map(frame => frame.slice()), turn = rotations.map(() => false);
    for (let i = 0; i < count; i++) {
      pose(rig, i);
      if (Math.max(partFingers(rig, 'left'), partFingers(rig, 'right')) > 5e-4) { save(i); turn[i] = true; }
    }
    if (!turn.some(Boolean)) break;
    const changed = rotations.map(frame => frame.slice());
    for (let i = 0; i < count; i++) {
      let near = false;
      for (let k = -reach; k <= reach; k++) near ||= turn[i+k];
      if (!near) continue;
      for (const [, bone] of digits) {
        const sum = [0, 0, 0, 0];
        for (let k = -reach; k <= reach; k++) {
          const j = clamp(i+k, 0, count-1), delta = Q().fromArray(changed[j], bone*4).multiply(Q().fromArray(before[j], bone*4).invert());
          const weight = (reach+1-Math.abs(k))*(delta.w < 0 ? -1 : 1);
          delta.toArray().forEach((value, n) => { sum[n] += value*weight; });
        }
        Q().fromArray(sum).normalize().multiply(Q().fromArray(before[i], bone*4)).toArray(rotations[i], bone*4);
      }
    }
  }
  // 2. One hand against the other. Moving a wrist also swings the forearm, so the result is
  // checked again on the real pose until nothing is left.
  for (let round = 0; round < 4; round++) {
    const frames = rotations.map((_, i) => {
      pose(rig, i);
      const [left, right] = ['left', 'right'].map(side => handCapsules(rig, side));
      for (const capsule of [...left, ...right]) capsule.length = capsule.a.distanceTo(capsule.b);
      return {left, right};
    });
    const shift = separation(frames);
    if (!shift.some(move => move.length() > 1e-3)) break;
    shift.forEach((move, i) => {
      if (move.length() < 2e-4) return;
      pose(rig, i);
      // The nearer hand comes forward; the other stays, so it is never pushed into the body.
      const right = new THREE.Vector3(move.x/2, move.y/2, Math.max(0, move.z)), left = new THREE.Vector3(-move.x/2, -move.y/2, Math.max(0, -move.z));
      for (const [n, side, offset] of [[0, 'left', left], [1, 'right', right]]) {
        moveWrist(rig, side, offset);
        for (const name of [side+'UpperArm', side+'LowerArm', side+'Hand']) rig.nodes[name].getWorldQuaternion(Q()).toArray(rotations[i], bones.indexOf(name)*4);
        wrists[i][n] = rig.nodes[side+'Hand'].getWorldPosition(V()).toArray();
      }
    });
  }
}
