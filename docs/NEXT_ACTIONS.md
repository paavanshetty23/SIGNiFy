# SIGNiFy review and demo checklist

The next milestone is a reviewed set of isolated signs and two short sentence examples for the college demo. HELLO, PLEASE and FOOD have front and side engineering checks. GOODBYE, WATER, SORRY and YES have fresh motion exports. These candidates await fluent signer review.

## 1. Review the priority signs

Use the Library in **Isolated vocabulary review** mode. Build one sign at a time, load its original reference, and compare the preparation, main movement and release. Set **Emotional tone** to **From animation** and turn off **Natural blinking** for the first pass so optional presentation effects are out of the comparison. Scrub contact frames and rotate the avatar to inspect depth.

| Order | Sign | What to compare |
| --- | --- | --- |
| 1 | HELLO | Check whether the flat hand reaches the forehead at the same point as the reference before moving outward. Check from the side for gaps or clipping. |
| 2 | PLEASE | Check that the fingers gather near the nose and change shape during the outward movement. Compare with THANK YOU to see whether the two remain distinct. |
| 3 | WATER | Check that four fingers curl, the thumb stays extended toward the face, and the height and path match the selected reference variant. |
| 4 | FOOD | Check gathered fingertips, the approach to the mouth and the repeated movement. Scrub both the approach and the release. |
| 5 | SORRY | Check both hands at the ears and through the transition to palms together. Watch for sudden elbow or finger rotation. |
| 6 | YES | Check that the fist stays closed through the wrist nod and that the head and wrist timing match the reference. |
| 7 | GOODBYE | Check the change in direction of the open-hand wave and its timing beside the face. Watch for abrupt wrist turns or rigid fingers. |

For each pass, record the sign and reference variant, preview job ID, source and preview timestamps, observed difference, and the proposed correction. Repeat with the rebuilt preview after each fix. Have a fluent ISL signer record whether the sign is recognizable and appropriate for the selected variant before treating it as reviewed. Apply the same process to any of the remaining 13 signs planned for the demo.

**HELLO engineering review.** The front-facing ISLRTC clip shows the approach to the right temple around 1.00–1.08 s and then the outward release. The old VRM pose put the index fingertip about 28 mm from the calibrated target at mid-hold. The correction adjusts the palm angle and brings the fingertip to a head-relative temple target with a small surface clearance. The rebuilt VRM preview was checked from the front and signing side at 1.14 s (job `3707ea89-afe2-4b38-be54-743c6906f647`). The full-scene geometry check now measures less than 1 mm to the target during sampled hold frames and confirms that the hand moves away on release. The source offers a front view, so the avatar side check used its mesh and calibrated target for depth.

**PLEASE engineering review.** The source shows gathered fingertips around nose level from about 1.03–1.35 s. The hand lowers while retaining the gather. THANK YOU uses a flatter hand near the mouth and chin. The female VRM nose correction was checked at 1.29 s from the front and signing side (job `3b43cef9-f64b-4fed-8dcc-8006b733a9a0`) and compared with the THANK YOU preview at 0.91 s (job `0993b231-c8ef-402c-9caf-2f324f6aa7c6`). The full-scene geometry check measures about 0.6 mm of front-plane alignment error (previously 17 mm) and about 4 mm of estimated clearance from the sampled nose depth. The fingertip cluster stays about 25–26 mm wide through the lowering stroke. THANK YOU measures about 64 mm at its comparison pose.

**FOOD engineering review.** The ISLRTC reference keeps the gathered hand near the lips from roughly 0.72 to 1.80 s. The female VRM now aligns the gathered fingertips to lip height while retaining both retreats and returns. The fresh preview (job `c94e464d-fff4-4a99-81b8-58ca004675e1`) was checked from the front and side around 1.23 and 1.70 s. The geometry check measured 3.3 and 3.1 mm of closest-cap clearance at the two returns, with retreats to about 19 and 21 mm. These are estimates against a calibrated lip surface.

**Other motion updates.** GOODBYE now has four compact wrist-driven waves. WATER turns the curled fingers toward the viewer while retaining the extended thumb. SORRY adds a forward clearance pose before lowering the hands from the ears into palms together. YES stages fist closure and wrist rotation through the raise, two nods and lowering. Both exported and passed isolated VRM motion checks.

The [dictionary coverage audit](DICTIONARY_COVERAGE.md) tracks which new terms need motion assets and which sentence constructions they block.

## 2. Review sentence meaning and flow

- [ ] Build **You go home.** and **Are you happy?** in sentence mode. Ask the reviewer to report the meaning they see, then compare it with the intended input.
- [ ] Check for smooth transitions between signs and confirm that the question’s facial and head cues begin and end with the intended clause. Repeat with two consecutive clauses to catch cue carryover.
- [ ] Test **Where do you go?** and **You are not happy.** with the current asset set. Confirm that the workbench identifies the missing grammatical motions and shows the plan without an animation.
- [ ] After motion fixes, run the frontend avatar tests and the existing geometry and sentence export checks. See the [avatar verification instructions](AVATAR_RESEARCH.md) and [grammar verification instructions](ISL_GRAMMAR.md).

## 3. Verify the audio path and prepare the demo

- [ ] Continue text and avatar review while the Groq key is pending. Once the key is configured locally, use a short recording of a supported sentence and verify the transcript, plan and avatar playback from the upload screen.
- [ ] Test one recording outside the supported grammar. Confirm that the transcript remains available and that the app explains why it could only produce a plan.
- [ ] Save the reviewed sign and sentence examples for the demo. Include one plan-only example to show how the app handles missing coverage, and record which examples received signer review.
