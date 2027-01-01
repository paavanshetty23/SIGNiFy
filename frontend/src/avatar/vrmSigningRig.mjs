import * as THREE from 'three';
import calibration from './pixivCalibration.json' with {type:'json'};
import {facialMorphs} from './facialExpressions.mjs';
import {solidifyHands} from './handCollision.mjs';

const Q = () => new THREE.Quaternion();
const V = () => new THREE.Vector3();
const position = node => node.getWorldPosition(V());
const rotation = node => node.getWorldQuaternion(Q());
const clamp = THREE.MathUtils.clamp;
const isFinger = name => /^(left|right)(Thumb|Index|Middle|Ring|Little)/.test(name);

export function validateMotion(profile) {
  if (profile?.schema !== 'signify-motion-v1' || profile.coordinates !== 'Y-up/front+Z/metres') throw new Error('Unsupported signing motion profile');
  if (!(profile.fps > 0 && profile.fps <= 120) || !profile.frames?.length || profile.frames.length > 100000) throw new Error('Invalid motion timing');
  if (new Set(profile.bones).size !== profile.bones.length || profile.bones.length !== 44) throw new Error('Incomplete humanoid motion map');
  for (const name of profile.bones) {
    if (profile.rest[name]?.rotation?.length!==4 || profile.rest[name]?.position?.length!==3 || !profile.rest[name].rotation.every(Number.isFinite) || !profile.rest[name].position.every(Number.isFinite)) throw new Error(`Missing rest frame: ${name}`);
  }
  for (const frame of profile.frames) {
    if (frame.rotations.length !== profile.bones.length*4 || !frame.rotations.every(Number.isFinite)) throw new Error('Invalid joint rotations');
    for (let i=0;i<frame.rotations.length;i+=4) {
      if (Math.abs(Math.hypot(...frame.rotations.slice(i,i+4))-1)>.001) throw new Error('Invalid joint quaternion norm');
    }
    if (frame.eyes?.length!==3 || !frame.eyes.every(Number.isFinite) || !Object.values(frame.positions).every(p => p.length === 3 && p.every(Number.isFinite))) throw new Error('Invalid contact anchors');
    if (frame.pinch?.length!==2 || !frame.pinch.every(v=>Number.isFinite(v)&&v>=0&&v<=1) || !frame.expressions || !Object.values(frame.expressions).every(Number.isFinite)) throw new Error('Invalid hand or face cues');
  }
}

function semanticPalm(rest, side) {
  const origin = rest[side+'Hand'].position;
  const forward = rest[side+'MiddleProximal'].position.clone().sub(origin).normalize();
  const lateral = rest[side+'IndexProximal'].position.clone().sub(rest[side+'LittleProximal'].position).normalize();
  const normal = side === 'right' ? lateral.clone().cross(forward) : forward.clone().cross(lateral);
  normal.normalize();
  const x = forward.clone().cross(normal).normalize();
  return Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, forward, normal));
}

function setWorldRotation(node, value) {
  node.quaternion.copy(rotation(node.parent).invert().multiply(value));
  node.updateWorldMatrix(false, true);
}

function segmentFrame(direction, normal) {
  const y=direction.clone().normalize();
  const z=normal.clone().addScaledVector(y,-normal.dot(y)).normalize();
  return Q().setFromRotationMatrix(new THREE.Matrix4().makeBasis(y.clone().cross(z).normalize(),y,z));
}

const TWO_HAND_SIGNS = ['sorry', 'help', 'happy', 'friend', 'home', 'school', 'sleep', 'fine', 'want', 'read', 'book', 'love', 'husband'];
const ONE_HAND_POLISH = ['good', 'what', 'no', 'like'];

export class VRMSigningRig {
  constructor(vrm, profile, {smoothing=true, timeline=[]} = {}) {
    validateMotion(profile);
    this.vrm = vrm;
    this.profile = profile;
    this.faceContacts = timeline.filter(unit => ['hello','please','food','eat','drink', ...TWO_HAND_SIGNS, ...ONE_HAND_POLISH].includes(unit.word) && !unit.unsupported
      // Per-word corrections are tuned to the authored poses; automatic motion carries its own contact.
      && unit.motion_source !== 'auto'
      && Number.isFinite(unit.start_frame) && Number.isFinite(unit.end_frame) && unit.end_frame > unit.start_frame);
    this.automaticUnits = timeline.filter(unit => unit.motion_source === 'auto');
    this.nodes = Object.fromEntries(profile.bones.map(name => [name, vrm.humanoid.getNormalizedBoneNode(name)]));
    const missing = profile.bones.filter(name => !this.nodes[name]);
    if (missing.length) throw new Error(`Avatar is missing required signing joints: ${missing.join(', ')}`);
    vrm.scene.updateMatrixWorld(true);
    this.sourceRest = Object.fromEntries(profile.bones.map(name => [name, {
      position: V().fromArray(profile.rest[name].position), rotation: Q().fromArray(profile.rest[name].rotation),
    }]));
    this.targetRest = Object.fromEntries(profile.bones.map(name => [name, {position: position(this.nodes[name]), rotation: rotation(this.nodes[name])}]));
    this.sourceInverse = Object.fromEntries(profile.bones.map(name => [name, this.sourceRest[name].rotation.clone().invert()]));
    this.palm = {};
    this.correction = {};
    this.lengths = {};
    this.fingerTips = {};
    this.fingerHinges = {};
    this.thumbAlignment = {};
    this.handScale = {};
    this.armFrames = {};
    for (const side of ['left', 'right']) {
      this.palm[side] = semanticPalm(this.targetRest, side);
      this.correction[side] = semanticPalm(this.sourceRest, side).multiply(this.palm[side].clone().invert());
      this.lengths[side] = [this.targetRest[side+'LowerArm'].position.distanceTo(this.targetRest[side+'UpperArm'].position), this.targetRest[side+'Hand'].position.distanceTo(this.targetRest[side+'LowerArm'].position)];
      for (const [part,child] of [['UpperArm','LowerArm'],['LowerArm','Hand']]) {
        const name=side+part;
        // With arms out and palms down the elbow folds forward, so its hinge is vertical.
        const restFrame=segmentFrame(this.targetRest[side+child].position.clone().sub(this.targetRest[name].position),new THREE.Vector3(0,side==='right'?-1:1,0));
        this.armFrames[name]=restFrame.invert().multiply(this.targetRest[name].rotation);
      }
      const middle = this.targetRest[side+'MiddleDistal'].position;
      const segment = V().fromArray(calibration.fingertip_local_offsets[side+'MiddleDistal']).length();
      const reach = middle.distanceTo(this.targetRest[side+'Hand'].position) + segment;
      this.handScale[side] = clamp(reach/.151, .65, 1.35);
      for (const finger of ['Thumb', 'Index', 'Middle', 'Ring', 'Little']) {
        const distal = side+finger+'Distal';
        this.fingerTips[distal] = V().fromArray(calibration.fingertip_local_offsets[distal]);
        if (finger === 'Thumb') {
          const parts=['Metacarpal','Proximal','Distal'];
          parts.forEach((part,index)=>{
            const name=side+finger+part, next=side+finger+parts[Math.min(index+1,2)];
            const sourceDirection=index<2
              ? this.sourceRest[next].position.clone().sub(this.sourceRest[name].position)
              : this.sourceRest[name].position.clone().sub(this.sourceRest[side+'ThumbProximal'].position);
            const targetDirection=index<2
              ? this.targetRest[next].position.clone().sub(this.targetRest[name].position)
              : this.fingerTips[distal].clone().applyQuaternion(this.targetRest[distal].rotation);
            // The source has parallel thumb phalanges; this avatar has an
            // abducted rest thumb. Match segment directions, not just angles.
            const expected=sourceDirection.normalize().applyQuaternion(this.correction[side].clone().invert());
            this.thumbAlignment[name]=Q().setFromUnitVectors(targetDirection.normalize(),expected);
          });
        }
        if (finger !== 'Thumb') {
          const normal=new THREE.Vector3(0,0,1).applyQuaternion(this.palm[side]);
          for (const part of ['Intermediate','Distal']) {
            const name=side+finger+part;
            const direction=part==='Intermediate'
              ? this.targetRest[distal].position.clone().sub(this.targetRest[name].position)
              : this.fingerTips[distal].clone().applyQuaternion(this.targetRest[distal].rotation);
            this.fingerHinges[name]=direction.normalize().cross(normal).normalize().applyQuaternion(this.targetRest[name].rotation.clone().invert());
          }
        }
      }
    }
    this.shoulderScale = this.targetRest.leftUpperArm.position.distanceTo(this.targetRest.rightUpperArm.position)/.44;
    const targetEyeNodes = ['leftEye', 'rightEye'].map(name => vrm.humanoid.getNormalizedBoneNode(name));
    if (targetEyeNodes.some(node => !node)) throw new Error('Signing avatar needs calibrated eye anchors');
    this.eyes = targetEyeNodes;
    // Bundled avatar calibration measured from the actual iris vertices.
    // VRM eye-bone pivots sit ~5.9 cm behind the visible eyes; treating those
    // pivots as face contact anchors puts signing hands inside the head/torso.
    this.eyeSurfaceOffset=V().fromArray(calibration.eye_surface_offset_from_eye_bone_midpoint);
    const eyeY = (position(targetEyeNodes[0]).y+position(targetEyeNodes[1]).y)/2;
    this.torsoScale = (eyeY-this.targetRest.hips.position.y)/(1.586-.95);
    this.morphs = [];
    vrm.scene.traverse(object => {
      if (object.morphTargetDictionary) this.morphs.push(object);
    });
    this.lastDiagnostics = {};
    this.expressionOptions = {mood:'auto',intensity:1,blink:true};
    if (smoothing) this.bakeSmoothMotion();
  }

  bakeSmoothMotion() {
    const p=this.profile, size=p.bones.length*4;
    const raw=[], wrists=[], contacts=[];
    this.baking=true;
    this.forearmTwist={};
    for (let i=0; i<p.frames.length; i++) {
      this.contactGoals={};
      this.applyDirect((i+1)/p.fps);
      raw.push(p.bones.flatMap(name=>(isFinger(name)?this.nodes[name].quaternion:rotation(this.nodes[name])).toArray()));
      wrists.push(['left','right'].map(side=>position(this.nodes[side+'Hand']).toArray()));
      contacts.push(Object.fromEntries(Object.entries(this.contactGoals).map(([name,goal])=>{
        const hand=this.nodes[(name.startsWith('left')?'left':'right')+'Hand'];
        return [name,hand.worldToLocal(goal.clone())];
      })));
    }
    // Symmetric offline world-space filtering has no seek/history lag. Filtering
    // paired arm frames in world space keeps folded segments together. Fingers
    // use local joint frames so wrist rotation cannot distort knuckle flexion.
    // Facial grammar cues remain unfiltered.
    const filtered=raw.map((frame,index)=>{
      const result=new Float32Array(size);
      p.bones.forEach((name,bone)=>{
        const offset=bone*4;
        if (!/^(left|right)/.test(name)) { result.set(frame.slice(offset,offset+4),offset); return; }
        const center=Q().fromArray(frame,offset), sum=[0,0,0,0];
        for (let step=-2; step<=2; step++) {
          const q=Q().fromArray(raw[clamp(index+step,0,raw.length-1)],offset);
          const weight=(3-Math.abs(step))*(q.dot(center)<0?-1:1);
          q.toArray().forEach((value,k)=>{sum[k]+=value*weight;});
        }
        result.set(Q().fromArray(sum).normalize().toArray(),offset);
      });
      return result;
    });
    this.cache={rotations:filtered,wrists,contacts};
    // The hand-built signs carry their own tuned contacts.
    if (this.automaticUnits.length) solidifyHands(this);
    this.baking=false;
  }

  sample(time) {
    const p = this.profile;
    const f = clamp(time*p.fps-1, 0, p.frames.length-1);
    const a = p.frames[Math.floor(f)], b = p.frames[Math.min(Math.floor(f)+1, p.frames.length-1)], t = f-Math.floor(f);
    const rotations = {};
    for (let i=0; i<p.bones.length; i++) rotations[p.bones[i]] = Q().fromArray(a.rotations, i*4).slerp(Q().fromArray(b.rotations, i*4), t);
    return {rotations, eyes: V().fromArray(a.eyes).lerp(V().fromArray(b.eyes), t),
      positions: Object.fromEntries(Object.keys(a.positions).map(name => [name, V().fromArray(a.positions[name]).lerp(V().fromArray(b.positions[name]), t)])),
      expressions: Object.fromEntries(Object.keys(a.expressions).map(name => [name, THREE.MathUtils.lerp(a.expressions[name], b.expressions[name] || 0, t)])),
      pinch: a.pinch.map((v, i) => THREE.MathUtils.lerp(v, b.pinch[i], t))};
  }

  apply(time, faceCue) {
    if (!this.cache) return this.applyDirect(time, faceCue);
    const f=clamp(time*this.profile.fps-1,0,this.profile.frames.length-1), a=Math.floor(f), b=Math.min(a+1,this.profile.frames.length-1), t=f-a;
    this.profile.bones.forEach((name,i)=>{
      const q=Q().fromArray(this.cache.rotations[a],i*4).normalize().slerp(Q().fromArray(this.cache.rotations[b],i*4).normalize(),t).normalize();
      if (isFinger(name)) {
        this.nodes[name].quaternion.copy(q);
        this.nodes[name].updateWorldMatrix(false,true);
      } else setWorldRotation(this.nodes[name],q);
    });
    let wristError=0, pinchError=0;
    const sourceFrame=this.sample(time);
    const contactGoals={};
    for (const name of Object.keys(this.cache.contacts[a])) {
      const second=this.cache.contacts[b][name];
      if (second) {
        const hand=this.nodes[(name.startsWith('left')?'left':'right')+'Hand'];
        contactGoals[name]=hand.localToWorld(this.cache.contacts[a][name].clone().lerp(second,t));
      }
    }
    // Restore gathered fingertip targets after arm smoothing. This keeps the
    // temporal filter from opening a pinch during a contact/hold.
    for (const [index,side] of ['left','right'].entries()) {
      if (contactGoals[side+'ThumbDistal']) {
        // The baked pose already includes the initial gather. Reapply contact
        // correction gradually so the first detected pinch cannot snap a digit.
        const weight = THREE.MathUtils.smoothstep(sourceFrame.pinch[index], .35, 1);
        if (weight > 0) this.solvePinch(side, weight, contactGoals);
      }
    }
    this.applyFaceCue(sourceFrame.expressions, time, faceCue);
    this.vrm.humanoid.update(); this.vrm.nodeConstraintManager?.update();
    this.vrm.scene.updateMatrixWorld(true);
    ['left','right'].forEach((side,i)=>{
      const goal=V().fromArray(this.cache.wrists[a][i]).lerp(V().fromArray(this.cache.wrists[b][i]),t);
      wristError=Math.max(wristError,position(this.nodes[side+'Hand']).distanceTo(goal));
    });
    for (const [name,goal] of Object.entries(contactGoals)) {
      if (sourceFrame.pinch[name.startsWith('left')?0:1]>.99) pinchError=Math.max(pinchError,this.tip(name).distanceTo(goal));
    }
    return this.lastDiagnostics={wristError,pinchError,fingerBones:30};
  }

  applyDirect(time, faceCue) {
    const frame = this.sample(time);
    const frameNumber = time * this.profile.fps;
    const contact = this.faceContacts.find(unit => frameNumber >= unit.start_frame && frameNumber < unit.end_frame);
    const phase = contact && (frameNumber-contact.start_frame)/(contact.end_frame-contact.start_frame);
    const authoredPhase = contact && THREE.MathUtils.lerp(
      contact.motion_phase_start ?? 0,
      contact.motion_phase_end ?? 1,
      (frameNumber-contact.start_frame)/Math.max(1, (contact.motion_end_frame ?? contact.end_frame)-contact.start_frame)
    );
    const automatic = this.automaticUnits.some(unit => frameNumber >= unit.start_frame && frameNumber < unit.end_frame);
    const wanted = {};
    // Parent-before-child order is required by world -> local conversion.
    for (const name of this.profile.bones) {
      const side = name.startsWith('left') ? 'left' : name.startsWith('right') ? 'right' : null;
      const isHand = side && !['Shoulder', 'UpperArm', 'LowerArm'].some(part => name === side+part);
      let q = frame.rotations[name].clone().multiply(this.sourceInverse[name]);
      if (isHand) q.multiply(this.correction[side]);
      if (this.thumbAlignment[name]) q.multiply(this.thumbAlignment[name]);
      q.multiply(this.targetRest[name].rotation);
      wanted[name] = q;
      setWorldRotation(this.nodes[name], q);
    }
    const eyes = position(this.eyes[0]).add(position(this.eyes[1])).multiplyScalar(.5)
      .add(this.eyeSurfaceOffset.clone().applyQuaternion(rotation(this.nodes.head).multiply(this.targetRest.head.rotation.clone().invert())));
    const twoHand = contact && TWO_HAND_SIGNS.includes(contact.word)
      ? this.computeTwoHandPose(contact.word, authoredPhase, wanted)
      : contact && ONE_HAND_POLISH.includes(contact.word)
        ? this.computeOneHandPolish(contact.word, authoredPhase, wanted)
        : null;
    let wristError = 0, pinchError = 0;
    for (const [index, side] of ['left', 'right'].entries()) {
      const mapPoint = point => {
        const delta = point.clone().sub(frame.eyes);
        const face = THREE.MathUtils.smoothstep(delta.y, -.45, -.20);
        return eyes.clone().add(new THREE.Vector3(delta.x*THREE.MathUtils.lerp(this.shoulderScale, this.handScale[side], face), delta.y*THREE.MathUtils.lerp(this.torsoScale, this.handScale[side], face), delta.z*this.handScale[side]));
      };
      const target = mapPoint(frame.positions[side+'Hand']);
      if (automatic) target.add(this.handSpacing(side, frame, mapPoint));
      if (twoHand?.wrists?.[side]) target.lerp(twoHand.wrists[side], twoHand.weight);
      if (side === 'right' && contact?.word === 'hello') this.alignHelloContact(phase, target, wanted);
      const elbowGuide = mapPoint(frame.positions[side+'LowerArm']);
      const pole = twoHand?.poles?.[side] ?? (automatic ? this.sourcePole(side, frame) : null);
      this.solveArm(side, target, elbowGuide, pole);
      if (automatic) this.clearTorso(side, target, elbowGuide, pole, wanted[side+'Hand']);
      this.turnForearm(side, wanted[side+'Hand']);
      setWorldRotation(this.nodes[side+'Hand'], wanted[side+'Hand']);
      // IK changes parent rotations; restore independently sampled finger frames.
      for (const name of this.profile.bones.filter(n => n.startsWith(side) && !['Shoulder','UpperArm','LowerArm','Hand'].some(part => n === side+part))) setWorldRotation(this.nodes[name], wanted[name]);
      this.limitThumb(side);
      wristError = Math.max(wristError, position(this.nodes[side+'Hand']).distanceTo(target));
      if (frame.pinch[index] > .01 && !twoHand?.skipPinch?.[side]) pinchError = Math.max(pinchError, this.solvePinch(side, frame.pinch[index]));
      if (twoHand?.ringWeight?.[side] > .01) this.solveThumbIndexRing(side, twoHand.ringWeight[side]);
      if (side === 'right' && contact?.word === 'husband') {
        this.alignHusbandLip(authoredPhase, elbowGuide);
      }
      if (side === 'right' && contact?.word === 'please') {
        this.alignPleaseContact(phase,frame.pinch[index],elbowGuide);
      }
      if (side === 'right' && contact?.word === 'food') {
        this.alignFoodContact(authoredPhase,frame.pinch[index],elbowGuide);
      }
      if (side === 'right' && ['eat','drink'].includes(contact?.word)) {
        if (contact.word === 'eat') this.alignFoodContact(authoredPhase,frame.pinch[index],elbowGuide,true);
        else this.alignDrinkContact(authoredPhase,elbowGuide);
      }
    }
    // Disable time-history spring simulation for deterministic seeking. Raw
    // humanoid, constraints and expressions still update through the VRM runtime.
    if (!this.baking) {
      this.applyFaceCue(frame.expressions, time, faceCue);
      this.vrm.humanoid.update();
      this.vrm.nodeConstraintManager?.update();
      this.vrm.scene.updateMatrixWorld(true);
    }
    this.lastDiagnostics = {wristError, pinchError, fingerBones: 30};
    return this.lastDiagnostics;
  }

  alignHelloContact(phase, wristTarget, wanted) {
    // Blend into the authored forehead hold, then release into the outward stroke.
    const weight = THREE.MathUtils.smoothstep(phase,.22,.30) * (1-THREE.MathUtils.smoothstep(phase,.40,.49));
    if (!weight) return;
    const hand = this.nodes.rightHand;
    const palm = wanted.rightHand.clone().multiply(this.targetRest.rightHand.rotation.clone().invert()).multiply(this.palm.right);
    const head = this.nodes.head;
    const headRotation = rotation(head);
    const forward = V().set(0,1,0).applyQuaternion(palm);
    const facing = V().set(.35,0,1).applyQuaternion(headRotation);
    const turn = segmentFrame(forward, facing).multiply(palm.invert());
    const correction = Q().slerp(turn,weight);
    const tipOffset = this.tip('rightIndexDistal').sub(position(hand)).applyQuaternion(correction);
    const temple = head.localToWorld(V().fromArray(calibration.right_temple_contact));
    wristTarget.lerp(temple.sub(tipOffset),weight);
    for (const name of this.profile.bones) {
      if (name === 'rightHand' || (name.startsWith('right') && isFinger(name))) wanted[name].premultiply(correction);
    }
  }

  alignPleaseContact(phase, gather, elbowGuide) {
    const smoothstep = THREE.MathUtils.smoothstep;
    const weight = smoothstep(phase,.20,.28) * (1-smoothstep(phase,.35,.43)) * smoothstep(gather,.65,.95);
    if (!weight) return;
    const head = this.nodes.head;
    const tips = ['Thumb','Index','Middle','Ring','Little'].map(finger =>
      head.worldToLocal(this.tip('right'+finger+'Distal')));
    const center = tips.reduce((sum,tip)=>sum.add(tip),V()).divideScalar(tips.length);
    const goal = V().fromArray(calibration.nose_gather_contact);
    // Keep the closest cap in front of the nose while bringing the center up.
    const depthSpread = center.z-Math.min(...tips.map(tip=>tip.z));
    goal.z += Math.max(0,depthSpread-.006);
    const delta = head.localToWorld(goal).sub(head.localToWorld(center)).multiplyScalar(weight);
    this.moveRightHand(delta,elbowGuide);
  }

  alignHusbandLip(phase, elbowGuide) {
    const smoothstep = THREE.MathUtils.smoothstep;
    const weight = smoothstep(phase, .10, .15) * (1 - smoothstep(phase, .21, .27));
    if (!weight) return;
    const head = this.nodes.head;
    const index = head.worldToLocal(this.tip('rightIndexDistal'));
    const thumb = head.worldToLocal(this.tip('rightThumbDistal'));
    const center = index.clone().lerp(thumb, .5);
    const goal = V().fromArray(calibration.lip_surface).add(V().set(-.023, .009, .004));
    goal.z += Math.abs(index.z - thumb.z) / 2;
    this.moveRightHand(head.localToWorld(goal).sub(head.localToWorld(center)).multiplyScalar(weight), elbowGuide);
  }

  alignFoodContact(phase, gather, elbowGuide, isEat=false) {
    const smoothstep = THREE.MathUtils.smoothstep;
    const head = this.nodes.head;
    const lip = V().fromArray(calibration.lip_surface);
    const tips = ['Thumb','Index','Middle','Ring','Little'].map(finger =>
      head.worldToLocal(this.tip('right'+finger+'Distal')));
    const center = tips.reduce((sum,tip)=>sum.add(tip),V()).divideScalar(tips.length);
    const hold = isEat
      ? smoothstep(phase,.25,.30) * (1-smoothstep(phase,.51,.59))
      : smoothstep(phase,.16,.22) * (1-smoothstep(phase,.52,.61));
    const nearLip = 1-smoothstep(Math.abs(center.y-lip.y),.036,.072);
    const weight = hold * nearLip * smoothstep(gather,.65,.95);
    if (!weight) return;
    // Lift the cluster as a unit. Apply a depth offset to the existing pulse
    // trajectory instead of locking either pulse to a static lip point.
    const nearest = Math.min(...tips.map(tip=>tip.z));
    const depth = Math.max(isEat ? .023 : .018,lip.z+.003-nearest);
    const goal = V().set(lip.x,lip.y,center.z+depth);
    const delta = head.localToWorld(goal).sub(head.localToWorld(center)).multiplyScalar(weight);
    this.moveRightHand(delta,elbowGuide);
  }

  alignDrinkContact(phase,elbowGuide) {
    const smoothstep = THREE.MathUtils.smoothstep;
    const weight = smoothstep(phase,.27,.37) * (1-smoothstep(phase,.52,.61));
    if (!weight) return;
    const head = this.nodes.head;
    const lip = V().fromArray(calibration.lip_surface).add(V().set(-.006,.002,.007));
    const thumb = head.worldToLocal(this.tip('rightThumbDistal'));
    const nearMouth = ['Index','Middle','Ring','Little'].map(finger =>
      head.worldToLocal(this.tip('right'+finger+'Distal')))
      .filter(tip => Math.abs(tip.x-thumb.x) < .033 && Math.abs(tip.y-thumb.y) < .028);
    const nearestFinger = Math.min(thumb.z,...nearMouth.map(tip=>tip.z));
    // Keep the fingers on the camera side of the lip plane while the thumb
    // leads the motion. Preserve the authored wrist tilt through the hold.
    lip.z += Math.max(0, thumb.z-nearestFinger-.004);
    const delta = head.localToWorld(lip).sub(head.localToWorld(thumb)).multiplyScalar(weight);
    this.moveRightHand(delta,elbowGuide);
  }

  moveRightHand(delta,elbowGuide) {
    const hand = this.nodes.rightHand;
    const wrist = position(hand), orientation = rotation(hand);
    this.solveArm('right',wrist.clone().add(delta),elbowGuide);
    setWorldRotation(hand,orientation);
    // Finger joints retain their solved local rotations. Their cached goals move
    // with the wrist too, so the smoothing pass cannot undo the gather.
    if (this.baking) {
      const moved = position(hand).sub(wrist);
      for (const [name,point] of Object.entries(this.contactGoals)) {
        if (name.startsWith('right')) point.add(moved);
      }
    }
  }

  setHandTarget(side, dir, palmNormal, weight, wanted) {
    const targetPalm = segmentFrame(dir, palmNormal);
    const targetHand = targetPalm.multiply(this.palm[side].clone().invert()).multiply(this.targetRest[side+'Hand'].rotation);
    wanted[side+'Hand'].slerp(targetHand, weight);
  }

  setFingersFlat(side, weight, wanted, {spread=0, thumbAbduct=0, curl=0} = {}) {
    const fingers = ['Index', 'Middle', 'Ring', 'Little'];
    const splay = {Index: -spread, Middle: -spread * .28, Ring: spread * .32, Little: spread * 1.15};
    const sideSign = side === 'left' ? -1 : 1;
    const palmAxis = new THREE.Vector3(0, 0, 1).applyQuaternion(this.palm[side]).normalize();
    for (const finger of fingers) {
      const splayAxis = palmAxis.clone().applyQuaternion(this.targetRest[side+'Hand'].rotation.clone().invert());
      for (const part of ['Proximal', 'Intermediate', 'Distal']) {
        const name = side + finger + part;
        const parentName = part === 'Proximal' ? side+'Hand' : side+finger+(part === 'Intermediate' ? 'Proximal' : 'Intermediate');
        let flatWorld = wanted[parentName].clone().multiply(this.targetRest[parentName].rotation.clone().invert()).multiply(this.targetRest[name].rotation);
        if (part === 'Proximal' && spread > 0) {
          const handFrame = wanted[side+'Hand'].clone().multiply(this.targetRest[side+'Hand'].rotation.clone().invert());
          const qSpread = Q().setFromAxisAngle(splayAxis.clone().applyQuaternion(handFrame).normalize(), sideSign * splay[finger]);
          flatWorld = qSpread.multiply(flatWorld);
        }
        if (curl !== 0) {
          const hingeWorld = (this.fingerHinges[side+finger+(part==='Proximal'?'Intermediate':part)] ?? this.fingerHinges[side+finger+'Intermediate'])
            .clone().applyQuaternion(flatWorld).normalize();
          const amt = part === 'Proximal' ? curl * .85 : part === 'Intermediate' ? curl * 1.1 : curl * .7;
          flatWorld = Q().setFromAxisAngle(hingeWorld, amt).multiply(flatWorld);
        }
        wanted[name].slerp(flatWorld, weight);
      }
    }
    const thumbSpread = sideSign * -thumbAbduct;
    for (const [idx, [part, prev]] of [['Metacarpal', side+'Hand'], ['Proximal', side+'ThumbMetacarpal'], ['Distal', side+'ThumbProximal']].entries()) {
      const name = side + 'Thumb' + part;
      let flatWorld = wanted[prev].clone().multiply(this.targetRest[prev].rotation.clone().invert()).multiply(this.targetRest[name].rotation);
      if (idx === 0 && thumbAbduct > 0) {
        const handFrame = wanted[side+'Hand'].clone().multiply(this.targetRest[side+'Hand'].rotation.clone().invert());
        const qAb = Q().setFromAxisAngle(palmAxis.clone().applyQuaternion(handFrame).normalize(), thumbSpread);
        flatWorld = qAb.multiply(flatWorld);
      }
      wanted[name].slerp(flatWorld, weight * .85);
    }
  }

  solveThumbIndexRing(side, weight) {
    // Bring thumb and index tips cleanly into contact while leaving Middle/Ring/Little fanned up.
    const hand = this.nodes[side+'Hand'];
    const semantic = rotation(hand).multiply(this.targetRest[side+'Hand'].rotation.clone().invert()).multiply(this.palm[side]);
    const scale = this.handScale[side];
    const target = position(hand).add(V().set(side === 'left' ? -.018 : .018, .105 * scale, .052 * scale).applyQuaternion(semantic));
    for (const finger of ['Thumb', 'Index']) {
      const suffixes = finger === 'Thumb' ? ['Metacarpal', 'Proximal', 'Distal'] : ['Proximal', 'Intermediate', 'Distal'];
      const chain = suffixes.map(s => this.nodes[side+finger+s]);
      const initial = new Map(chain.map(n => [n, n.quaternion.clone()]));
      const distal = side + finger + 'Distal';
      for (let iter = 0; iter < 12; iter++) {
        for (let j = 2; j >= 0; j--) {
          const node = chain[j], p = position(node);
          const from = this.tip(distal).sub(p).normalize(), to = target.clone().sub(p).normalize();
          let change = Q().setFromUnitVectors(from, to);
          const ang = 2 * Math.acos(clamp(Math.abs(change.w), 0, 1));
          if (ang > .35) change.slerp(Q(), 1 - .35 / ang);
          setWorldRotation(node, change.multiply(rotation(node)));
        }
      }
      chain.forEach(n => { n.quaternion.copy(initial.get(n).slerp(n.quaternion, weight)); n.updateWorldMatrix(false, true); });
    }
  }

  computeOneHandPolish(word, phase, wanted) {
    const smoothstep = THREE.MathUtils.smoothstep;
    if (word === 'good' || word === 'like') {
      const lo = word === 'like' ? .18 : .22;
      const hi = word === 'like' ? .52 : .66;
      const weight = smoothstep(phase, lo, lo + .08) * (1 - smoothstep(phase, hi, hi + .10));
      if (!weight) return null;
      this.setFingersFlat('right', weight, wanted, {spread: .12});
      return { weight, ringWeight: { right: weight }, skipPinch: { right: true } };
    }
    if (word === 'what' || word === 'no') {
      const lo = word === 'what' ? .24 : .22;
      const hi = word === 'what' ? .68 : .76;
      const weight = smoothstep(phase, lo, lo + .08) * (1 - smoothstep(phase, hi, hi + .10));
      if (!weight) return null;
      this.setFingersFlat('right', weight, wanted, {spread: .20, thumbAbduct: .38});
      return { weight };
    }
    return null;
  }

  computeTwoHandPose(word, phase, wanted) {
    const smoothstep = THREE.MathUtils.smoothstep;
    const head = this.nodes.head;
    const headRot = rotation(head);
    const chestY = this.targetRest.leftUpperArm.position.y;
    const bodyCenter = V().set(0, chestY, this.targetRest.hips.position.z);
    const softPoles = {
      left: V().set(.42, -.88, .65).normalize(),
      right: V().set(-.42, -.88, .65).normalize(),
    };

    if (word === 'husband') {
      const close = smoothstep(phase, .12, .17) * (1 - smoothstep(phase, .21, .26));
      const weight = smoothstep(phase, .26, .36) * (1 - smoothstep(phase, .57, .67));
      const wrists = {};
      for (const side of ['right', 'left']) {
        const sign = side === 'right' ? 1 : -1;
        this.setHandTarget(side, V().set(sign, 0, 0), V().set(0, -sign, 0), weight, wanted);
        this.setFingersFlat(side, weight, wanted, {thumbAbduct: .18});
        wrists[side] = bodyCenter.clone().add(V().set(-sign * .104, -.13 + sign * .012, .23));
      }
      return { weight, wrists, poles: softPoles, ringWeight: {right: close}, skipPinch: {right: true, left: true} };
    }

    if (word === 'sleep') {
      const weight = smoothstep(phase, .18, .30) * (1 - smoothstep(phase, .64, .76));
      if (!weight) return null;
      const up = V().set(.08, .99, .10).normalize().applyQuaternion(headRot);
      const cheekNormal = V().set(1, 0, 0).applyQuaternion(headRot).normalize();
      for (const side of ['left', 'right']) {
        this.setHandTarget(side, up, side === 'left' ? cheekNormal.clone().negate() : cheekNormal, weight, wanted);
        this.setFingersFlat(side, weight, wanted);
      }
      return {
        weight,
        wrists: { left: head.localToWorld(V().set(.115, -.055, .145)), right: head.localToWorld(V().set(.091, -.055, .148)) },
        poles: { left: V().set(.30, -.90, .85).normalize(), right: V().set(-.35, -.85, .80).normalize() },
      };
    }

    if (word === 'sorry') {
      const weight = smoothstep(phase, .31, .39) * (1 - smoothstep(phase, .64, .73));
      if (!weight) return null;
      const up = V().set(0, .98, .18).normalize();
      for (const side of ['left', 'right']) {
        this.setHandTarget(side, up, V().set(side === 'left' ? -1 : 1, 0, 0), weight, wanted);
        this.setFingersFlat(side, weight, wanted);
      }
      return {
        weight,
        wrists: { left: head.localToWorld(V().set(.012, -.165, .225)), right: head.localToWorld(V().set(-.012, -.165, .225)) },
        poles: softPoles,
        skipPinch: { left: true, right: true },
      };
    }

    if (word === 'home') {
      const weight = smoothstep(phase, .28, .38) * (1 - smoothstep(phase, .63, .73));
      if (!weight) return null;
      // Plan from the actual middle fingertip, including its lateral offset
      // from the wrist. A scalar hand length can make the tips cross.
      const wrists = {};
      for (const side of ['left', 'right']) {
        const sign = side === 'right' ? 1 : -1;
        const direction = V().set(sign * .47, .88, 0);
        const normal = V().set(sign * .88, -.47, 0);
        this.setHandTarget(side, direction, normal, weight, wanted);
        this.setFingersFlat(side, weight, wanted);
        const hand = this.targetRest[side+'Hand'];
        const distal = side+'MiddleDistal';
        const restTip = this.targetRest[distal];
        const offset = this.fingerTips[distal].clone().applyQuaternion(restTip.rotation)
          .add(restTip.position).sub(hand.position);
        const turn = wanted[side+'Hand'].clone().multiply(hand.rotation.clone().invert());
        const halfGap = .003 + (1 - weight) * .045;
        const peak = head.localToWorld(V().set(-sign * halfGap, .012, .20));
        wrists[side] = peak.sub(offset.applyQuaternion(turn));
      }
      return { weight, wrists, poles: softPoles, skipPinch: {left: true, right: true} };
    }

    if (word === 'school') {
      const weight = smoothstep(phase, .23, .31) * (1 - smoothstep(phase, .70, .79));
      if (!weight) return null;
      // ISLRTC school: flat hands side-by-side touching along PINKY edges, thumbs out,
      // palms facing UP and BACK toward signer (like an open book).
      const tilt = smoothstep(phase, .45, .56);
      const yOff = THREE.MathUtils.lerp(-.14, -.19, tilt);
      const zOff = THREE.MathUtils.lerp(.23, .26, tilt);
      const dirBack = THREE.MathUtils.lerp(-.28, -.46, tilt);
      const dirUp = Math.sqrt(1 - dirBack * dirBack);
      const dir = V().set(0, dirUp, dirBack).normalize();
      const palm = V().set(0, -dirBack, -dirUp).normalize();
      for (const side of ['left', 'right']) {
        this.setHandTarget(side, dir, palm, weight, wanted);
        this.setFingersFlat(side, weight, wanted, {thumbAbduct: .38});
      }
      return {
        weight,
        wrists: { left: head.localToWorld(V().set(.031, yOff, zOff)), right: head.localToWorld(V().set(-.031, yOff, zOff)) },
        poles: softPoles,
      };
    }

    if (word === 'help') {
      const weight = smoothstep(phase, .24, .32) * (1 - smoothstep(phase, .52, .60));
      if (!weight) return null;
      // ISLRTC help: right thumb-up fist sits squarely on upturned flat left palm, rising together.
      const lift = smoothstep(phase, .30, .46);
      const base = bodyCenter.clone().add(V().set(0, THREE.MathUtils.lerp(-.10, -.01, lift), THREE.MathUtils.lerp(.24, .32, lift)));
      const lDir = V().set(-1, .08, .08).normalize();
      const lPalm = V().set(0, .99, -.14).normalize();
      this.setHandTarget('left', lDir, lPalm, weight, wanted);
      this.setFingersFlat('left', weight, wanted, {thumbAbduct: .35});
      const rDir = V().set(0, .18, .98).normalize();
      const rPalm = V().set(1, 0, 0).normalize();
      this.setHandTarget('right', rDir, rPalm, weight, wanted);
      // Support point: upturned left palm center ~6.2 cm from left wrist; right fist base sits 2.8 cm above.
      const leftWrist = base.clone().add(V().set(.062, -.026, 0));
      const rightWrist = base.clone().add(V().set(.002, .016, -.030));
      return {
        weight,
        wrists: { left: leftWrist, right: rightWrist },
        poles: softPoles,
      };
    }

    if (word === 'friend') {
      const weight = smoothstep(phase, .36, .43) * (1 - smoothstep(phase, .64, .72));
      if (!weight) return null;
      // Asymmetric interlocking handshake clasp with gentle friendly up-down shake.
      const shake = .012 * Math.sin((phase - .43) / .21 * Math.PI * 2) * smoothstep(phase, .43, .46) * (1 - smoothstep(phase, .61, .64));
      const center = bodyCenter.clone().add(V().set(0, -.08 + shake, .25));
      this.setHandTarget('left', V().set(-.80, .54, .26).normalize(), V().set(.15, -.15, .98).normalize(), weight, wanted);
      this.setFingersFlat('left', weight, wanted, {curl: .25});
      this.setHandTarget('right', V().set(.80, -.32, .51).normalize(), V().set(-.12, -.15, -.98).normalize(), weight, wanted);
      this.setFingersFlat('right', weight, wanted, {curl: .55});
      return {
        weight,
        wrists: { left: center.clone().add(V().set(.032, -.016, -.012)), right: center.clone().add(V().set(-.030, .016, .016)) },
        poles: softPoles,
      };
    }

    if (word === 'happy') {
      const weight = smoothstep(phase, .40, .50) * (1 - smoothstep(phase, .59, .68));
      if (!weight) return null;
      // Wide-spread open hands at shoulder/cheek level, palms facing forward (+Z).
      const upR = V().set(-.22, .97, .06).normalize();
      const upL = V().set(.22, .97, .06).normalize();
      const fwd = V().set(0, 0, 1);
      this.setHandTarget('left', upL, fwd, weight, wanted);
      this.setHandTarget('right', upR, fwd, weight, wanted);
      this.setFingersFlat('left', weight, wanted, {spread: .20, thumbAbduct: .42});
      this.setFingersFlat('right', weight, wanted, {spread: .20, thumbAbduct: .42});
      return { weight };
    }

    if (word === 'fine') {
      const weight = smoothstep(phase, .31, .40) * (1 - smoothstep(phase, .78, .88));
      if (!weight) return null;
      // Double O-ring (thumb+index touching, middle/ring/pinky fanned straight up), palms forward.
      const fwd = V().set(0, 0, 1);
      this.setHandTarget('left', V().set(.08, .996, 0).normalize(), fwd, weight, wanted);
      this.setHandTarget('right', V().set(-.08, .996, 0).normalize(), fwd, weight, wanted);
      this.setFingersFlat('left', weight, wanted, {spread: .12});
      this.setFingersFlat('right', weight, wanted, {spread: .12});
      return { weight, ringWeight: { left: weight, right: weight }, skipPinch: { left: true, right: true } };
    }

    if (word === 'book') {
      const weight = smoothstep(phase, .25, .31) * (1 - smoothstep(phase, .68, .77));
      if (!weight) return null;
      // Closed vertical palms flush together (t=0.30), then hinge open flat facing UP.
      const open = smoothstep(phase, .31, .42);
      const center = bodyCenter.clone().add(V().set(0, THREE.MathUtils.lerp(-.06, -.09, open), THREE.MathUtils.lerp(.25, .28, open)));
      const dir = V().set(0, THREE.MathUtils.lerp(.94, .48, open), THREE.MathUtils.lerp(.34, .88, open)).normalize();
      const palmL = V().set(-1, 0, 0).lerp(V().set(0, .88, -.48), open).normalize();
      const palmR = V().set(1, 0, 0).lerp(V().set(0, .88, -.48), open).normalize();
      this.setHandTarget('left', dir, palmL, weight, wanted);
      this.setHandTarget('right', dir, palmR, weight, wanted);
      this.setFingersFlat('left', weight, wanted);
      this.setFingersFlat('right', weight, wanted);
      const spreadX = THREE.MathUtils.lerp(.012, .052, open);
      return {
        weight,
        wrists: { left: center.clone().add(V().set(spreadX, 0, 0)), right: center.clone().add(V().set(-spreadX, 0, 0)) },
        poles: softPoles,
      };
    }

    if (word === 'want') {
      const weight = smoothstep(phase, .33, .40) * (1 - smoothstep(phase, .65, .74));
      if (!weight) return null;
      const pull = smoothstep(phase, .44, .54);
      const spread = THREE.MathUtils.lerp(.20, .10, pull);
      const curl = THREE.MathUtils.lerp(.12, .85, pull);
      const dir = V().set(0, THREE.MathUtils.lerp(.72, .25, pull), THREE.MathUtils.lerp(.69, .97, pull)).normalize();
      const palm = V().set(0, THREE.MathUtils.lerp(.69, .97, pull), THREE.MathUtils.lerp(-.72, -.25, pull)).normalize();
      for (const side of ['left', 'right']) {
        this.setHandTarget(side, dir, palm, weight, wanted);
        this.setFingersFlat(side, weight, wanted, {spread, thumbAbduct: .35, curl});
      }
      return { weight, poles: softPoles };
    }

    if (word === 'read') {
      const weight = smoothstep(phase, .36, .43) * (1 - smoothstep(phase, .71, .79));
      if (!weight) return null;
      // Flat vertical left palm held as a page facing performer's right (-X) while right V scans.
      this.setHandTarget('left', V().set(0, .96, .28).normalize(), V().set(-1, 0, 0), weight, wanted);
      this.setFingersFlat('left', weight, wanted);
      return { weight, poles: softPoles };
    }

    if (word === 'love') {
      const weight = smoothstep(phase, .25, .39) * (1 - smoothstep(phase, .58, .74));
      if (!weight) return null;
      // Both fists cross cleanly over opposite upper chest (X-hug), right forearm in front.
      const center = bodyCenter.clone().add(V().set(0, -.03, .145));
      return {
        weight,
        wrists: {
          left: center.clone().add(V().set(-.065, .02, .01)),
          right: center.clone().add(V().set(.065, .02, .04)),
        },
        poles: softPoles,
      };
    }

    return null;
  }

  // Bring the arm forward until the forearm and hand rest on the shirt instead of passing through it.
  clearTorso(side, target, guide, pole, handRotation) {
    const inside = point => {
      const rows = calibration.torso_front;
      let i = rows.findIndex(row => row[0] > point.y);
      if (i <= 0) return -1;
      const [low, high] = [rows[i-1], rows[i]], t = (point.y-low[0])/(high[0]-low[0]);
      const front = THREE.MathUtils.lerp(low[1], high[1], t), across = Math.abs(point.x)/calibration.torso_half_width;
      return across >= 1 ? -1 : front*Math.cbrt(1-across**3)-point.z;
    };
    const hand = this.targetRest[side+'MiddleProximal'].position.clone().sub(this.targetRest[side+'Hand'].position)
      .applyQuaternion(this.targetRest[side+'Hand'].rotation.clone().invert());
    const bend = pole?.clone();
    // A hanging arm already rests beside the body.
    const raised = THREE.MathUtils.smoothstep(target.y, this.targetRest.hips.position.y+.03, this.targetRest.hips.position.y+.15);
    if (!raised) return;
    for (let step = 0; step < 8; step++) {
      const elbow = position(this.nodes[side+'LowerArm']), wrist = position(this.nodes[side+'Hand']);
      let depth = -1;
      for (const t of [.25, .5, .75, 1]) depth = Math.max(depth, inside(elbow.clone().lerp(wrist, t))+.042-.010*t);
      depth = Math.max(depth, inside(wrist.clone().add(hand.clone().applyQuaternion(handRotation)))+.026);
      if (depth < .002) break;
      const push = Math.min(depth, .05)*raised;
      target.z += push;
      if (bend) bend.z = Math.min(bend.z+push*4, .6);
      this.solveArm(side, target, guide, bend ?? null);
    }
  }

  // This avatar has narrow shoulders but full-size hands. Scaling the gap between two
  // working hands by the shoulders halves it and drives them through each other, so
  // hands that are close together keep their distance in hand lengths instead.
  handSpacing(side, frame, mapPoint) {
    const source = frame.positions.rightHand.clone().sub(frame.positions.leftHand);
    const mapped = mapPoint(frame.positions.rightHand).sub(mapPoint(frame.positions.leftHand));
    const near = Math.exp(-((Math.hypot(source.x, source.y)/.25)**2));
    return new THREE.Vector3(source.x*this.handScale[side]-mapped.x, source.y*this.handScale[side]-mapped.y, 0)
      .multiplyScalar(near*(side === 'right' ? .5 : -.5));
  }

  // Keep the thumb inside a human range. Beyond it the palm skin turns inside out.
  limitThumb(side) {
    for (const [part, limit] of [['Metacarpal', 26], ['Proximal', 52], ['Distal', 75]]) {
      const node = this.nodes[side+'Thumb'+part];
      const local = node.quaternion.w < 0 ? new THREE.Quaternion(-node.quaternion.x,-node.quaternion.y,-node.quaternion.z,-node.quaternion.w) : node.quaternion.clone();
      const angle = 2*Math.acos(clamp(local.w,-1,1)), most = limit*Math.PI/180;
      if (angle > most) {
        node.quaternion.copy(new THREE.Quaternion().slerp(local, most/angle));
        node.updateWorldMatrix(false,true);
      }
    }
  }

  // The elbow direction tracked from the signer, independent of body proportions.
  sourcePole(side, frame) {
    const shoulder = this.sourceRest[side+'UpperArm'].position;
    const line = frame.positions[side+'Hand'].clone().sub(shoulder).normalize();
    const pole = frame.positions[side+'LowerArm'].clone().sub(shoulder);
    pole.addScaledVector(line, -pole.dot(line));
    return pole.length() > .01 ? pole.normalize() : null;
  }

  // A real forearm rotates with the palm. Without this the whole turn lands on
  // the wrist, and the skin there collapses or tears.
  turnForearm(side, handRotation) {
    const lower = this.nodes[side+'LowerArm'];
    const axis = this.targetRest[side+'Hand'].position.clone().sub(this.targetRest[side+'LowerArm'].position)
      .normalize().applyQuaternion(this.targetRest[side+'LowerArm'].rotation.clone().invert());
    const restHand = this.targetRest[side+'LowerArm'].rotation.clone().invert().multiply(this.targetRest[side+'Hand'].rotation);
    const relative = rotation(lower).invert().multiply(handRotation).multiply(restHand.invert());
    let twist = 2*Math.atan2(new THREE.Vector3(relative.x,relative.y,relative.z).dot(axis), relative.w);
    twist = Math.atan2(Math.sin(twist), Math.cos(twist));
    // Stay on the same side of a half turn as the previous frame while baking.
    const previous = this.baking ? this.forearmTwist?.[side] : undefined;
    if (previous !== undefined) twist += 2*Math.PI*Math.round((previous-twist)/(2*Math.PI));
    if (this.baking) (this.forearmTwist ??= {})[side] = twist;
    setWorldRotation(lower, rotation(lower).multiply(Q().setFromAxisAngle(axis, twist*.85)));
  }

  solveArm(side, desired, guide, poleOverride=null) {
    const upper = this.nodes[side+'UpperArm'], lower = this.nodes[side+'LowerArm'], hand = this.nodes[side+'Hand'];
    const origin = position(upper), delta = desired.clone().sub(origin), direction = delta.clone().normalize();
    const [a,b] = this.lengths[side];
    const d = clamp(delta.length(), Math.abs(a-b)+.001, a+b-.001);
    const along = (a*a-b*b+d*d)/(2*d), height = Math.sqrt(Math.max(0,a*a-along*along));
    // Mapping an elbow point between differently proportioned torsos can put
    // that point across the shoulder/wrist axis, flipping the bend plane.
    // Anchor it anatomically outward/down/forward, with only a small source bias.
    const pole = poleOverride ? poleOverride.clone() : new THREE.Vector3(side === 'left' ? .7 : -.7, -.8, .5);
    const bias = guide.clone().sub(origin).normalize().multiplyScalar(.12);
    pole.add(bias).addScaledVector(direction, -pole.dot(direction));
    const elbow = origin.clone().addScaledVector(direction, along).addScaledVector(pole.normalize(), height);
    const normal=direction.clone().cross(pole).normalize();
    const wrist=origin.clone().addScaledVector(direction,d);
    // Full bend-plane frames avoid shortest-arc aim flips when the starting
    // direction and the solved segment become nearly opposite.
    setWorldRotation(upper,segmentFrame(elbow.clone().sub(origin),normal).multiply(this.armFrames[side+'UpperArm']));
    setWorldRotation(lower,segmentFrame(wrist.sub(elbow),normal).multiply(this.armFrames[side+'LowerArm']));
  }

  tip(name) {
    return this.nodes[name].localToWorld(this.fingerTips[name].clone());
  }

  solvePinch(side, weight, goals=null) {
    const hand = this.nodes[side+'Hand'];
    const semantic = rotation(hand).multiply(this.targetRest[side+'Hand'].rotation.clone().invert()).multiply(this.palm[side]);
    const scale = this.handScale[side];
    const center = position(hand).add(new THREE.Vector3(0, .108*scale, .050*scale).applyQuaternion(semantic));
    const initial = new Map();
    const offsets = {Thumb: [0,0,-.008], Index: [.010,0,0], Middle: [.003,0,.005], Ring: [-.005,0,.004], Little: [-.012,0,0]};
    let error = 0;
    for (const finger of Object.keys(offsets)) {
      const suffixes = finger === 'Thumb' ? ['Metacarpal','Proximal','Distal'] : ['Proximal','Intermediate','Distal'];
      const chain = suffixes.map(suffix => this.nodes[side+finger+suffix]);
      chain.forEach(node => initial.set(node, node.quaternion.clone()));
      const distal = side+finger+'Distal';
      const target = goals?.[distal] || center.clone().add(V().fromArray(offsets[finger]).multiplyScalar(scale).applyQuaternion(semantic));
      if (this.baking && weight>.01) this.contactGoals[distal]=target.clone();
      for (let iteration=0; iteration<10; iteration++) {
        for (let joint=2; joint>=0; joint--) {
          const node = chain[joint], p = position(node);
          const from = this.tip(distal).sub(p).normalize(), to = target.clone().sub(p).normalize();
          let change;
          if (finger !== 'Thumb' && joint > 0) {
            // Carry the phalanx hinge with its own joint. A shared palm axis
            // twists a spread digit sideways when closing a gathered hand.
            const axis = this.fingerHinges[side+finger+suffixes[joint]].clone().applyQuaternion(rotation(node));
            from.addScaledVector(axis, -from.dot(axis)).normalize();
            to.addScaledVector(axis, -to.dot(axis)).normalize();
            const angle = Math.atan2(axis.dot(from.clone().cross(to)), clamp(from.dot(to),-1,1));
            change = Q().setFromAxisAngle(axis, clamp(angle,-.3,.3));
          } else {
            change = Q().setFromUnitVectors(from,to);
            const angle = 2*Math.acos(clamp(Math.abs(change.w),0,1));
            if (angle > .3) change.slerp(Q(), 1-.3/angle);
          }
          setWorldRotation(node, change.multiply(rotation(node)));
        }
      }
      error = Math.max(error, this.tip(distal).distanceTo(target));
      chain.forEach(node => {
        const start=initial.get(node), angle=start.angleTo(node.quaternion);
        // Post-filter contact correction is deliberately bounded. A full fresh
        // CCD solve at the hold threshold would make fingers snap into a pinch.
        const blend=goals ? Math.min(weight,.15/Math.max(angle,1e-9)) : weight;
        node.quaternion.copy(start.slerp(node.quaternion,blend)); node.updateWorldMatrix(false,true);
      });
    }
    return error;
  }

  applyFaceCue(values, time, cue) {
    if (cue) {
      this.nodes.head.rotateX(cue.pitch);
      values = { ...values, brow_raise: Math.max(values.brow_raise || 0, cue.brow) };
    }
    this.applyExpressions(values, time);
  }

  applyExpressions(values,time=0) {
    // Independent morphs avoid turning a grammatical brow cue into an unrelated
    // surprised mouth. This adapter is explicitly for the bundled pixiv avatar.
    const morphValues = facialMorphs(values,this.expressionOptions,time);
    for (const mesh of this.morphs) {
      for (const [name,index] of Object.entries(mesh.morphTargetDictionary)) {
        const short = name.split('.').pop();
        if (Object.hasOwn(morphValues,short)) mesh.morphTargetInfluences[index] = clamp(morphValues[short] || 0,0,1);
      }
    }
  }
}
