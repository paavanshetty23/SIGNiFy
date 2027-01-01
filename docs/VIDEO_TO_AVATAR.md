# From an ISL reference video to an avatar sign

This is the workflow used for EAT, DRINK, TODAY and TOMORROW. Each sign has its own source, authored motion and review status. The four entries are available in the Library without a speech API key.

| Sign | Original ISLRTC video | What to match |
| --- | --- | --- |
| EAT | [Official EAT clip](https://www.youtube.com/watch?v=Cgs1MibMXJ0) | The right fingertips gather as they rise to the lips. The mouth parts on approach, and the hand makes a small retreat and return before lowering. |
| DRINK | [Official DRINK clip](https://www.youtube.com/watch?v=0HcbAAaV73Y) | The curved right hand leads with the thumb side. The wrist rises and tilts as the head lifts slightly. |
| TODAY | [Official TODAY clip](https://www.youtube.com/watch?v=Iji2l3tYxHc) | The right index points down for three small beats in front of the torso. |
| TOMORROW | [Official TOMORROW clip](https://www.youtube.com/watch?v=0DYb-qL1t0A) | The right index starts up, turns down, then sweeps forward with a curved thumb and index. |

## Find and record the human reference

1. Look up the intended word and meaning in the ISLRTC dictionary. A discovery index can help locate videos. Verify the original title and channel, then watch the clip before choosing a variant. For this batch, all four video records list the ISLRTC channel ID `UC3AcGIlqVI4nJWCwHgHFXtg`. [ISLRTC dictionary FAQ](https://islrtc.nic.in/faq/)
2. Add the word, variant, source URL and video ID to `models/signs/isl_reference_library.json`. Record the clip window and which region or variant is known. Store a SHA-256 fingerprint of the local research clip so someone else can identify the frames used. The Library links to the original. Local clips and raw landmarks live under ignored `data/`.
3. With yt-dlp and Node installed, fetch catalog entries for local research. Use the publisher's attribution and usage guidance before preparing or sharing assets.

   ```powershell
   .venv/Scripts/python.exe tools/fetch_isl_references.py eat drink today tomorrow
   ```

## Map the sign to the rig

1. Scrub the source and note the start, holds, reversals and release. Use close frames to identify which fingers extend or curl, which side of the hand faces the camera, and where it approaches the face or body.
2. In the optional Python 3.11 motion environment, track all the decoded frames with MediaPipe Holistic, then derive shoulder-scaled wrist coordinates, finger bend estimates and head-motion proxies. These clips are front-facing. Depth, exact skin contact, thumb opposition and palm angle require authored decisions and review.

   ```powershell
   .tools/motion-env/Scripts/python.exe tools/track_isl_references.py eat drink today tomorrow
   .venv/Scripts/python.exe tools/build_reference_tracks.py eat drink today tomorrow
   ```

3. In `models/signs/reference_signs.py`, place key poses at normalized times from 0 to 1. Set performer-side wrists, finger direction, palm normal, handshape and head or mouth cues. For these four entries the authored wrist path and critical handshapes take priority over noisy landmarks. The tracked head proxies are blended with the authored movement.
4. Add the active window to `models/animation/clause_motion.py` so sentence playback can trim internal rest poses without cutting off the meaningful movement. The timeline records how to recover the authored phase for face contact during sentence playback.
5. Blender solves the arm and finger joints and exports GLB plus the independent motion JSON. The browser retargets that motion to the female VRM, where its measured lip anchor is used for the EAT fingertip gather and DRINK thumb approach.

## Validate individually and in sentences

1. In the Library, build each sign alone. Compare it with its original, scrub the approach and release, and orbit the avatar to inspect depth or clipping. For temporal signs, check the beat count and direction changes. Record the source timestamp, preview frame, avatar variant and any correction.
2. Build the two supported examples **“Today you eat food.”** and **“Tomorrow you drink water.”** The candidate plans are `TODAY YOU FOOD EAT` and `TOMORROW YOU WATER DRINK`. Compare participant roles, object placement and temporal cues. Inspect the transitions and confirm all signs are backed by dedicated motions.
3. Run the mechanical checks from the repository root. The Blender script exports the four isolated clips and both clauses, and checks the planner and exported sign order. The Node script uses the actual VRM skeleton and checks finite poses, rotation steps, contact placement and pointing direction.

   ```powershell
   .tools/blender-4.5.1-windows-x64/blender.exe --background --python-exit-code 1 --python tools/review_vocabulary_batch.py
   node frontend/tools/reviewVocabularyBatch.mjs
   .venv/Scripts/python.exe -m pytest backend/tests -q
   ```

   Exports and geometry results are written to `data/vocabulary-review/`.

   This batch passed across 372 isolated frames and 446 sentence frames. At the sampled holds, the VRM's nearest EAT fingertip was within 7 mm of the calibrated lip target and DRINK's thumb within 10 mm. The largest arm step was about 29° and the largest finger step about 46° at 30 fps.
4. Have a fluent ISL signer check recognizability, meaning, regional suitability and sentence flow. Record their feedback against the exact preview and variant. Automated checks establish motion and pipeline behavior. Signer review is still pending for this batch.

## SEE, LOVE and the pronoun batch

The SEE comparison uses source frames around 1.32 s and 1.92 s. The index and middle fingers form a V beside the right eye and stay extended as the wrist moves forward. The ring and little fingers stay folded. The LOVE comparison uses frames around 1.19 s and 1.83 s. Loose fists close before crossing over the upper chest, stay closed through the crossing, then open on release. The review used front and side renders of the Blender avatar alongside the front-facing source frames. The ISLRTC clips supply a single camera angle, so the modeled side view checks depth and separation in the avatar. [ISLRTC SEE](https://www.youtube.com/watch?v=7ZzerQxIzp4) · [ISLRTC LOVE](https://www.youtube.com/watch?v=BppcZzS6-Jg)

HE, SHE, WE and THEY use the exact downloaded ISLRTC clips. HE and SHE each use a face-side cue followed by a point. WE brings both curved hands together at the chest. THEY sweeps the right index through a pointing area. The original media remains local. The Library lists these as isolated candidates. Sentence plans still require reviewed spatial references for these pronouns. [HE](https://www.youtube.com/watch?v=DrNfHyG38aw) · [SHE](https://www.youtube.com/watch?v=GGc4VrmWcBg) · [WE](https://www.youtube.com/watch?v=hNkBC1bIFz8) · [THEY](https://www.youtube.com/watch?v=7qLPwuH3tVw)

```powershell
.tools/blender-4.5.1-windows-x64/blender.exe --background --python-exit-code 1 --python tools/review_vocabulary_batch.py -- see love he she we they
node frontend/tools/reviewReferenceHandshapes.mjs
```

On the female VRM at 30 fps, SEE's peak finger rotation fell from 50.2° to 25.5° per frame. The extended fingertips stayed about 45 mm apart at the three sampled holds. LOVE fell from 60.1° to 38.6° per frame and kept a 30 mm wrist depth offset at the crossed hold. The four pronoun exports passed the same 50° frame-to-frame check, with peaks from 19.9° to 29.4°. All six remain pending fluent signer review.

### Pronoun validation in isolation and dialogue

Each comparison sheet in `data/vocabulary-review/angle-review/` shows the source frame, the Blender avatar from the front and the avatar from the side. The right index stayed extended in the HE, SHE and THEY pointing samples on the female VRM. The side view for THEY shows the forward part of the sweep. WE's wrist separation fell from 350 mm to 86 mm; the precise clasp remains an approximation. In the front comparisons, HE's cue is higher than in the source, and the avatar's gaze turn is subtler in SHE and THEY. The source footage is front-facing.

The dialogue check used timestamped utterances with controlled speaker labels at `POST /api/plan-isl`. Asha's “She drinks water” proposed Maya, and Maya's “He drinks water” proposed Dev. When a later handoff introduced a second plausible male referent, “he” returned both Dev and Ravi. The singular proposals carry transcript evidence and times. WE and THEY produced glosses without group members or a pointing target. The same gap occurred when the transcript explicitly named the group before a handoff.

The planner preserved the turn labels and their timestamps. Rendering stayed gated on spatial reference and speaker perspective. The fixed directions in the isolated motions are properties of those source clips. For dialogue, a referent needs a consistent signing-space location that the renderer can use across speaker changes. The existing automatic panel run also remained plan-only when “she” was linked to “my mother.”

```powershell
node frontend/tools/reviewReferenceHandshapes.mjs he she we they
.venv/Scripts/python.exe -m pytest backend/tests/test_discourse_context.py -q
```

## MY in the three-speaker panel

The FDMSE source shows a closed right fist rising at about 0.3 s, settling against the upper chest by 0.6 s, and releasing around 1.4 s. The revised motion closes the fingers during the lift, holds the fist near the chest, and opens gradually during the next sign. Front and side views of the Blender export were compared at the rise, hold and release. The source has only a front view, so depth is estimated. The female VRM was also checked at the chest hold in Video Studio. [FDMSE MY](https://cs.rkmvu.ac.in/~isl/assets/videos/My.mp4)

The baseline showed a 46.7° world-space finger rotation in a single frame as the fist changed into the gathered shape of HUSBAND. The new motion uses 16 frames for transitions involving MY instead of eight and eases the secondary fingertip correction as the hand gathers. The isolated export peaked at 32.0° per frame. A fresh audio-only run of the 87-second panel produced 21 turns across three speakers. At 30 fps, the right-hand finger peaks during the transitions were 32.8° for MY to HUSBAND, 10.3° for HUSBAND to HOME and 17.1° for MY directly to HOME. The corresponding boundaries on the video clock were 59.62, 59.96 and 65.304 s. The player followed both sequences at quarter speed and returned to the start on a backward seek.

The panel's FOOD contact check also exposed a phase mismatch in cropped sentence motion. The player and check now use the original gesture phase. Both pulses passed with clearances of 3.1 and 3.9 mm from the avatar's calibrated lip surface. The results are mechanical checks pending fluent ISL review. [Local panel preview](http://127.0.0.1:5183/process?job=panel-my-motion)

```powershell
node frontend/tools/reviewReferenceHandshapes.mjs my
node frontend/tools/reviewSigningSpace.mjs --real --job=panel-my-motion
node frontend/tools/reviewFoodContact.mjs data/speaker-review/panel-my-motion.motion.json data/speaker-review/panel-my-motion.metadata.json
```

## HUSBAND in the panel

The FDMSE reference shows the right thumb and index closing near the right side of the upper lip at about 0.4–0.7 s. The left hand rises as the right hand opens and descends. The hands meet around 1.25 s and hold until about 2 s, with the right palm down above the upturned left palm. The revised candidate uses a distinct thumb and index closure with the remaining fingers bent. The two hands meet horizontally. The comparison sheet in `data/vocabulary-review/angle-review/husband-comparison.jpg` shows source frames beside front and side Blender views. The source camera is frontal, so the depth of both contacts is estimated. [FDMSE HUSBAND](https://cs.rkmvu.ac.in/~isl/assets/videos/Husband.mp4)

The female VRM's thumb–index distance decreased from 48 to 14 mm. At the meet, the middle fingertips overlapped horizontally by 93 mm with 6 mm of vertical separation and 4 mm of depth offset. These are joint and fingertip measurements. They do not establish exact skin contact. The 112-frame isolated export peaked at 44.8° of finger rotation per frame.

The same 87-second panel was processed from audio without speaker labels or a supplied count. It produced 21 turns across three speakers. The clip's HUSBAND interval ran from 59.62 to 59.96 s. The upper-lip cue was sampled at 59.67 s and the hand meet at 59.84 s. Quarter-speed playback advanced from MY through HUSBAND to HOME, and a backward seek returned to the upper-lip cue at 59.70 s. The sign remains a candidate pending fluent ISL review. [Panel retest](http://127.0.0.1:5183/process?job=panel-husband-final)

```powershell
node frontend/tools/reviewReferenceHandshapes.mjs husband
node frontend/tools/reviewSigningSpace.mjs --real --job=panel-husband-final
```

## HOME after HUSBAND and MY

The ISLRTC clip shows the two hands rising, meeting in front of the mouth and lowering together. The projected angle between the two wrist-to-middle-fingertip lines was about 62–64° during the hold. The previous female VRM pose measured 75° and the middle fingertips crossed by about 5 mm. The revised pose uses the actual fingertip offset from each wrist and holds a 63.2° roof with a 6 mm middle-fingertip gap and a 13 mm index gap. The Blender export also compensates for the finger base offset and keeps the fingers flat while the hands meet. Its middle fingertips are 6 mm apart during the hold. The comparison sheet in `data/vocabulary-review/angle-review/home-comparison.jpg` shows the reference, front view and side view. The source has one frontal camera, so depth and skin contact remain estimates. [ISLRTC House, home](https://www.youtube.com/watch?v=U--0FZU2bDg)

The audio-only rerun detected 21 turns across three speaker labels. HOME started at 59.96 s after HUSBAND and 65.304 s after MY. The rig check sampled the roof at 59.994, 60.037 and 60.079 s in the first sequence and at 65.358, 65.425 and 65.493 s in the second. The checks passed for fingertip order, spacing, angle and depth alignment. Quarter-speed playback showed both transitions, and a backward seek returned to the first roof at 60.00 s. The sign still needs fluent ISL review. [Local panel retest](http://127.0.0.1:5183/process?job=panel-home-final)

```powershell
node frontend/tools/reviewTwoHandedSigns.mjs
node frontend/tools/reviewSigningSpace.mjs --real --job=panel-home-final
```
