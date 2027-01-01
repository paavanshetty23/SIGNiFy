import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { VRMLoaderPlugin } from '@pixiv/three-vrm';
import { VRMSigningRig } from '../avatar/vrmSigningRig.mjs';
import { link, SITE } from '../site';
import { styleForSigning } from '../avatar/signingStyle.mjs';
import { animationTimeAt, faceCueAt } from '../animationTiming.mjs';

const EMPTY_TIMELINE = [];
function disposeScene(scene) {
  scene.traverse(object => {
    object.geometry?.dispose();
    const materials = Array.isArray(object.material) ? object.material : [object.material];
    for (const material of materials.filter(Boolean)) {
      for (const value of Object.values(material)) if (value?.isTexture) value.dispose();
      material.dispose();
    }
  });
}

export default function VRMViewer({ motionUrl, mediaRef, timeline = EMPTY_TIMELINE, fps = 30, playbackTime, faceCues = EMPTY_TIMELINE, compact = false }) {
  const containerRef = useRef(null);
  const [error, setError] = useState('');
  const [loaded, setLoaded] = useState(false);
  const [playing, setPlaying] = useState(true);
  const [mood,setMood] = useState('auto');
  const [intensity,setIntensity] = useState(1);
  const [blink,setBlink] = useState(true);
  const [closeUp,setCloseUp] = useState(true);
  const closeUpRef = useRef(closeUp);
  useEffect(() => { closeUpRef.current = closeUp; }, [closeUp]);
  const expressionRef = useRef({mood,intensity,blink});
  useEffect(() => { expressionRef.current={mood,intensity,blink}; }, [mood,intensity,blink]);
  const timeRef = useRef(playbackTime);
  const playingRef = useRef(playing);
  const controlled = typeof playbackTime === 'number';
  useEffect(() => { timeRef.current = playbackTime; }, [playbackTime]);
  useEffect(() => { playingRef.current = playing; }, [playing]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || !motionUrl) return;
    let disposed = false, animationId, rig, currentTime = 0;
    const abort = new AbortController();
    setLoaded(false); setError('');
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xe6f3ec);
    const camera = new THREE.OrthographicCamera(-.7,.7,.6,-.6,.01,20);
    // Same depth range as the main camera, because the brows' depth offset depends on it.
    const faceCamera = new THREE.OrthographicCamera(-.14,.14,.14,-.14,.01,20);
    const facePoint = new THREE.Vector3();
    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true });
    } catch {
      // An error thrown here would blank the whole page.
      setError('This browser can’t show the 3D avatar. Turn on hardware acceleration in its settings, or try another browser or device.');
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.0;
    container.appendChild(renderer.domElement);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true; controls.minZoom = .6; controls.maxZoom = 2.5;
    scene.add(new THREE.HemisphereLight(0xffffff,0x75818c,1.2));
    for (const [x,y,z,intensity] of [[-2,4,4,2],[3,2,2,.9],[-1,3,-3,.8]]) {
      const light = new THREE.DirectionalLight(0xffffff,intensity);
      light.position.set(x,y,z); scene.add(light);
    }
    let viewHeight = 1.12;
    const resize = () => {
      const width = Math.max(container.clientWidth,1), height = Math.max(container.clientHeight,320);
      camera.left = -viewHeight*width/height/2; camera.right = -camera.left;
      camera.top = viewHeight/2; camera.bottom = -camera.top;
      camera.updateProjectionMatrix(); renderer.setSize(width,height);
    };
    const observer = new ResizeObserver(resize); observer.observe(container); resize();
    const loader = new GLTFLoader();
    loader.register(parser => new VRMLoaderPlugin(parser));
    Promise.all([
      loader.loadAsync(link('/avatars/pixiv-female.vrm')),
      fetch(motionUrl, {signal: abort.signal}).then(response => {
        if (!response.ok) throw new Error('Build a fresh preview to generate its motion profile.');
        return response.json();
      }),
    ]).then(([gltf,profile]) => {
      if (disposed) { disposeScene(gltf.scene); return; }
      const vrm = gltf.userData.vrm;
      if (!vrm) throw new Error('No VRM humanoid found in avatar');
      styleForSigning(vrm);
      scene.add(vrm.scene);
      rig = new VRMSigningRig(vrm,profile,{timeline});
      const eyes = vrm.humanoid.getNormalizedBoneNode('leftEye').getWorldPosition(new THREE.Vector3());
      const hips = vrm.humanoid.getNormalizedBoneNode('hips').getWorldPosition(new THREE.Vector3());
      viewHeight = Math.max(.86, eyes.y-hips.y+.34);
      controls.target.set(0,(eyes.y+hips.y)/2+.085,0);
      camera.position.set(0,controls.target.y,3);
      camera.lookAt(controls.target); controls.update(); resize();
      rig.apply(0); setLoaded(true);
    }).catch(reason => { if (!disposed) setError(reason.message || 'Could not load the VRM preview'); });
    const clock = new THREE.Clock();
    const animate = () => {
      animationId = requestAnimationFrame(animate);
      const delta = clock.getDelta();
      if (rig) {
        const mediaTime = mediaRef?.current?.currentTime ?? 0;
        if (controlled) currentTime = timeRef.current || 0;
        else if (mediaRef) currentTime = animationTimeAt(mediaTime,timeline,fps);
        else if (playingRef.current) currentTime = Math.min(rig.profile.duration,currentTime+delta);
        rig.expressionOptions=expressionRef.current;
        rig.apply(currentTime, mediaRef ? faceCueAt(mediaTime, faceCues) : undefined);
      }
      controls.update(); renderer.render(scene,camera);
      if (rig && closeUpRef.current) {
        // A live close-up, so small facial movements stay readable beside the hands.
        const size = Math.round(Math.min(container.clientWidth*.28,container.clientHeight*.3,170)), edge = 10;
        rig.nodes.head.getWorldPosition(facePoint);
        faceCamera.position.set(facePoint.x,facePoint.y+.055,facePoint.z+3);
        faceCamera.lookAt(facePoint.x,facePoint.y+.055,facePoint.z);
        const x = container.clientWidth-size-edge, y = container.clientHeight-size-edge;
        renderer.setScissorTest(true); renderer.setScissor(x,y,size,size); renderer.setViewport(x,y,size,size);
        renderer.render(scene,faceCamera);
        renderer.setScissorTest(false); renderer.setViewport(0,0,container.clientWidth,container.clientHeight);
      }
    };
    animate();
    return () => {
      disposed = true; abort.abort(); cancelAnimationFrame(animationId);
      observer.disconnect(); controls.dispose(); disposeScene(scene); scene.clear(); renderer.dispose();
      if (container.contains(renderer.domElement)) container.removeChild(renderer.domElement);
    };
  }, [motionUrl,mediaRef,timeline,fps,controlled,faceCues]);

  return <div className="space-y-2">
    {!compact && <details className="rounded-lg bg-mist px-4 py-3">
      <summary className="font-semibold">Facial expression</summary>
      <div className="mt-3 flex flex-wrap items-center gap-4">
        <label className="text-sm">Emotional tone
          <select aria-label="Emotional tone" value={mood} onChange={event=>setMood(event.target.value)} className="mt-1 block px-2 py-1.5">
            <option value="auto">From animation</option>
            <option value="neutral">Neutral</option>
            <option value="happy">Happy</option>
            <option value="sad">Sad</option>
            <option value="concerned">Concerned</option>
          </select>
        </label>
        <label className="text-sm">Emotion strength: {Math.round(intensity*100)}%
          <input aria-label="Emotion strength" type="range" min="0" max="1" step="0.05" value={intensity} onChange={event=>setIntensity(Number(event.target.value))} className="block mt-2 " />
        </label>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={blink} onChange={event=>setBlink(event.target.checked)} />Natural blinking</label>
      </div>
      <p className="mt-3 text-sm">Preview emotions affect the face. Signing cues take priority. Downloads keep the original motion.</p>
    </details>}
    <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={closeUp} onChange={event=>setCloseUp(event.target.checked)} />Face close-up</label>
    <div ref={containerRef} className="w-full h-[520px] overflow-hidden rounded-xl bg-mist" aria-label="Female VRM signing avatar" />
    {!loaded && !error && <p className="text-sm text-gray-600">Loading female avatar and signing motion…</p>}
    {error && <p role="alert" className="text-sm text-red-700">{error}{compact || SITE ? '' : ' You can switch to the original avatar.'}</p>}
    {loaded && <p className="text-sm text-gray-600">The motion was adapted to this avatar and still needs review by a signer.</p>}
    {loaded && !controlled && !mediaRef && <button type="button" onClick={() => setPlaying(value => !value)} className="btn btn-primary !px-3.5 !py-1.5">{playing ? 'Pause' : 'Play'}</button>}
    <p className="text-sm text-gray-500">Avatar © 2022 pixiv Inc., <a href="https://vrm.dev/licenses/1.0/" target="_blank" rel="noreferrer" className="underline">VRM Public License 1.0</a></p>
  </div>;
}
