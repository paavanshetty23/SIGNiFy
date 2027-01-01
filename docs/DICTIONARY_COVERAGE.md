# ISL dictionary coverage

SIGNiFy currently has 87 source-linked animation candidates, all pending fluent signer review. The sources include ISLRTC and RKMVERI's FDMSE dictionary. ISLRTC lists 10,000 terms across six categories, including regional variants, different signs for different senses of a word, and signed explanations where a direct sign is unavailable. Those distinctions need their own catalog entries and review decisions. [ISLRTC dictionary FAQ, Q18–23](https://islrtc.nic.in/faq/) · [RKMVERI dictionary](https://cs.rkmvu.ac.in/~isl/)

## Run a coverage audit

```powershell
python tools/audit_dictionary_coverage.py
python tools/audit_dictionary_coverage.py hello "thank you" school "wash hands" --index data/sources/ai4bharat-index.json
```

The script reports which terms the actual isolated vocabulary planner can render as a single unit. It also runs sentence probes against the grammar planner. The optional local discovery index adds literal title matches, comma-delimited labels and numbered variants. Keep the listed title, provider and URL when checking a match. The script runs offline and does not download media or register a motion. [AI4Bharat discovery index](https://github.com/AI4Bharat/sign-language.ai4bharat.org/blob/master/data/all_videos.json)

The local copy has 13,123 video rows, including 9,752 labeled ISLRTC. A video row may represent a variant, a duplicate or a signed explanation, so these counts cannot measure coverage of the official dictionary.

## First expansion batch

| Priority | Probe terms | Current state |
| --- | --- | --- |
| 1 | EAT, DRINK, TODAY, TOMORROW | Source-linked avatar candidates added. Individual and sentence export checks are documented in the [video-to-avatar guide](VIDEO_TO_AVATAR.md). |
| 2 | SCHOOL, TEACHER, DOCTOR, HOSPITAL | All four have source-linked candidates for selected variants. |
| 3 | WHERE, COLD, GRAVITY, COMPUTER, AFFIDAVIT, TRACTOR | Candidate source listings found. WHERE also needs an independent PLACE and G-WH grammar review. COLD requires sense disambiguation, while TRACTOR and GRAVITY have multiple candidate records. |

Five of the 14 original probe terms still lack an enabled animation. “You eat food,” “You drink water,” and “Today you go home” now have animation plans. WHERE still needs distinct PLACE and G-WH grammatical motion entries.

For each new entry, verify the publisher, selected sense or variant, and clip window. Add the source metadata, track and reconstruct the motion, then check isolated playback from the front and side. Record the signer decision per variant. Promote sentence constructions separately after testing their timing and meaning with the new motions.

## Additional vocabulary checks

The local reference video hashes matched the catalog entries for WANT, LIKE, SEE, GIVE, READ, BOOK, APPLE, BANANA, MOTHER, TEACHER, NOW and LOVE. All twelve planned as isolated signs, exported in Blender and stepped through every frame on the bundled female VRM rig with finite bone rotations. The one- and two-handed movement patterns agreed with the main active hands in the source notes. Relative motion and finger articulation still need signer review. SEE and LOVE were flagged in this pass. Their revised motions and retest are documented in the [video-to-avatar guide](VIDEO_TO_AVATAR.md).

HE, SHE, WE, THEY, WOMAN, MAN, GIRL, CHILD, TONIGHT, UNDERSTAND, STOP and KNOW now have isolated animation candidates.
