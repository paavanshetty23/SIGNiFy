import * as THREE from 'three';

const SAMPLES = 64;
const SECONDS = 0.9;

// Catmull-Rom, so the path curves through the recorded points instead of turning corners at them.
function pathAt(points, position, out) {
  const last = points.length - 1;
  const p = Math.min(Math.max(position, 0), last);
  const i = Math.floor(p), t = p - i;
  const a = points[Math.max(i - 1, 0)], b = points[i], c = points[Math.min(i + 1, last)], d = points[Math.min(i + 2, last)];
  const at = (k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3);
  return out.set(at(0), at(1), at(2));
}

/**
 * A soft streak of light where the fingertips have just been. It is read from the sign's own
 * path for the last moment of playback, so it always meets the hand and does not depend on frame rate.
 */
export function createHandTrail() {
  const geometry = new THREE.BufferGeometry();
  const positions = new THREE.BufferAttribute(new Float32Array(SAMPLES * 2 * 3), 3);
  const shape = new THREE.BufferAttribute(new Float32Array(SAMPLES * 2 * 3), 3); // across, age, strength
  const index = [];
  for (let i = 0; i < SAMPLES - 1; i++) index.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
  geometry.setAttribute('position', positions);
  geometry.setAttribute('shape', shape);
  geometry.setIndex(index);
  const mesh = new THREE.Mesh(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
    vertexShader: 'attribute vec3 shape; varying vec3 v; void main() { v = shape; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec3 v;
      void main() {
        float across = abs(v.x);
        float core = 1.0 - smoothstep(0.25, 0.62, across);
        float glow = pow(1.0 - across, 1.6);
        float age = v.y * v.y;
        vec3 colour = mix(vec3(0.08, 0.56, 0.46), vec3(1.0), core);
        gl_FragColor = vec4(colour, max(core * 0.95, glow * 0.9) * age * v.z);
      }`,
  }));
  mesh.frustumCulled = false;
  const points = Array.from({ length: SAMPLES }, () => new THREE.Vector3());
  const along = new THREE.Vector3(), side = new THREE.Vector3();

  return {
    mesh,
    /** path: fingertip positions per frame. toCamera: direction to the viewer in the avatar's own space. */
    update(path, frame, fps, toCamera, floor) {
      for (let i = 0; i < SAMPLES; i++) {
        pathAt(path, frame - (1 - i / (SAMPLES - 1)) * SECONDS * fps, points[i]);
      }
      for (let i = 0; i < SAMPLES; i++) {
        const age = i / (SAMPLES - 1);
        along.subVectors(points[Math.min(i + 1, SAMPLES - 1)], points[Math.max(i - 1, 0)]);
        const speed = along.length() / ((2 * SECONDS) / (SAMPLES - 1)); // metres per second
        side.crossVectors(along, toCamera).normalize().multiplyScalar(0.003 + 0.013 * age);
        // Only movement leaves light: nothing while the hand holds still, turns back or hangs at the side.
        const strength = THREE.MathUtils.smoothstep(speed, 0.12, 0.6) * THREE.MathUtils.smoothstep(points[i].y, floor, floor + 0.1);
        side.multiplyScalar(strength);
        const { x, y, z } = points[i].addScaledVector(toCamera, -0.012);
        positions.setXYZ(i * 2, x + side.x, y + side.y, z + side.z);
        positions.setXYZ(i * 2 + 1, x - side.x, y - side.y, z - side.z);
        shape.setXYZ(i * 2, 1, age, strength);
        shape.setXYZ(i * 2 + 1, -1, age, strength);
      }
      positions.needsUpdate = true;
      shape.needsUpdate = true;
    },
  };
}
