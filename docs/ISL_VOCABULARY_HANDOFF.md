# SIGNiFy vocabulary work for the next agent

SIGNiFy turns video speech into a timed Indian Sign Language plan. The backend transcribes, detects speakers, and resolves references such as WE and THEY to signing-space locations. The grammar planner describes the utterance and checks whether its meanings can be animated. Blender builds the motion and the frontend retargets it to the female VRM. A dictionary candidate can be useful in the library before its use in a particular sentence is reviewed.

Start with [the grammar profile](ISL_GRAMMAR.md), [the motion workflow](DICTIONARY_COVERAGE.md), and [the panel report](SPEECH_TO_ISL.md#structured-analysis-of-the-panel-utterances).

## Assignment 1 · Everyday signs needed by the panel

- Add HUSBAND, MY, CHILDREN, MEET and LEAVE. RKMVERI's public FDMSE dictionary lists each. For LEAVE, use the sense of departing from a place. For MY, test the possessor when the diarized speaker changes.
- Add ALL and AFTERNOON. Ask a fluent ISL signer how to express the duration “all afternoon” in this sentence and whether the isolated forms need to change. Preserve the duration in the grammar plan.
- Research CARRY AROUND and IN OUR POCKETS together. Use the FDMSE CARRY entry as a comparison and seek an example with the object location and habitual movement. For CREATE, match “cause a result” in the panel dialogue.

## Assignment 2 · Multiword meanings and introductions

- For DROP OFF, compare the school scene with the GloSL transport examples `cvTfabl43YY--47` (volunteers taking people to and from a programme) and `_wXUQzJjw2Q--17` (people dropped at a bus terminus). Identify the segment that expresses taking a person to a location and leaving them there. Confirm the school version with a fluent ISL signer before binding a reusable compound.
- For DISCONNECT FROM REALITY, source a signed paraphrase about losing touch with the real world through device use. Record the whole clause so a reviewer can check the intended cause and effect. A source labeled “disconnect” needs a sense check before use. For BRING, compare the existing university candidate with GloSL's “bring food” example `4ydVe4_01fY--18` before approving its use in this utterance. [GloSL annotations](https://huggingface.co/datasets/pedroodb/glosl-isl/blob/main/annotations.csv)
- Build a separate introductory dialogue from the ISLRTC introductions lesson. Prioritize NAME, FROM, LIVE, STUDY and the source's short name and hometown constructions. Reuse NAME if its existing candidate matches. Test two speakers introducing themselves and a third person being introduced. [ISLRTC lesson](https://www.youtube.com/watch?v=VklFKWhOIrY) · [ISLRTC dialogue](https://www.youtube.com/watch?v=xNSccED34Tc)

## What to deliver

1. Record the publisher, exact URL, sense, regional information if available, active time range, and review status in `models/signs/isl_reference_library.json`. Keep source files local under `data/isl_references`. For an isolated sign with a source clip, extract and rebuild estimates using `tools/track_isl_references.py` and `tools/build_reference_tracks.py`. Use an ISL sentence recording to check the composition of multiword meanings.
2. Author the rig motion in `models/signs/reference_signs.py` and set its active range in `models/animation/clause_motion.py`. Compare both avatar views with what the source shows. Record handshape, orientation, contact, repetitions and any depth you estimated from a single view. After export, test an isolated sign and a sentence in which it joins another motion.
3. Add the verified sense to the relevant grammar rule and include one example where the same English spelling has a different meaning. Keep any unresolved sign or clause visible in the planner. Mark motion candidates as pending signer review until a fluent signer has checked the result.
4. Rerun `data/speaker-review/group-conversation.mp4` with `tools/review_speaker_video.py --render`, supplying the local Whisper model directory and a new job ID. Use the audio alone. Check that THEY at 35.24 s points to the computers and WE at 61.32 s points to the mahjong group. Once both whole clauses have motion coverage, check playback and backward seeks for the complete sentences and confirm that the face and head cues release before the comment and main action.
