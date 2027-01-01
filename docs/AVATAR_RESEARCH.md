# Avatar and motion architecture

Research/implementation: November 29, 2026. Experimental retargeting, not
signer-approved ISL or a general-purpose avatar converter.

## Decision

Use a **VRM 1.0 female avatar plus separate SIGNiFy motion JSON** for new web
previews. Keep the original procedural GLB as a comparison/compatibility export.
Changing extensions alone does not improve geometry, skin weights or gestures.
VRM itself extends glTF; its value here is the humanoid/expression conventions,
the maintained runtime, and replacing our procedural mesh with an authored one.

| Option | Fit for this project |
| --- | --- |
| Existing GLB with procedural avatar | Compatible, but segmented fingers and body remain a quality limitation |
| VRM + independent motion | Chosen: standard humanoid/finger names, face support, local browser playback |
| FBX | A possible authoring/interchange input; requires our own rig and expression mapping |
| USDZ | Useful for Apple's AR Quick Look workflow; does not directly replace this Three.js signing runtime |
| Prerecorded video | Can preserve fluent signing, but does not provide a reusable interactive avatar rig |

Sources: [VRM features](https://vrm.dev/en/vrm/vrm_features/),
[VRM humanoid specification](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/humanoid.md),
[official three-vrm runtime](https://github.com/pixiv/three-vrm),
[Three.js FBXLoader](https://threejs.org/docs/pages/FBXLoader.html),
[Apple Quick Look](https://developer.apple.com/augmented-reality/quick-look/).
The fit assessment is an engineering choice for this codebase.

## Asset and integration

The official pixiv VRM1_Constraint_Twist_Sample v1.0.1 is bundled locally under
`frontend/public/avatars/`. It has all 30 articulated finger bones, skinning and
face morphs. Its embedded metadata permits redistribution and modification;
license, author, source URL and SHA-256 are retained in ATTRIBUTION.json. Read
the asset's own license/conditions; it does not inherit the project's software
license. Runtime tints give clothing contrast against the signing hands.

The viewer uses exactly pinned `@pixiv/three-vrm` 3.6.0 with the existing Three.js
version. New Blender jobs additionally write `<job>.motion.json`; the VRM preview
loads that JSON and the cached local avatar, without loading the old GLB mesh.
Blender still authors canonical motion and writes the legacy GLB. This revision
does not eliminate Blender processing. The JSON is `signify-motion-v1`, **not
standard VRMA**. [VRM Animation](https://vrm.dev/en/vrma/) is a future interchange
option after this rig/contact mapping has been reviewed.

## Motion profile and calibration

- Forty-four semantic humanoid joints, including thirty finger joints, with
  quaternion/world contact tracks in metres, Y-up and front +Z. Performer right
  maps from the legacy `L_` bones; this swap is deliberate and tested.
- Rest-frame retargeting corrects anatomical palm roll between rigs. Two-bone
  arm IK adapts reach. A constrained finger solver adjusts gathered handshapes.
- The bundled avatar's eye pivots are behind its visible iris surfaces. The
  measured correction is stored with the asset fingerprint in
  `frontend/src/avatar/pixivCalibration.json`. Skeleton pivots are not assumed
  to be skin-contact points.
- A symmetric five-sample filter is baked once at load: world rotations for
  arms, local joint rotations for fingers. Fingers retain their curl when the
  wrist turns. Gathered contact targets follow the hand, avoiding finger opening
  while the arm is smoothed. Bounded corrections avoid snapping into a pinch.
- Fingertip offsets are measured from the bundled avatar's weighted skin
  vertices, including its distinct thumb shape. Each long finger's intermediate
  and distal hinge follows that digit instead of using one shared palm axis.
  Thumb phalanges also match source segment directions, compensating for the
  avatar's abducted rest thumb; copying joint angles alone points it incorrectly.
  Reproduce the measurements with `node tools/calibrateVrmHands.mjs` in frontend;
  the script checks the avatar SHA before updating the calibration.
- Facial brow/eye/mouth morphs are independent. Grammatical brow cues do not
  trigger an unrelated surprised-mouth expression. Their channels remain outside
  the motion filter so clause boundaries remain intact.
- The female preview includes emotional tone controls: From animation (default),
  Neutral, Happy, Sad and Concerned, with a strength slider and optional natural
  blinking. Automatic affect follows existing recorded smile/frown cues; it does
  not infer sentiment from arbitrary text. Cosmetic brows/eye narrowing yield to
  explicit brow and widened-eye cues; recorded mouth opening/down and blinks are
  retained even at zero emotional strength. Cosmetic blinking follows absolute
  animation time and is suppressed during widened-eye cues. Presets affect only
  the live preview; downloadable motion/GLB/VRM assets do not bake these settings.
- Playback and seeking use absolute time. Time-history hair/spring simulation is
  disabled. New previews default to VRM; the selector retains the original avatar.

This adapter is calibrated for the bundled sample. Loading arbitrary VRM models
is not implemented: another avatar needs a new face/palm/length/morph calibration,
its own usage permissions and renewed signer review. VRoid Studio is a possible
authoring route for a custom character:
[official VRM export documentation](https://vroid.pixiv.help/hc/en-us/articles/15760756822297-I-want-to-learn-more-about-the-VRM-export-feature).

## Validation and limits

Run `node --test src/avatar/facialExpressions.test.mjs src/avatar/vrmSigningRig.test.mjs src/animationTiming.test.mjs`
from frontend. Tests cover the actual bundled skeleton, missing finger chains,
palms, fingertip proximity, deterministic scrubbing, independent face cues, and a
continuous shoulder-fold regression. Backend tests cover mapping and delivery.

For the full local twenty-sign scene:

```powershell
.tools/blender-4.5.1-windows-x64/blender.exe --background --python-exit-code 1 --python tools/export_saved_motion.py
cd frontend
node tools/reviewVrm.mjs
```

This uses the ignored saved reference scene in `data/motion-review/review.blend`.
For fresh sentence jobs, `tools/review_isl_grammar.py` also exercises motion export.

The full scene review covers 2,334 frames. On this avatar the filtered maximum
wrist deviation from the unsmoothed IK goal is about 2.6 cm; the maximum calibrated
full-gather fingertip target error is about 1.6 cm (previous adapter: 3.0 cm).
Maximum finger rotation per frame fell from 43.2° to 36.3°. Arm rotation reaches
32.5° per frame, compared with 29.7° before recalibration. Arm and finger steps
remain below the experimental 35° and 50° per-frame checks, respectively, at
30 fps. Scrubbing reproduces the same pose. These are mechanical tolerances,
not language-accuracy or skin-collision measurements.

Fingertip endpoints use distal-weighted rest-skin caps, rather than last-phalanx
length estimates. This is a geometric proxy; deformed surface collisions are not
measured by the skeleton review. Mesh contact, thumb
opposition, hair occlusion, regional signs and facial grammar still need visual
and fluent signer review. Skin collision handling and a full biomechanical joint
limit model are not implemented. The new avatar improves the visual/rig base;
it does not turn the existing candidate motions into verified ISL.
