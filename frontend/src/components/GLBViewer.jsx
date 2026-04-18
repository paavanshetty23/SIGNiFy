import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

function GLBViewer({ url }) {
  const containerRef = useRef(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [isPlaying, setIsPlaying] = useState(true);
  const [hasAnimation, setHasAnimation] = useState(false);

  useEffect(() => {
    if (!url || !containerRef.current) return;

    const container = containerRef.current;
    const width = container.clientWidth;
    const height = Math.max(container.clientHeight, 320);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xf5f7fb);

    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    camera.position.set(0, 1.2, 2.8);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(window.devicePixelRatio || 1);
    renderer.setSize(width, height);
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.target.set(0, 1.0, 0);

    const hemi = new THREE.HemisphereLight(0xffffff, 0x999999, 1.1);
    scene.add(hemi);

    const dir = new THREE.DirectionalLight(0xffffff, 0.9);
    dir.position.set(3, 5, 2);
    scene.add(dir);

    const grid = new THREE.GridHelper(6, 12, 0xd0d7de, 0xe5e7eb);
    scene.add(grid);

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
            action.setLoop(THREE.LoopRepeat, Infinity);
            action.clampWhenFinished = false;
            action.setEffectiveTimeScale(2.0); // Make motion visible quickly in preview.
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

          const maxDim = Math.max(size.x, size.y, size.z);
          const z = maxDim * 2.2;
          camera.position.set(0, Math.max(1.2, size.y), z);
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
        actions.forEach((action) => {
          action.paused = !isPlaying;
        });
        mixer.update(delta);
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
      renderer.dispose();
      scene.clear();
      if (container.contains(renderer.domElement)) {
        container.removeChild(renderer.domElement);
      }
    };
  }, [url, isPlaying]);

  return (
    <div className="space-y-3">
      <div ref={containerRef} className="w-full h-80 rounded-xl border border-gray-200 bg-white" />
      {loading && <p className="text-sm text-gray-600">Loading 3D preview...</p>}
      {error && <p className="text-sm text-red-600">{error}</p>}
      {hasAnimation && (
        <div className="flex items-center justify-end gap-2">
          <button
            type="button"
            onClick={() => setIsPlaying((prev) => !prev)}
            className="px-3 py-1.5 text-xs font-semibold text-gray-900 bg-white border border-gray-300 rounded-lg hover:bg-gray-50"
          >
            {isPlaying ? 'Pause' : 'Play'}
          </button>
        </div>
      )}
    </div>
  );
}

export default GLBViewer;
