import * as THREE from 'three';
import { VRMHumanoid } from '@pixiv/three-vrm';

// Load the real avatar's transforms for headless geometry verification, without
// pretending to test textures, skin rendering, spring bones or human signing.
export function skeletonFromVrm(bytes) {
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
  const bones = Object.fromEntries(Object.entries(document.extensions.VRMC_vrm.humanoid.humanBones).map(([name,value]) => [name,{node:nodes[value.node]}]));
  const humanoid = new VRMHumanoid(bones);
  scene.add(humanoid.normalizedHumanBonesRoot); scene.updateMatrixWorld(true);
  return {humanoid,scene};
}
