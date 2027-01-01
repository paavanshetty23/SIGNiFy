import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import * as THREE from 'three';
import {VRMSigningRig,validateMotion} from './vrmSigningRig.mjs';
import {skeletonFromVrm} from '../../tools/vrmSkeleton.mjs';

const bytes = fs.readFileSync(new URL('../../public/avatars/pixiv-female.vrm',import.meta.url));
const profile = JSON.parse(fs.readFileSync(new URL('./fixtures/poses.json',import.meta.url)));
// Discontinuous pose snapshots exercise the raw geometric solver. Continuous
// clip smoothing is exercised by the whole-scene review, not this fixture.
const makeRig = () => new VRMSigningRig(skeletonFromVrm(bytes),profile,{smoothing:false});

test('real bundled VRM maps all thirty finger bones and reaches reference wrist targets', () => {
  const rig = makeRig();
  assert.equal(Object.keys(rig.nodes).filter(name => /Thumb|Index|Middle|Ring|Little/.test(name)).length,30);
  for (let i=0; i<profile.frames.length; i++) {
    const result=rig.apply((i+1)/profile.fps);
    assert.ok(result.wristError < .005);
    assert.ok(result.pinchError < .025);
    for (const node of Object.values(rig.nodes)) assert.ok(Math.abs(node.quaternion.length()-1)<1e-6);
  }
});

test('scrubbing is deterministic even after a different finger/contact pose', () => {
  const rig = makeRig();
  rig.apply(3/profile.fps);
  const before = Object.values(rig.nodes).map(node=>node.quaternion.toArray());
  rig.apply(6/profile.fps); rig.apply(3/profile.fps);
  const after = Object.values(rig.nodes).map(node=>node.quaternion.toArray());
  after.forEach((values,i)=>values.forEach((v,j)=>assert.ok(Math.abs(v-before[i][j])<1e-7)));
});

test('anatomical palm direction is preserved despite different rest-pose hand rolls', () => {
  const rig = makeRig();
  rig.apply(2/profile.fps);
  const rest = profile.rest;
  const restNormal = new THREE.Vector3().fromArray(rest.rightIndexProximal.position).sub(new THREE.Vector3().fromArray(rest.rightLittleProximal.position))
    .cross(new THREE.Vector3().fromArray(rest.rightMiddleProximal.position).sub(new THREE.Vector3().fromArray(rest.rightHand.position))).normalize();
  const q = new THREE.Quaternion().fromArray(profile.frames[1].rotations,profile.bones.indexOf('rightHand')*4)
    .multiply(new THREE.Quaternion().fromArray(rest.rightHand.rotation).invert());
  const expected=restNormal.applyQuaternion(q);
  const p=name=>rig.nodes[name].getWorldPosition(new THREE.Vector3());
  const actual=p('rightIndexProximal').sub(p('rightLittleProximal')).cross(p('rightMiddleProximal').sub(p('rightHand'))).normalize();
  assert.ok(expected.dot(actual)>.999);
});

test('gathered handshape brings thumb and finger surfaces close on both actual avatar hands', () => {
  const rig=makeRig(); rig.apply(4/profile.fps); // both hands gathered in sorry
  for (const side of ['left','right']) {
    const thumb=rig.tip(side+'ThumbDistal');
    const index=rig.tip(side+'IndexDistal');
    assert.ok(thumb.distanceTo(index)<.035);
  }
});

test('a gathered hand keeps its finger articulation when the wrist turns', () => {
  const hold={...profile,frames:Array.from({length:15},()=>structuredClone(profile.frames[3]))};
  const rig=new VRMSigningRig(skeletonFromVrm(bytes),hold);
  rig.apply(.2);
  const fingers=hold.bones.filter(name=>/^right(Thumb|Index|Middle|Ring|Little)/.test(name));
  const before=fingers.map(name=>rig.nodes[name].quaternion.clone());
  const offset=hold.bones.indexOf('rightHand')*4;
  const turn=new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,0,1),Math.PI/2);
  for (const frame of rig.cache.rotations) {
    new THREE.Quaternion().fromArray(frame,offset).premultiply(turn).toArray(frame,offset);
  }
  rig.apply(.2);
  fingers.forEach((name,i)=>assert.ok(before[i].angleTo(rig.nodes[name].quaternion)<1e-5,name));
});

test('extended thumb segments follow source directions despite the avatar rest-thumb angle', () => {
  const rig=makeRig(); rig.apply(5/profile.fps); // WATER, no gathered-hand solve
  const names=['rightThumbMetacarpal','rightThumbProximal','rightThumbDistal'];
  names.forEach((name,i)=>{
    const rest=new THREE.Vector3().fromArray(profile.rest[name].position);
    const direction=i<2
      ? new THREE.Vector3().fromArray(profile.rest[names[i+1]].position).sub(rest)
      : rest.sub(new THREE.Vector3().fromArray(profile.rest[names[i-1]].position));
    const delta=new THREE.Quaternion().fromArray(profile.frames[4].rotations,profile.bones.indexOf(name)*4)
      .multiply(new THREE.Quaternion().fromArray(profile.rest[name].rotation).invert());
    const expected=direction.normalize().applyQuaternion(delta);
    const origin=rig.nodes[name].getWorldPosition(new THREE.Vector3());
    const actual=(i<2?rig.nodes[names[i+1]].getWorldPosition(new THREE.Vector3()):rig.tip(name)).sub(origin).normalize();
    assert.ok(expected.dot(actual)>.999,name);
  });
});

test('grammatical brows and eye widening do not trigger a surprised mouth', () => {
  const vrm=skeletonFromVrm(bytes);
  const face=new THREE.Object3D();
  face.morphTargetDictionary={'Face_Blendshape.Fcl_BRW_Surprised':0,'Face_Blendshape.Fcl_EYE_Surprised':1,'Face_Blendshape.Fcl_MTH_Surprised':2};
  face.morphTargetInfluences=[0,0,0]; vrm.scene.add(face);
  const rig=new VRMSigningRig(vrm,profile);
  rig.applyExpressions({brow_raise:.7,eye_wide:.4});
  assert.deepEqual(face.morphTargetInfluences,[.7,.4,0]);
  rig.applyExpressions({}); assert.deepEqual(face.morphTargetInfluences,[0,0,0]);
});

test('unsupported profiles and missing finger chains are rejected explicitly', () => {
  assert.throws(()=>validateMotion({...profile,schema:'other'}),/Unsupported/);
  const bad=structuredClone(profile); bad.frames[0].rotations[0]=NaN;
  assert.throws(()=>validateMotion(bad),/Invalid joint/);
  const scaled=structuredClone(profile); scaled.frames[0].rotations[0]=3;
  assert.throws(()=>validateMotion(scaled),/quaternion norm/);
  const vrm=skeletonFromVrm(bytes), original=vrm.humanoid.getNormalizedBoneNode.bind(vrm.humanoid);
  vrm.humanoid.getNormalizedBoneNode = name => name === 'rightIndexDistal' ? null : original(name);
  assert.throws(()=>new VRMSigningRig(vrm,profile),/missing required signing joints/);
});

test('continuous shoulder-fold filtering reduces rotation jumps with bounded contact drift', () => {
  const trace=JSON.parse(fs.readFileSync(new URL('./fixtures/shoulder-fold.json',import.meta.url)));
  const filtered=new VRMSigningRig(skeletonFromVrm(bytes),trace);
  const raw=new VRMSigningRig(skeletonFromVrm(bytes),trace,{smoothing:false});
  const previous=[{},{}], maximum=[0,0];
  for (let i=0;i<trace.frames.length;i++) {
    [raw,filtered].forEach((rig,index)=>{
      const result=rig.apply((i+1)/trace.fps);
      assert.ok(result.wristError<.04);
      assert.ok(result.pinchError<.02);
      for (const name of ['leftUpperArm','leftLowerArm','rightUpperArm','rightLowerArm']) {
        const q=rig.nodes[name].getWorldQuaternion(new THREE.Quaternion());
        if (previous[index][name]) maximum[index]=Math.max(maximum[index],q.angleTo(previous[index][name]));
        previous[index][name]=q;
      }
    });
  }
  assert.ok(maximum[1]<maximum[0]);
  assert.ok(maximum[1]<THREE.MathUtils.degToRad(35));
  filtered.apply(.2); const before=filtered.nodes.rightHand.quaternion.toArray();
  filtered.apply(.8); filtered.apply(.2);
  filtered.nodes.rightHand.quaternion.toArray().forEach((value,i)=>assert.ok(Math.abs(value-before[i])<1e-7));
});
