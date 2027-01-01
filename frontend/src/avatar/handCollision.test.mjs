import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {closest, overlaps, separation} from './handCollision.mjs';

const line = (a, b, r, finger='Index') => ({finger, part: 0, a: new THREE.Vector3(...a), b: new THREE.Vector3(...b), r, length: new THREE.Vector3(...a).distanceTo(new THREE.Vector3(...b))});
const moved = (items, shift) => items.map(item => ({...item, a: item.a.clone().add(shift), b: item.b.clone().add(shift)}));

test('closest points between crossing and parallel lines', () => {
  const a = new THREE.Vector3(), b = new THREE.Vector3();
  assert.ok(Math.abs(closest(line([-1,0,0],[1,0,0],0), line([0,-1,.5],[0,1,.5],0), a, b)-.5) < 1e-9);
  assert.ok(Math.abs(closest(line([0,0,0],[1,0,0],0), line([0,.2,0],[1,.2,0],0), a, b)-.2) < 1e-9);
});

test('hands passing through each other are kept apart without a jump', () => {
  const left = [line([0,0,0],[0,.08,0],.011,'Palm'), line([0,.08,0],[0,.15,0],.008)];
  const frames = Array.from({length:40}, (_, i) => ({left, right: moved(left, new THREE.Vector3(.12-i*.006, 0, .004))}));
  const shift = separation(frames);
  frames.forEach(({left: l, right}, i) => {
    const worst = Math.max(0, ...overlaps(l, right, shift[i]).map(hit => hit.depth));
    assert.ok(worst < .004, `frame ${i} overlaps by ${worst}`);
    if (i) assert.ok(shift[i].distanceTo(shift[i-1]) < .02, `frame ${i} jumps`);
  });
});

test('hands that never meet are left alone', () => {
  const left = [line([0,0,0],[0,.08,0],.011)];
  const shift = separation(Array.from({length:8}, () => ({left, right: moved(left, new THREE.Vector3(.2,0,0))})));
  assert.ok(shift.every(move => move.lengthSq() === 0));
});
