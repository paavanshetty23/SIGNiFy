import fs from 'node:fs';
import crypto from 'node:crypto';
import * as THREE from 'three';
import {skeletonFromVrm} from './vrmSkeleton.mjs';

// Reproducible, avatar-specific measurements from the unchanged bundled skin.
const bytes=fs.readFileSync(new URL('../public/avatars/pixiv-female.vrm',import.meta.url));
const jsonLength=bytes.readUInt32LE(12);
const document=JSON.parse(bytes.subarray(20,20+jsonLength).toString());
const binary=bytes.subarray(28+jsonLength);
const rig=skeletonFromVrm(bytes);
const world=node=>node.getWorldPosition(new THREE.Vector3());
function accessor(index) {
  const a=document.accessors[index], view=document.bufferViews[a.bufferView];
  const size={SCALAR:1,VEC2:2,VEC3:3,VEC4:4}[a.type];
  const component={5126:[4,'readFloatLE'],5125:[4,'readUInt32LE'],5123:[2,'readUInt16LE'],5121:[1,'readUInt8']}[a.componentType];
  return Array.from({length:a.count},(_,i)=>Array.from({length:size},(_,j)=>binary[component[1]]((view.byteOffset||0)+(a.byteOffset||0)+i*(view.byteStride||size*component[0])+j*component[0])));
}
const output={};
for (const side of ['left','right']) for (const finger of ['Thumb','Index','Middle','Ring','Little']) {
  const name=side+finger+'Distal', index=document.extensions.VRMC_vrm.humanoid.humanBones[name].node;
  const bone=rig.humanoid.getNormalizedBoneNode(name), origin=world(bone);
  const previous=world(rig.humanoid.getNormalizedBoneNode(side+finger+(finger==='Thumb'?'Proximal':'Intermediate')));
  const direction=origin.clone().sub(previous).normalize(), candidates=[];
  for (const node of document.nodes.filter(n=>n.mesh!==undefined&&n.skin!==undefined)) {
    const skin=document.skins[node.skin], joint=skin.joints.indexOf(index);
    if (joint<0) continue;
    const transform=rig.scene.getObjectByName(node.name).matrixWorld;
    for (const primitive of document.meshes[node.mesh].primitives) {
      if (document.materials[primitive.material].name!=='Body_00_SKIN') continue;
      const positions=accessor(primitive.attributes.POSITION), joints=accessor(primitive.attributes.JOINTS_0), weights=accessor(primitive.attributes.WEIGHTS_0);
      const indices=primitive.indices===undefined?positions.map((_,i)=>i):[...new Set(accessor(primitive.indices).flat())];
      for (const i of indices) {
        const influence=joints[i].reduce((sum,value,k)=>sum+(value===joint?weights[i][k]:0),0);
        if (influence<.7) continue;
        const point=new THREE.Vector3().fromArray(positions[i]).applyMatrix4(transform);
        candidates.push({point,along:point.clone().sub(origin).dot(direction)});
      }
    }
  }
  if (!candidates.length) throw new Error('Missing fingertip skin: '+name);
  const end=Math.max(...candidates.map(v=>v.along));
  // Center of the terminal 2 mm cap, rather than a single surface vertex.
  const cap=candidates.filter(v=>v.along>=end-.002);
  const point=cap.reduce((sum,v)=>sum.add(v.point),new THREE.Vector3()).divideScalar(cap.length);
  output[name]=point.sub(origin).applyQuaternion(bone.getWorldQuaternion(new THREE.Quaternion()).invert()).toArray().map(v=>+v.toFixed(7));
}
const path=new URL('../src/avatar/pixivCalibration.json',import.meta.url);
const calibration=JSON.parse(fs.readFileSync(path));
if (calibration.avatar_sha256!==crypto.createHash('sha256').update(bytes).digest('hex')) throw new Error('Avatar changed: review calibration');
// Sample the right temple just above the outer brow. Include the fringe when
// choosing depth so a fingertip does not disappear behind the visible surface.
const anchors=[
  {name:'right_temple_contact',ray:new THREE.Ray(new THREE.Vector3(-.052,1.48,1),new THREE.Vector3(0,0,-1)),clearance:.004},
  {name:'nose_gather_contact',ray:new THREE.Ray(new THREE.Vector3(-.006,1.417,1),new THREE.Vector3(0,0,-1)),clearance:.010},
  {name:'lip_surface',ray:new THREE.Ray(new THREE.Vector3(-.004,1.389,1),new THREE.Vector3(0,0,-1)),clearance:0},
];
for (const node of document.nodes.filter(n=>n.mesh!==undefined)) {
  const transform=rig.scene.getObjectByName(node.name).matrixWorld;
  for (const primitive of document.meshes[node.mesh].primitives) {
    const material=document.materials[primitive.material].name;
    if (!['Face_00_SKIN','FaceMouth_00_FACE','Hair_00_HAIR','HairBack_00_HAIR'].includes(material)) continue;
    const vertices=accessor(primitive.attributes.POSITION).map(value=>new THREE.Vector3().fromArray(value).applyMatrix4(transform));
    const indices=accessor(primitive.indices).flat();
    for (let i=0;i<indices.length;i+=3) {
      const triangle=indices.slice(i,i+3).map(index=>vertices[index]);
      for (const anchor of anchors) {
        const hit=anchor.ray.intersectTriangle(...triangle,false,new THREE.Vector3());
        if (hit && (!anchor.surface || hit.z>anchor.surface.z)) anchor.surface=hit;
      }
    }
  }
}
const head=rig.humanoid.getNormalizedBoneNode('head');
for (const {name,surface,clearance} of anchors) {
  if (!surface) throw new Error('Missing avatar surface for '+name);
  surface.z+=clearance;
  calibration[name]=head.worldToLocal(surface).toArray().map(value=>+value.toFixed(7));
}
calibration.fingertip_local_offsets=output;
calibration.fingertip_measurement='Mean of terminal 2 mm vertex cap along each distal phalanx, Body_00_SKIN vertices with distal skin weight >= 0.7; normalized distal bone local coordinates in metres.';
fs.writeFileSync(path,JSON.stringify(calibration,null,2)+'\n');
console.log(JSON.stringify(output,null,2));
