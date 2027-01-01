import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { animationTimeAt } from '../animationTiming.mjs';

const EMPTY_TIMELINE = [];

function GLBViewer({ url, mediaRef, timeline = EMPTY_TIMELINE, fps = 30, playbackTime }) {
  const containerRef = useRef(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [isPlaying, setIsPlaying] = useState(true);
  const [hasAnimation, setHasAnimation] = useState(false);
  const playingRef = useRef(isPlaying);
  const controlled = typeof playbackTime === 'number';
  const playbackRef = useRef(playbackTime);
  useEffect(() => { playbackRef.current = playbackTime; }, [playbackTime]);
  useEffect(() => { playingRef.current = isPlaying; }, [isPlaying]);

  useEffect(() => {
    if (!url || !containerRef.current) return;
    setLoading(true);
    setError('');
    setHasAnimation(false);

    const container = containerRef.current;
    const width = container.clientWidth;
    const height = Math.max(container.clientHeight, 320);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xe6f3ec);

    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    camera.position.set(0, 1.2, 2.8);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;
    renderer.setPixelRatio(window.devicePixelRatio || 1);
    renderer.setSize(width, height);
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.target.set(0, 1.0, 0);

    const hemi = new THREE.HemisphereLight(0xffffff, 0x8a9f9a, 1.6);
    scene.add(hemi);

    const dir = new THREE.DirectionalLight(0xfff3e6, 2.2);
    dir.position.set(-3, 5, 4);
    scene.add(dir);

    const fill = new THREE.DirectionalLight(0xe5f1ff, 0.85);
    fill.position.set(3, 2, 3);
    scene.add(fill);
    const rim = new THREE.DirectionalLight(0xffffff, 1.1);
    rim.position.set(2, 4, -2);
    scene.add(rim);

    const loader = new GLTFLoader();
    const clock = new THREE.Clock();
    let mixer = null;
    let actions = [];
    let animationId;
    let disposed = false;

    loader.load(
      url,
      (gltf) => {
        if (disposed) return;
        const model = gltf.scene;
        scene.add(model);

        if (gltf.animations && gltf.animations.length > 0) {
          setHasAnimation(true);
          mixer = new THREE.AnimationMixer(model);
          actions = gltf.animations.map((clip) => {
            const action = mixer.clipAction(clip);
            action.reset();
            action.setLoop(THREE.LoopOnce, 1);
            action.clampWhenFinished = true;
            action.setEffectiveTimeScale(1.0);
            action.play();
            return action;
          });
        } else {
          setHasAnimation(false);
          setError('GLB loaded, but no animation tracks were found.');
        }

        const box = new THREE.Box3().setFromObject(model);
        if (!box.isEmpty()) {
          const size = box.getSize(new THREE.Vector3());
          const center = box.getCenter(new THREE.Vector3());
          model.position.sub(center);
          model.position.y += size.y * 0.5;

          const halfFov = THREE.MathUtils.degToRad(camera.fov / 2);
          const z = Math.max(size.y / (2 * Math.tan(halfFov)), size.x / (2 * camera.aspect * Math.tan(halfFov))) * 1.2 + size.z / 2;
          camera.position.set(0, size.y * 0.5, z);
          camera.lookAt(0, size.y * 0.5, 0);
          controls.target.set(0, size.y * 0.5, 0);
          controls.update();
        }

        setLoading(false);
      },
      undefined,
      (err) => {
        if (disposed) return;
        setLoading(false);
        setError(err?.message || 'Failed to load GLB');
      }
    );

    const onResize = () => {
      if (!containerRef.current) return;
      const w = containerRef.current.clientWidth;
      const h = Math.max(containerRef.current.clientHeight, 320);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };

    const animate = () => {
      animationId = requestAnimationFrame(animate);
      const delta = clock.getDelta();
      if (mixer) {
        if (mediaRef || controlled) {
          const time = controlled ? playbackRef.current : animationTimeAt(mediaRef.current?.currentTime || 0, timeline, fps);
          actions.forEach(action => { action.paused = false; action.enabled = true; });
          mixer.setTime(time);
        } else if (playingRef.current) {
          mixer.update(delta);
        }
      }
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    window.addEventListener('resize', onResize);

    return () => {
      disposed = true;
      window.removeEventListener('resize', onResize);
      cancelAnimationFrame(animationId);
      controls.dispose();
      if (mixer) mixer.stopAllAction();
      scene.traverse(object => {
        object.geometry?.dispose();
        const materials = Array.isArray(object.material) ? object.material : [object.material];
        materials.filter(Boolean).forEach(material => {
          Object.values(material).forEach(value => { if (value?.isTexture) value.dispose(); });
          material.dispose();
        });
      });
      renderer.dispose();
      scene.clear();
      if (container.contains(renderer.domElement)) {
        container.removeChild(renderer.domElement);
      }
    };
  }, [url, mediaRef, timeline, fps, controlled]);

  return (
    <div className="space-y-3">
      <div ref={containerRef} className="w-full h-80 overflow-hidden rounded-xl bg-mist" />
      {loading && <p className="text-sm text-gray-600">Loading 3D preview...</p>}
      {error && <p className="text-sm text-red-600">{error}</p>}
      {hasAnimation && !mediaRef && !controlled && (
        <div className="flex items-center justify-end gap-2">
          <button
            type="button"
            onClick={() => setIsPlaying((prev) => !prev)}
            className="btn btn-primary !px-3.5 !py-1.5"
          >
            {isPlaying ? 'Pause' : 'Play'}
          </button>
        </div>
      )}
    </div>
  );
}

export default GLBViewer;
