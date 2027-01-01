import { useEffect, useRef } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { VRMLoaderPlugin } from '@pixiv/three-vrm';
import { link } from '../site';
import { styleForSigning } from '../avatar/signingStyle.mjs';
import { createHandTrail } from '../avatar/handTrail.mjs';
import { facialMorphs } from '../avatar/facialExpressions.mjs';

const REST_AFTER_SIGN = 0.35;
const VIEW_ANGLE = 18;
const FULL_TURN = Math.PI * 2;
// The eyebrow depth offset in signingStyle.mjs is tuned to depth changing by this much per metre.
const DEPTH_PER_METRE = 1 / 20;

function dispose(scene) {
  scene.traverse((object) => {
    object.geometry?.dispose();
    for (const material of [object.material].flat().filter(Boolean)) {
      for (const value of Object.values(material)) if (value?.isTexture) value.dispose();
      material.dispose();
    }
  });
}

/** The home page avatar. Plays poses baked by tools/buildHomeMotions.mjs, so no backend is needed. Drag or use the arrow keys to turn her. */
export default function AvatarStage({ word, playing, holdAt = 0.42, trail = true, faceFront = false, onReady, onSignEnd, onError }) {
  const containerRef = useRef(null);
  const live = useRef({});
  live.current = { ...live.current, word, playing, holdAt, trail, faceFront, onReady, onSignEnd, onError };

  useEffect(() => {
    const container = containerRef.current;
    let disposed = false;
    let request;
    let visible = true;
    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      live.current.onError?.();
      return undefined;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.domElement.style.display = 'block';
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(VIEW_ANGLE, 1, 0.4, 20);
    scene.add(new THREE.HemisphereLight(0xffffff, 0x6f8a80, 1.25));
    for (const [x, y, z, intensity] of [[-2, 4, 4, 2], [3, 2, 2, 0.9], [-1, 3, -3, 0.8]]) {
      const light = new THREE.DirectionalLight(0xffffff, intensity);
      light.position.set(x, y, z);
      scene.add(light);
    }
    // Everything that turns together: the avatar and the light her hands leave.
    const figure = new THREE.Group();
    const trails = { right: createHandTrail(), left: createHandTrail() };
    figure.add(trails.right.mesh, trails.left.mesh);
    scene.add(figure);

    let top = 1.7, bottom = 0.85;
    const resize = () => {
      const width = Math.max(container.clientWidth, 1), height = Math.max(container.clientHeight, 1);
      // Keep at least 0.8 m across so wide signs never leave a narrow screen.
      const tall = Math.max(top - bottom, (0.8 * height) / width);
      const distance = tall / 2 / Math.tan(THREE.MathUtils.degToRad(VIEW_ANGLE / 2));
      camera.aspect = width / height;
      const slope = distance * distance * DEPTH_PER_METRE;
      camera.near = (slope * camera.far) / (camera.far + slope);
      camera.position.set(0, top - tall / 2, distance);
      camera.updateProjectionMatrix();
      renderer.setSize(width, height);
    };
    const resizeObserver = new ResizeObserver(resize);
    resizeObserver.observe(container);
    const visibility = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; });
    visibility.observe(container);

    // Turning. She keeps a little momentum, and faces front again when a new word is picked.
    const turn = { angle: 0, tilt: 0, speed: 0, home: false, pointer: null, x: 0, y: 0, at: 0 };
    const announce = () => {
      const degrees = Math.round(THREE.MathUtils.radToDeg(Math.atan2(Math.sin(turn.angle), Math.cos(turn.angle))));
      container.setAttribute('aria-valuenow', String(degrees));
      container.setAttribute('aria-valuetext', Math.abs(degrees) < 5 ? 'Facing you' : `Turned ${Math.abs(degrees)} degrees ${degrees > 0 ? 'right' : 'left'}`);
    };
    const grab = (event) => {
      if (event.button !== 0) return;
      container.setPointerCapture(event.pointerId);
      Object.assign(turn, { pointer: event.pointerId, x: event.clientX, y: event.clientY, at: event.timeStamp, speed: 0, home: false });
    };
    const drag = (event) => {
      if (event.pointerId !== turn.pointer) return;
      const moved = ((event.clientX - turn.x) / container.clientWidth) * Math.PI * 1.3;
      const elapsed = Math.max(event.timeStamp - turn.at, 1) / 1000;
      turn.angle += moved;
      turn.speed = THREE.MathUtils.clamp(moved / elapsed, -7, 7);
      if (event.pointerType === 'mouse') turn.tilt = THREE.MathUtils.clamp(turn.tilt + (event.clientY - turn.y) * 0.002, -0.18, 0.3);
      Object.assign(turn, { x: event.clientX, y: event.clientY, at: event.timeStamp });
    };
    const release = (event) => {
      if (event.pointerId !== turn.pointer) return;
      turn.pointer = null;
      if (event.timeStamp - turn.at > 80) turn.speed = 0;
      announce();
    };
    const keyTurn = (event) => {
      const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
      if (event.key === 'Home') turn.home = true;
      else if (step) Object.assign(turn, { angle: turn.angle + step * (Math.PI / 12), speed: 0, home: false });
      else return;
      event.preventDefault();
      announce();
    };
    container.addEventListener('pointerdown', grab);
    container.addEventListener('pointermove', drag);
    container.addEventListener('pointerup', release);
    container.addEventListener('pointercancel', release);
    container.addEventListener('keydown', keyTurn);
    const toCamera = new THREE.Vector3(), inverse = new THREE.Quaternion();

    let player;
    const loader = new GLTFLoader();
    loader.register((parser) => new VRMLoaderPlugin(parser));
    Promise.all([
      loader.loadAsync(link('/avatars/pixiv-female.vrm')),
      fetch(link('/motions/home-signs.json')).then((response) => {
        if (!response.ok) throw new Error('Home signs are missing');
        return response.json();
      }),
    ]).then(([gltf, motion]) => {
      if (disposed) { dispose(gltf.scene); return; }
      const { vrm } = gltf.userData;
      styleForSigning(vrm);
      figure.add(vrm.scene);
      const node = (name) => vrm.humanoid.getNormalizedBoneNode(name);
      const nodes = motion.bones.map(node);
      const eyes = node('leftEye').getWorldPosition(new THREE.Vector3());
      const hips = node('hips').getWorldPosition(new THREE.Vector3());
      top = eyes.y + 0.2; bottom = hips.y + 0.1;
      resize();

      const morphs = [];
      vrm.scene.traverse((object) => { if (object.morphTargetDictionary) morphs.push(object); });
      const from = new THREE.Quaternion(), to = new THREE.Quaternion();
      player = {
        signs: new Map(motion.signs.map((sign) => [sign.word, sign])),
        fps: motion.fps,
        pose(sign, time) {
          const frame = Math.min(time * motion.fps, sign.poses.length - 1);
          const a = Math.floor(frame), b = Math.min(a + 1, sign.poses.length - 1);
          nodes.forEach((bone, i) => {
            from.fromArray(sign.poses[a], i * 4).normalize();
            to.fromArray(sign.poses[b], i * 4).normalize();
            bone.quaternion.copy(from.slerp(to, frame - a));
          });
          const face = facialMorphs(sign.faces[a], {}, time);
          for (const mesh of morphs) {
            for (const [name, index] of Object.entries(mesh.morphTargetDictionary)) {
              const short = name.split('.').pop();
              if (Object.hasOwn(face, short)) mesh.morphTargetInfluences[index] = face[short];
            }
          }
          vrm.humanoid.update();
          vrm.nodeConstraintManager?.update();
          // The light is drawn in the avatar's own space, turned to face whoever is looking.
          toCamera.copy(camera.position).sub(figure.position).setY(0).normalize().applyQuaternion(inverse.copy(figure.quaternion).invert());
          for (const side of ['right', 'left']) {
            trails[side].mesh.visible = live.current.trail;
            trails[side].update(sign.tips[side], frame, motion.fps, toCamera, hips.y + 0.06);
          }
        },
      };
      live.current.onReady?.();
    }).catch(() => { if (!disposed) live.current.onError?.(); });

    const clock = new THREE.Clock();
    let shownWord, time = 0, alive = 0;
    const animate = () => {
      request = requestAnimationFrame(animate);
      const delta = Math.min(clock.getDelta(), 0.1);
      if (!visible || !player) return;
      const sign = player.signs.get(live.current.word);
      if (!sign) return;
      const length = sign.poses.length / player.fps;
      if (shownWord !== live.current.word) {
        if (shownWord && live.current.faceFront) turn.home = true;
        shownWord = live.current.word;
        // A paused avatar still shows the sign: hold the middle of it.
        time = live.current.playing ? 0 : length * live.current.holdAt;
      }

      if (turn.pointer === null) {
        turn.angle += turn.speed * delta;
        turn.speed *= Math.exp(-3 * delta);
        turn.tilt *= Math.exp(-4 * delta);
        if (turn.home) {
          const front = Math.round(turn.angle / FULL_TURN) * FULL_TURN;
          turn.speed = 0;
          turn.angle += (front - turn.angle) * (1 - Math.exp(-6 * delta));
          if (Math.abs(front - turn.angle) < 0.002) { turn.angle = 0; turn.home = false; announce(); }
        }
      }
      if (live.current.playing) {
        time += delta;
        alive += delta;
      }
      // A slight sway, as people have when they sign. The light moves with her, so it still meets her hands.
      figure.rotation.set(turn.tilt * Math.cos(turn.angle), turn.angle + Math.sin(alive * 0.9) * 0.025, Math.sin(alive * 0.6) * 0.006);
      player.pose(sign, time);
      if (live.current.playing && time > length + REST_AFTER_SIGN) {
        time = 0;
        live.current.onSignEnd?.();
      }
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      disposed = true;
      cancelAnimationFrame(request);
      resizeObserver.disconnect();
      visibility.disconnect();
      container.removeEventListener('pointerdown', grab);
      container.removeEventListener('pointermove', drag);
      container.removeEventListener('pointerup', release);
      container.removeEventListener('pointercancel', release);
      container.removeEventListener('keydown', keyTurn);
      dispose(scene);
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, []);

  return (
    <div
      ref={containerRef}
      tabIndex={0}
      role="slider"
      aria-label={`3D avatar signing “${word}” in Indian Sign Language. Use the left and right arrow keys to turn her`}
      aria-valuemin={-180}
      aria-valuemax={180}
      aria-valuenow={0}
      aria-valuetext="Facing you"
      className="absolute inset-0 cursor-grab touch-pan-y select-none active:cursor-grabbing"
    />
  );
}
