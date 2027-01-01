# Automatic video-to-sign motion

This pipeline turns a sign video into avatar motion without per-sign code. It runs beside the hand-authored signs and is off by default.

```
video → track_signs.py → convert_signs.py → score_signs.py → export_motion.py → signer review
        (MediaPipe)      (motion file)      (green/amber/red)  (avatar motion)
```

Output is always `unreviewed`. A good score means the motion resembles the video. It does not mean the sign is correct ISL.

## Add a batch of new signs

One command downloads ISLRTC clips, tracks, converts, grades and exports them. It works from any folder and can be stopped and run again.

```powershell
powershell -ExecutionPolicy Bypass -File "C:\path\to\SIGNiFy\tools\convert_new_signs.ps1" -Count 100
```

- `-Words "mango,library" -Name my-words` converts chosen words instead of the everyday list.
- `-SkipDownload` repeats the later steps on clips you already have.
- Clips longer than 20 seconds or from another channel are rejected. The review list is `data/auto-motion/batch-<name>.csv`; check `dictionary_title` for sense mismatches.

Clips stay local under the ignored `data/` folder. Sources are recorded in `models/signs/batches/`.

To convert your own clips, name each file after its sign, then run `track_signs.py --videos <folder>`, `convert_signs.py`, `score_signs.py` and `export_motion.py` with `.tools/motion-env/Scripts/python.exe`.

## See the signs in the app

Set the switch in the same window that starts the backend:

```powershell
cd "C:\path\to\SIGNiFy"
$env:SIGNIFY_MOTION_SOURCE = "auto"      # or "authored"; unset for the built-in signs
powershell -ExecutionPolicy Bypass -File tools\start_backend.ps1
```

In the Library, choose **Word by word** above the text box and type the words, or use **Sentence** for the patterns listed under "New words in sentences". Browse the new signs at `/review`. A further batch also needs its words added to `models/signs/grammar_lexicon.json` before they work in sentences. Red signs are never loaded.

## Check the results

```powershell
$py = ".tools/motion-env/Scripts/python.exe"
& $py tools/export_motion.py               # avatar motion without Blender, seconds for the whole library
node frontend/tools/reviewAutoMotion.mjs   # plays every sign on the real avatar skeleton
.tools/blender-4.5.1-windows-x64/blender.exe --background --python-exit-code 1 --python tools/review_auto_signs.py -- hello my husband
& $py tools/make_review_sheets.py          # video above avatar, in data/auto-motion/review/auto
```

`export_motion.py` matches the Blender export to a median of 0.00 degrees per joint. During fast lifts the wrist can differ briefly, by up to 53 mm, because Blender curves between samples. Sentences still use Blender.

## Motion files

`models/signs/motions/auto/<sign>.json` and `motions/authored/<sign>.json` share one format: duration, active window, hands used, contacts, source SHA-256, quality and about 15 poses per second. `authored` is an exact copy of the current Python signs. `motion_files.py` validates and loads them.

## How the converter works

- **Hands:** each hand is detected again in an enlarged crop, which recovers hands lost by the full-frame pass. Brief flips and gaps are repaired from neighbouring frames.
- **Body proportions:** positions are scaled to the avatar's broad shoulders, short torso and small hands. Heights near the face snap to its chin, mouth, eyes and forehead.
- **Contact:** near the face, the nearest fingertip is placed instead of the wrist. When hands touch in the video, the same joints are brought together, and palms seen pressed together are squared up so they meet flat.
- **Hidden hands:** when one hand hides the other, the tracker can report the visible hand twice. The hand is kept for the arm it belongs to. Short gaps are bridged from nearby frames; in longer ones the hidden hand mirrors the visible one, which is an assumption. Those signs are marked "one hand hides the other".
- **Solid hands:** in the browser, `handCollision.mjs` gives every finger, palm and forearm a thickness measured on the avatar. Parts may touch but not pass through each other. The correction is chosen over the whole movement, favouring depth, so hands do not jump. Nearby hands also keep their distance in hand lengths, because this avatar has narrow shoulders. Built-in signs played on their own are unchanged.
- **Depth:** estimated from one camera, so it is the least certain part.

## Scores

| Check | Hand-authored | Automatic |
| --- | --- | --- |
| Palm facing within 50° of the blind label | 17/25 | 18/25 |
| Finger direction within 45° of the blind label | 21/30 | 21/30 |
| Fingers correctly straight or bent | 115/116 | 102/116 |
| One- or two-handed correct | 35/35 | 35/35 |
| Hand bones against the video, median | 27.2° | 8.2° |

`pose_labels.json` holds 36 signs labelled by eye from one frame each, before tracking. The labels are coarse and were made by an AI assistant, not a signer. After the first scoring run, the metric was changed to compare visible finger direction instead of palm-bone direction; labels were not changed. The last row uses the same 2D landmarks the converter reads, so it favours the automatic motion.

Grades: **green** needs a quick look, **amber** needs inspection, **red** is never loaded. Signs where the hands touch are always amber.

Current grades for 587 signs: 230 green, 339 amber, 18 red. YOU was corrected after seeing its video, so its label no longer counts as a blind check. Hands still overlap by more than 1 cm in two signs: nothing and doctor.

## Where later batches come from

YouTube stopped the second batch with a bot check, so `tools/fetch_dictionary_batch.py` downloads from a public copy of the dictionary ISLRTC released on data.gov.in. Run `tools/convert_next_400.cmd`. Words come from `models/signs/batches/everyday-2.txt`. Confirm the licence shown on the data.gov.in page before any release; the copy's own licence label is not ISLRTC's permission.

## Facial expressions

`tools/track_faces.py` enlarges the signer's face and measures brows, eyelids, lips and mouth corners. `tools/face_expressions.py` compares each frame with that signer's own resting face and gives twelve channels from 0 to 1 (smile, frown, teeth, open or rounded mouth, brows up, down or sad, eyes wide, narrowed or closed). The converter stores them in every sign, and sentences use them too.

Parts of the face hidden behind a hand are filled from the frames around them. Puffed cheeks, tongue and gaze are not measured. Two choices are rules, not measurements: lowered brows look sad or angry depending on the mouth, and a signer who rests with a smile counts as smiling. A fluent signer should check both.

Signs that still use a built-in motion have no measured expression.

## Sentence flow and tone

With `SIGNIFY_MOTION_SOURCE` set, neighbouring signs play as one movement (`models/animation/sentence_flow.py`): waiting is trimmed, the hands go straight on to the next sign, and an unused hand lowers by itself. A single word without a tone keeps its dictionary timing.

`models/pipeline/sentence_tone.py` gives each sentence one tone: happy, playful, sad, angry, worried or surprised. It reads words, negation, emoji, laughter and "just kidding". The tone decides the face for the whole sentence, so "I am sorry haha" smiles although the clip of SORRY looks upset. The Library has a tone menu that overrides this. Without a clear tone, signs keep their own faces. The tone comes from text only; the sound of the voice in an uploaded video is not used yet.

The tone faces and the joining speed are choices made for this avatar, not ISL rules. A fluent signer should review them.

Batch everyday-2 added 400 signs: 373 are usable, 16 failed the automatic check and 11 were held back by eye.

## Reviewing signs

Open `/review` in the app. It plays each source video beside the avatar. Approve, Needs fixing and Reject are saved in `models/signs/motions/review_decisions.json`; the last two keep a sign out of sentences. Red signs stay out even if approved. The AI checks in that file are not signer reviews.

`motions/corrections.json` lists per-clip fixes the converter applies. Only YOU has one.

## New words in sentences

`models/signs/grammar_lexicon.json` gives each new word its grammar role. With `SIGNIFY_MOTION_SOURCE=auto`, these work: "I drink tea.", "Today I go to market.", "My uncle eats rice.", "I am tired.", "Tomorrow I travel.", "Are you sick?"

Still blocked: "a" and "the", adjectives before nouns ("new phone"), "I am working", negatives, and asking or answering a person. WASH (face only), OLD (things only), STRONG and COUGH work alone but not in sentences, because the video shows a narrower meaning.

## Known limits

- Flat palm-up support hands still tilt up somewhat (RICE, WALK, WRITE).

- Crossed or hidden fists can look half open (LOVE), and clasped hands are approximate (FRIEND, WE).
- Pointing straight at the camera is foreshortened (ALL; YOU still angles slightly sideways).
- Brow and mouth measurements are saved but do not drive the avatar yet.
- HE, SHE, WE and THEY aimed at a person in a sentence use timing written for the authored signs. Check them before using `auto` in dialogue.
- Sentence previews still take Blender about 15 seconds or more.

## Rights

The tools use MediaPipe, which is Apache-2.0. No WiLoR, MANO, SMPL-X or GloSL material is used. The source videos have their own terms: ISLRTC does not allow resale or profiteering, and RKMVERI's terms have not been confirmed. Get permission from both before releasing motion derived from their videos commercially or as open source.
