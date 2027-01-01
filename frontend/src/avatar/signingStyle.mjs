import * as THREE from 'three';
import { wearSignifyShirt } from './signifyShirt.mjs';

// Presentation used by sign interpreters: hair behind the shoulders, a dark
// top with a small logo, and hands that stand out from both. Changes only this loaded copy.
const COLOURS = {
  Body_00_SKIN: ['#f6cdb2', '#c98a6b'],
  Face_00_SKIN: ['#f8d5bd', '#dba488'],
};

// About 4 cm with the viewer's orthographic camera (20 m range, 24-bit depth).
const BROW_DEPTH_UNITS = 33000;
const BROW_THICKNESS = 2.2;

export function styleForSigning(vrm) {
  vrm.scene.updateMatrixWorld(true);
  const height = name => vrm.humanoid.getNormalizedBoneNode(name).getWorldPosition(new THREE.Vector3());
  const head = height('head'), shoulder = height('leftUpperArm');
  vrm.scene.traverse(object => {
    const materials = Array.isArray(object.material) ? object.material : [object.material];
    for (const material of materials.filter(Boolean)) {
      if (/Brow/i.test(material.name ?? '')) showThroughFringe(material);
      if (material.name === 'Tops_01_CLOTH' && !material.isOutline) { wearSignifyShirt(material); continue; }
      const colours = COLOURS[material.name?.replace(/ \(Outline\)$/, '')];
      if (!colours || material.isOutline) continue;
      material.color?.set(colours[0]);
      material.shadeColorFactor?.set(colours[1]);
    }
    if (object.isMesh && materials.some(material => /Brow/i.test(material?.name ?? ''))) thickenBrows(object);
    if (object.isMesh && materials.some(material => /HAIR/.test(material?.name ?? ''))) tieHairBack(object, head, shoulder);
  });
}

// Brows carry grammar in ISL, so the fringe must not hide them. The depth offset lets
// them win over hair a few centimetres in front, but not over a hand or the back of the head.
function showThroughFringe(material) {
  material.polygonOffset = true;
  material.polygonOffsetFactor = 0;
  material.polygonOffsetUnits = -BROW_DEPTH_UNITS;
}

// The drawn brows are hairline thin. Spread each strip away from its own centre line.
function thickenBrows(mesh) {
  if (mesh.geometry.userData.thickBrows) return;
  const geometry = mesh.geometry = mesh.geometry.clone();
  geometry.userData.thickBrows = true;
  const positions = geometry.attributes.position;
  const used = [...new Set(geometry.index.array)];
  const original = new Map(used.map(i => [i, [positions.getX(i), positions.getY(i)]]));
  for (const [i, [x, y]] of original) {
    const near = [...original.values()].filter(other => Math.abs(other[0] - x) < .004).map(other => other[1]);
    const centre = (Math.min(...near) + Math.max(...near)) / 2;
    positions.setY(i, centre + (y - centre) * BROW_THICKNESS);
  }
  positions.needsUpdate = true;
}

// Gather everything below the jaw into a tail behind the back.
function tieHairBack(mesh, head, shoulder) {
  if (mesh.geometry.userData.tiedBack) return;
  const geometry = mesh.geometry = mesh.geometry.clone();
  geometry.userData.tiedBack = true;
  const positions = geometry.attributes.position;
  const point = new THREE.Vector3();
  const top = head.y + .03, bottom = shoulder.y + .02;
  for (let i = 0; i < positions.count; i++) {
    point.fromBufferAttribute(positions, i);
    const amount = 1 - THREE.MathUtils.smoothstep(point.y, bottom, top);
    if (!amount) continue;
    point.x *= 1 - .72 * amount;
    point.z = THREE.MathUtils.lerp(point.z, head.z - .105 + (point.z - head.z) * .18, amount);
    // Keep the tail short, so a tilted head does not swing it out beside an arm.
    if (point.y < bottom) point.y = bottom + (point.y - bottom) * .1;
    positions.setXYZ(i, point.x, point.y, point.z);
  }
  positions.needsUpdate = true;
  geometry.computeBoundingSphere();
}
