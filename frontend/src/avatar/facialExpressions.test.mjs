import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {facialMorphs} from './facialExpressions.mjs';

test('all expression channels exist on the bundled avatar',()=>{
  const bytes=fs.readFileSync(new URL('../../public/avatars/pixiv-female.vrm',import.meta.url));
  const document=JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)));
  const names=new Set(document.meshes.flatMap(mesh=>mesh.extras?.targetNames||[]).map(name=>name.split('.').pop()));
  Object.keys(facialMorphs()).forEach(name=>assert.ok(names.has(name),name));
});

test('automatic affect follows source motion; neutral clears emotional shapes',()=>{
  const auto=facialMorphs({smile:.6,frown:.2},{blink:false});
  assert.equal(auto.Fcl_MTH_Joy,.6);
  assert.ok(auto.Fcl_BRW_Joy>0);
  const neutral=facialMorphs({smile:.6,frown:.2},{mood:'neutral',blink:false});
  for (const name of ['Fcl_MTH_Joy','Fcl_MTH_Down','Fcl_BRW_Joy','Fcl_BRW_Sorrow','Fcl_EYE_Fun','Fcl_EYE_Sorrow']) assert.equal(neutral[name],0);
});

test('preview emotions and zero strength preserve explicit grammatical face channels',()=>{
  const cues={brow_raise:.65,brow_lower:.3,eye_wide:.35,mouth_open:.7,mouth_down:.4,blink:.2};
  for (const mood of ['auto','neutral','happy','sad','concerned']) for (const intensity of [0,.5,1]) {
    const face=facialMorphs(cues,{mood,intensity},2.93);
    assert.equal(face.Fcl_BRW_Surprised,.65);
    assert.equal(face.Fcl_BRW_Angry,.3);
    assert.equal(face.Fcl_EYE_Surprised,.35);
    assert.equal(face.Fcl_MTH_A,.7);
    assert.ok(face.Fcl_MTH_Down>=.4);
    assert.equal(face.Fcl_BRW_Joy,0);
    assert.equal(face.Fcl_BRW_Sorrow,0);
    assert.equal(face.Fcl_EYE_Close,.2);
    assert.ok(Object.values(face).every(value=>Number.isFinite(value)&&value>=0&&value<=1));
  }
});

test('blinking is deterministic on scrubbing and can be disabled',()=>{
  const face=facialMorphs({}, {},2.93);
  assert.ok(face.Fcl_EYE_Close>.99);
  facialMorphs({}, {},20);
  assert.deepEqual(facialMorphs({}, {},2.93),face);
  assert.equal(facialMorphs({}, {blink:false},2.93).Fcl_EYE_Close,0);
  assert.equal(facialMorphs({}, {},0).Fcl_EYE_Close,0);
});
