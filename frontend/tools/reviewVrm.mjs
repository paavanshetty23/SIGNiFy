/** Headless geometry checks against the actual bundled VRM skeleton. */
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { VRMHumanoid } from '@pixiv/three-vrm';
import { VRMSigningRig } from '../src/avatar/vrmSigningRig.mjs';
import { skeletonFromVrm } from './vrmSkeleton.mjs';
import calibration from '../src/avatar/pixivCalibration.json' with {type:'json'};

const root = path.resolve(import.meta.dirname,'../..');
const bytes = fs.readFileSync(path.join(root,'frontend/public/avatars/pixiv-female.vrm'));
const document = JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)).toString());
const nodes = document.nodes.map(value => {
  const node = new THREE.Object3D(); node.name = value.name || '';
  if (value.translation) node.position.fromArray(value.translation);
  if (value.rotation) node.quaternion.fromArray(value.rotation);
  if (value.scale) node.scale.fromArray(value.scale);
  if (value.matrix) new THREE.Matrix4().fromArray(value.matrix).decompose(node.position,node.quaternion,node.scale);
  return node;
});
document.nodes.forEach((value,index) => value.children?.forEach(child => nodes[index].add(nodes[child])));
const scene = new THREE.Group();
document.scenes[document.scene || 0].nodes.forEach(index => scene.add(nodes[index])); scene.updateMatrixWorld(true);
const bones = Object.fromEntries(Object.entries(document.extensions.VRMC_vrm.humanoid.humanBones).map(([name,value]) => [name,{node: nodes[value.node]}]));
const humanoid = new VRMHumanoid(bones);
scene.add(humanoid.normalizedHumanBonesRoot); scene.updateMatrixWorld(true);
const profile = JSON.parse(fs.readFileSync(path.join(root,'data/vrm-review/signs.motion.json')));
const timeline = JSON.parse(fs.readFileSync(path.join(root,'data/motion-review/review.metadata.json'))).timeline;
const rig = new VRMSigningRig({humanoid,scene},profile,{timeline,smoothing:!process.argv.includes('--raw')});
const report = {scope: 'Actual VRM skeleton geometry only; skin contact and ISL accuracy need review', frames:0, fingerBones:30, maxWristError:0, maxPinchError:0, maxArmStepDegrees:0, maxFingerStepDegrees:0, reachFailures:[], suddenFingerChanges:[]};
const previous = {};
const previousDirections = {};
for (let index=0; index<profile.frames.length; index++) {
  const time=(index+1)/profile.fps;
  const result=rig.apply(time);
  for (const node of Object.values(rig.nodes)) if (![...node.quaternion].every(Number.isFinite)) throw new Error('Nonfinite bone pose');
  report.frames++;
  report.maxWristError=Math.max(report.maxWristError,result.wristError);
  report.maxPinchError=Math.max(report.maxPinchError,result.pinchError);
  if (result.wristError>.04) report.reachFailures.push({time,error:result.wristError});
  for (const [name,node] of Object.entries(rig.nodes)) {
    const q=node.getWorldQuaternion(new THREE.Quaternion());
    const finger=/Thumb|Index|Middle|Ring|Little/.test(name);
    let direction, directionChange;
    if (/LowerArm$/.test(name)) {
      direction=rig.nodes[name.replace('LowerArm','Hand')].getWorldPosition(new THREE.Vector3()).sub(node.getWorldPosition(new THREE.Vector3())).normalize();
      directionChange=previousDirections[name] ? THREE.MathUtils.radToDeg(direction.angleTo(previousDirections[name])) : 0;
      previousDirections[name]=direction;
    }
    if (previous[name]) {
      const angle=THREE.MathUtils.radToDeg(q.angleTo(previous[name]));
      const key=finger ? 'maxFingerStepDegrees' : 'maxArmStepDegrees';
      report[key]=Math.max(report[key],angle);
      if (!finger && angle>=report.maxArmStepDegrees) report.worstArmStep={name,time,angle,directionChange,
        shoulder:rig.nodes[(name.startsWith('left')?'left':'right')+'UpperArm'].getWorldPosition(new THREE.Vector3()).toArray(),
        wrist:rig.nodes[(name.startsWith('left')?'left':'right')+'Hand'].getWorldPosition(new THREE.Vector3()).toArray()};
      if (finger && angle>60) report.suddenFingerChanges.push({name,time,angle});
    }
    previous[name]=q;
  }
}
// Exact scrubbing must be independent of the preceding pose/history.
rig.apply(1.2); const before=Object.values(rig.nodes).map(node=>node.quaternion.toArray());
rig.apply(profile.duration-.1); rig.apply(1.2);
const after=Object.values(rig.nodes).map(node=>node.quaternion.toArray());
report.maxSeekDifference = Math.max(...after.flatMap((values,i)=>values.map((v,j)=>Math.abs(v-before[i][j]))));
if (report.maxSeekDifference > 1e-6) throw new Error('Retargeting depends on playback history');
if (!process.argv.includes('--raw')) {
  if (report.maxWristError>.04 || report.maxPinchError>.02) throw new Error('Retargeted contact drift exceeded the experimental tolerance');
  if (report.maxArmStepDegrees>35 || report.maxFingerStepDegrees>50) throw new Error('Retargeted motion contains an abrupt joint change');
  const hello=timeline.find(unit=>unit.word==='hello');
  const at=phase=>(hello.start_frame+phase*(hello.end_frame-hello.start_frame))/profile.fps;
  const baseline=new VRMSigningRig(skeletonFromVrm(bytes),profile);
  const foreheadGap=(avatar,time)=>{
    avatar.apply(time);
    const goal=avatar.nodes.head.localToWorld(new THREE.Vector3(...calibration.right_temple_contact));
    return avatar.tip('rightIndexDistal').distanceTo(goal);
  };
  report.helloContact={
    previousHoldGapMm:foreheadGap(baseline,at(.35))*1000,
    worstHoldGapMm:Math.max(...[.32,.34,.36,.38].map(phase=>foreheadGap(rig,at(phase))))*1000,
    releaseGapMm:foreheadGap(rig,at(.58))*1000,
  };
  if (report.helloContact.worstHoldGapMm>5 || report.helloContact.releaseGapMm<100) throw new Error('HELLO missed the forehead hold or outward release');
  const pose=(avatar,word,phase)=>{
    const unit=timeline.find(entry=>entry.word===word);
    avatar.apply((unit.start_frame+phase*(unit.end_frame-unit.start_frame))/profile.fps);
    const head=avatar.nodes.head;
    const tips=['Thumb','Index','Middle','Ring','Little'].map(finger=>head.worldToLocal(avatar.tip('right'+finger+'Distal')));
    const center=tips.reduce((sum,tip)=>sum.add(tip),new THREE.Vector3()).divideScalar(tips.length);
    const target=new THREE.Vector3(...calibration.nose_gather_contact);
    return {
      alignmentMm:Math.hypot(center.x-target.x,center.y-target.y)*1000,
      clearanceMm:(Math.min(...tips.map(tip=>tip.z))-target.z+.010)*1000,
      diameterMm:Math.max(...tips.flatMap(a=>tips.map(b=>a.distanceTo(b))))*1000,
      height:center.y,
    };
  };
  const prior=pose(baseline,'please',.31), near=pose(rig,'please',.31);
  const lowered=pose(rig,'please',.55), thanks=pose(rig,'thank you',.31);
  report.pleaseContact={
    previousAlignmentMm:prior.alignmentMm,
    noseAlignmentMm:near.alignmentMm,
    closestCapClearanceMm:near.clearanceMm,
    gatherDiameterMm:near.diameterMm,
    loweredDiameterMm:lowered.diameterMm,
    thankYouDiameterMm:thanks.diameterMm,
    outwardStrokeDropMm:(near.height-lowered.height)*1000,
  };
  if (near.alignmentMm>6 || near.clearanceMm<1 || near.diameterMm>32 || lowered.diameterMm>32
      || thanks.diameterMm-near.diameterMm<20 || report.pleaseContact.outwardStrokeDropMm<70) {
    throw new Error('PLEASE missed the nose, lost the gather, or became too similar to THANK YOU');
  }
}
fs.writeFileSync(path.join(root,process.argv.includes('--raw')?'data/vrm-review/geometry-raw.json':'data/vrm-review/geometry.json'),JSON.stringify(report,null,2));
console.log(JSON.stringify({...report,reachFailures:report.reachFailures.slice(0,8),suddenFingerChanges:report.suddenFingerChanges.slice(0,8)},null,2));
