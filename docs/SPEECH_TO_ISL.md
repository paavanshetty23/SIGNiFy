# From a recording to a timed ISL plan

The Video Studio prepares a reviewable plan from the full English transcript. The separate Key Phrases panel is a browsing aid. The planner uses all the transcript text and records unresolved material instead of using the extracted phrases as a summary for translation.

1. Transcribe the recording and keep the original text and segment timestamps.
2. Align transcript tokens to segment text. Use matched speech-recognition word timestamps when available from speaker alignment and estimate timing within the segment otherwise. The plan can follow a clause across a speech segment boundary.
3. Identify each clause and use the existing ISL planner to propose roles, polarity, time, question type and head or facial cues where supported. Store the original clause text next to its candidate gloss.
4. Keep explicit reason, result, contrast and sequence links between clauses. The local speaker detector supplies anonymous labels and the context model proposes references such as “she” and “that” with transcript evidence and timestamps.
5. Attach the plan to the video result. The timeline shows the active clause during uploaded-video playback and lets a reviewer jump to its start. YouTube previews show the estimated times beside the embedded video. The candidate avatar remains optional for supported plans.

For example, **“You go home because you are sad”** yields the candidate clauses **YOU HOME GO** and **YOU SAD**, plus a reason link from the first clause to the second. The reason remains visible and is flagged for ISL realization review. An animation of the whole sentence remains gated until that relationship can be expressed. The planner also preserves negation, so **“You are not happy”** keeps its unresolved grammatical NEG motion.

## Test without a speech key

Send JSON to `POST /api/plan-isl` to use an existing transcript and timestamps:

```json
{
  "text": "You go home because you are sad.",
  "segments": [
    {"start": 2, "end": 7, "text": "You go home because you are sad."}
  ]
}
```

For a conversation transcript, add a `speaker` field to each known turn using consistent labels. Without timestamps, the same endpoint accepts plain text and marks its plan untimed. A recording still needs speech transcription before planning.

## How the context model works

The current model runs locally with explicit rules and a six-clause lookback for people and objects. It uses stated descriptions such as “Maya is a woman” as evidence for a later “she.” First-person references use the supplied speaker label. A demonstrative can refer to a prior proposition or to an object. The timeline shows alternatives when several possibilities remain and marks references without evidence as unresolved. Clicking an evidence link in an uploaded video seeks to the earlier mention.

The conversation fixture changes from Asha to Dev and back. The longer explanation includes a clear “she” and a later “she” with two possible antecedents. Tests check transcript spans, timestamp windows, demonstratives referring to earlier text, and separation from grammatical “that” in “You know that she is sad.” The fixtures are in `backend/tests/fixtures/discourse_context.json`.

Browser validation used two synthetic video clocks with those supplied transcripts. The conversation seek reached Dev at 4.5 s, Asha at 8.3 s and the Maya mention at 0.5 s. In the explanation, the ambiguous clause at 22 s linked back to the earlier mention at 18 s, and “that book” at 29 s linked to “a book” at 28 s. The active clause followed each seek. These checks isolate synchronization from speech recognition.

## Automatic speaker detection

Upload processing runs an optional offline sherpa-onnx diarizer on the same normalized mono audio used for transcription. The pyannote segmentation model estimates who is speaking when, the WeSpeaker embedding model groups turns, and the system numbers the speakers in order of appearance. Groq supplies segment and word timestamps. The alignment layer splits a transcript segment at a detected change when the word times support it. Brief uncertain words and overlapping speakers with no clear assignment keep no speaker label. The plan keeps its rendering gate for unreviewed speaker perspective changes.

Install the optional runtime in a Python environment supported by sherpa-onnx, then place the following files under `data/speaker-models` or set `SPEAKER_MODEL_DIR`. On this workspace the backend uses the Python executable in `.tools/motion-env`. Set `SPEAKER_PYTHON` to use another interpreter. When the runtime or models are unavailable, transcription and planning remain available and the result reports that detection could not run.

- Install `backend/requirements_speaker.txt` in that interpreter. The runtime was tested with `sherpa-onnx==2.0.4`. Install `faster-whisper` there too if running the offline QA tool.
- Extract the segmentation archive with its directory structure so the file is `sherpa-onnx-pyannote-segmentation-3-0/model.onnx`. [Official segmentation archive](https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-segmentation-models/sherpa-onnx-pyannote-segmentation-3-0.tar.bz2)
- Save the embedding model as `wespeaker_en_voxceleb_CAM++.onnx`. [Official embedding model](https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/wespeaker_en_voxceleb_CAM++.onnx)

For real-video QA without a Groq key, `tools/review_speaker_video.py` runs the normal video worker with local faster-whisper substituted for transcription. Pass the local video excerpt, the local Whisper model directory and an FFmpeg path if it is outside PATH. This test used Whisper `base.en` and a 44-second excerpt from **2:34 to 3:18** in the Obama Foundation conversation. Neither the speaker count nor the labels were provided to the models. The publisher's captions place the start of the guest's response about 33.38 s into the excerpt. The audio model assigned that handoff at 33.26 s. [Original conversation](https://www.youtube.com/watch?v=UbpNGJis9bs&t=154s)

In Video Studio, playback crossed into Speaker 2 while highlighting the guest's reply. Seeking to the later Speaker 2 clause at about 38.36 s highlighted that clause. In the earlier speaker's question, “she” linked to the girl's introduction at 7.22 s and “that picture” linked to the reported description at 10.41 s. The offline transcript spelled the name “Kim Tui,” while the publisher's captions spell it “Kim Thuy.” The context model retains the transcription as evidence rather than silently correcting it.

### Three-person panel with interruptions

The follow-up used **17:58–20:16** from the same panel with local Whisper `base.en`. The worker received only the video. The speaker count, labels and publisher captions were withheld from inference. Captions were used afterward to compare the main handoffs and short replies. [Original panel excerpt](https://www.youtube.com/watch?v=UbpNGJis9bs&t=1078s)

- The first clustering pass returned four labels across 29 speech intervals. Raising the merge threshold from 0.50 to 0.65 returned three labels across 28 intervals and reunited the host's speech after the joke around 47.8 s. The earlier 44-second check still returned two speakers with the same 33.26 s handoff. These two clips are checks of the setting, with broader testing still needed.
- The diarizer found overlapping voices near 19.34 s and 42.91 s. Whisper omitted the brief agreement near 19 s and combined words across the interruption near 43 s. The plan left that mixed clause unassigned. A short thank-you near 37 s was still attributed to the host.
- The model proposed the explicitly attached family mention for “she” at 116.54 s. The contextual uses of “that” near 42.48 s, 48.80 s and 54.11 s are visible as unresolved. The question about how the mother managed her responsibilities also remains unresolved at the reference level.
- Video Studio showed both voices during playback and highlighted the guest's reply when Speaker 3 took over around 91 s. Clicking the evidence for “she” sought to 113.26 s and highlighted the containing clause. A backward seek to 47.58 s highlighted the host's resumed turn. This review covered the plan timeline and source video clock. The panel result is plan-only.

To recreate the local review, run the worker with the panel excerpt and model directory. Replace `ffmpeg` with the executable path when needed.

```powershell
.venv/Scripts/python.exe tools/review_speaker_video.py data/speaker-review/panel.mp4 data/speaker-models/whisper-base-en --ffmpeg ffmpeg --job speaker-panel
```

### Brief replies and overlapping speech

The worker now checks short, punctuated utterances against voice embeddings from longer, non-overlapping stretches in the same recording. When the speech recognizer emits a zero-duration word, the alignment preserves the surrounding word timestamps and uses the neighboring label for that token. In the original panel, the new pass assigned “thank you” at 37.12–37.74 s to Speaker 3. The browser highlighted that clause and showed Speaker 3 at the seek position. The review timeline also has seekable markers for detected overlapping speech without a corresponding attributed transcript. Seeking to the brief agreement at 19.34 s showed both detected labels. Targeted recognition attempts returned inconsistent words with low confidence there, so the marker records the gap in the audio timeline.

The independent test used **1:17:02–1:19:34** from the Obama Foundation conversation moderated by Yara Shahidi. The worker received no speaker count, labels or captions and separated the excerpt into three voice labels. In the browser, the active plan followed Speaker 3 near 60.52 s and Speaker 2 near 62.13 s. The evidence jump for “that's” returned to the preceding remark at 31.78 s. The excerpt starts after the earlier introduction, and the model left “she” unresolved. Rapid stage greetings and crowd noise still limit who can be reliably attributed. [Independent conversation excerpt](https://www.youtube.com/watch?v=Ioz96L5xASk&t=4622s)

## Signing-space previews

Enable **Build an avatar preview** in Video Studio. Supported clauses carry the resolved pointing through the complete sentence motion. When the full plan needs review, Video Studio can play its supported sentences with resolved pointing. If no such sentence is supported, it can show a reference-only preview. Each referent keeps a location for the clip. HE and SHE keep their source face cues and aim the final point at the selected person. THEY sweeps through the group's locations or around a location assigned to a collective. WE keeps the two-handed sign and adds an experimental cue toward the other members. “I” in a group introduction binds to the speaker of that introduction. Ambiguous or unattributed references leave the avatar at rest.

Group resolution covers explicit pairs such as “Maya and I” and some collective phrases, such as “these children” or “I play with my friends.” WE selects a recent eligible group that includes the current speaker. THEY selects a group that excludes the current speaker. When several groups qualify, the plan shows the alternatives. Video Studio identifies the active speaker and members alongside the avatar. Long clauses cap reference-only playback to a three-second window near the pronoun. These motion previews and speaker perspective still need fluent ISL review.

The 36-second scripted fixture uses known speaker labels and a captioned review video. The real panel was also replayed with the previously detected labels. Run the scripted test from the project root with `BLENDER_PATH` pointing to Blender and specify the FFmpeg executable if it is outside PATH.

```powershell
.venv/Scripts/python.exe tools/review_signing_space.py --ffmpeg ffmpeg
node frontend/tools/reviewSigningSpace.mjs
```

The fixture checks left and right pointing, two different THEY sweeps, two speaker-relative WE cues, and a backward seek. The motion check projects the index direction on the bundled female VRM at the actual media times. The largest error across the sampled points was about 6°. The three speaker labels in this fixture are supplied as test data so that the geometry check can isolate reference binding from speech recognition. In the real panel, the preview for Speaker 3's “she” ran from 115.12 to 118.12 s. The pronoun jump reached 116.54 s with “my mother” active, and the evidence jump reached 113.28 s with the avatar at rest.

The updated fixture exports six complete sentence candidates with 18 animated signs. Browser playback continued from WE to WATER within the sentence, then a jump to the next THEY selected a different group. A separate 87-second test used **41:55–43:22** from the original panel. The worker inferred three speaker labels from the audio without a supplied count, names or captions. The real clip gave THEY at 35.24 s for “these computers” and WE at 61.32 s for the speaker and her mahjong friends. The female VRM aimed at different locations and both seeks stayed on the video clock. The surrounding utterances exceeded the sentence profile, so the real clip used the reference-only preview. [Original panel excerpt](https://www.youtube.com/watch?v=UbpNGJis9bs&t=2515s)

### Structured analysis of the panel utterances

The grammar now records the computer utterance's topic, relative clause and comment with their original text spans. The mahjong utterance retains the introductory time frame, its main clause and the following coordinated or sequential actions. Video Studio exposes the components under **Full grammar analysis**, with candidate roles and outstanding motions. COMPUTER and PLAY have isolated candidates built from the publisher's clips. Both exported successfully and passed a per-frame motion check on the female VRM. [ISLRTC COMPUTER](https://www.youtube.com/watch?v=4epyVRUXIWA) · [ISLRTC PLAY](https://www.youtube.com/watch?v=gldUPLf591Y)

A fresh Whisper pass and new diarization used the same audio without captions, names or an expected speaker count. The player previews THEY at 35.24 s for the computers and WE at 61.32 s for the mahjong group.

BRING has a two-handed reference motion from RKMVERI. Its source groups “bring,” “guide” and “lead.” The isolated motion and the supported “You bring food” example both export, and the food sense still needs review in context. Early motion comparisons found sentence-level examples for BRING and passenger DROP OFF in GloSL. These pose files have utterance annotations and no word-level boundaries. The school transport construction and the figurative DISCONNECT FROM REALITY remain open. [RKMVERI source](https://cs.rkmvu.ac.in/~isl/assets/videos/Bring%20or%20Guide%20or%20Lead.mp4) · [GloSL ISL annotations](https://huggingface.co/datasets/pedroodb/glosl-isl/blob/main/annotations.csv)

The female avatar also previews authored brow and head cues across the computer topic and relative clause, and across the introductory mahjong time frame. Both return to baseline at their respective boundaries. The source clock drives the cues during playback and seeking. The ISL grammar sources describe embedding and clause boundaries, while the exact brow and pitch curves here are animation candidates that still need a fluent ISL review. The real panel remains a pointing and face-cue preview while the two full lines need more lexical coverage and reviewed sentence signing. [ISL relative and simultaneous clauses](https://lms.jamdeaf.org.jm/pluginfile.php/1489/mod_resource/content/1/The_Peoples_Linguistic_Survey_of_India_S.pdf#page=65) · [ICOSAL ISL embedding analysis](https://www.cse.iitk.ac.in/users/purushot/slides/isl-icosal08.pdf)

The cue retest detected 21 turns across three speaker labels. The computer cue runs at 29.26–33.50 s, and the mahjong cue at 59.28–61.32 s. The rig check verified both cue releases and measured the pointing in the same run, with sampled bearings within 0.06 radians of their targets. The video controls sought to 35.24 s for THEY and 61.32 s for WE. A backward seek also reactivated the computer cue at 29.26 s. [Local retest](http://127.0.0.1:5183/process?job=speaker-panel-face-cues)

### Partial signing of the mahjong passage

The video worker can now animate complete parts of a time-framed utterance when the full sentence still needs review. Each part needs a known speaker, available motions and resolved references. The player uses the part's source interval, keeps the planned sign order inside it, and returns the hands to rest across missing actions. A separate cue follows the original video clock across the introductory time frame. The full sentence remains marked for review.

The fresh audio-only run of the same 87-second panel detected 21 turns across three labels. It produced 15 signs in five parts, plus a separate THEY reference to the computers. The table uses the new transcription's timing.

| Clip time in seconds | Candidate signing |
|---|---|
| 59.28–60.30 | MY HUSBAND HOME |
| 60.82–61.32 | WE PLAY |
| 61.32–62.12 | WE FOOD BRING |
| 64.50–65.84 | WE ALL MY HOME MEET |
| 66.18–66.58 | WE LEAVE |

The avatar held its pose over the unsupported duration and school drop-off. The final “we go” had a zero-length speech interval, so its motion was skipped. All four animated WE gestures aimed toward the mahjong group, with a measured direction error of about 0.05 radians. The two samples of the THEY sweep were within 0.06 radians of the computer target. The 1,245-frame VRM check found finite rotations throughout. Peak wrist and finger changes were 29.0° on FOOD and 46.7° on MY per exported frame. The video clock compresses some signs to about 0.2 seconds. Quarter-speed playback is available for inspection. These checks cover geometry and timing. Fluent ISL review is still needed for meaning, pacing, and handshape.

Run `node frontend/tools/reviewSigningSpace.mjs --real --job=panel-components` against the local worker output to repeat the timing and pointing checks. [Panel preview](http://127.0.0.1:5183/process?job=panel-components)

## Where a learned model would help

A learned model could expand the set of discourse relations, resolve a wider variety of references and distinguish narration from dialogue. Evaluate it against the local baseline on complete recordings before connecting it to rendering. Use examples where changing “because” to “but,” adding “not,” or swapping speakers changes the intended meaning. A fluent ISL reviewer should judge meaning, reference, role shift and clarity for each example.

The iSign benchmark provides ISL–English phrase and sentence data and text-to-pose baselines. Its paper describes single-signer source videos and discusses alignment limits, so use a separate reviewed set for multi-speaker dialogue. [iSign research paper](https://aclanthology.org/2024.findings-acl.643/)

Once the plan expresses the intended meaning and timing, it can drive synchronized signing beside the source video. Exporting a single video with a signing inset is a later rendering step. The current link is the interactive timeline and existing optional playback. [WFD and WASLI statement on signing avatars](https://wfdeaf.org/wp-content/uploads/2017/02/WFD-and-WASLI-Statement-on-Avatar-FINAL-14032018-Updated-14042018-1.pdf)
