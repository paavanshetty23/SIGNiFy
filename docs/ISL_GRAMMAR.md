# ISL clause planning: research and implementation

This is a bounded, unreviewed research profile. It is not general English-to-ISL
translation, and its gloss strings are not substitutes for a signed language.
Research consulted November 29, 2026. No accuracy percentage is claimed.

## Evidence and scope

[Aboh, Pfau and Zeshan (2005), *When a Wh-word is not a Wh-word*, sections 3–4](https://api.pageplace.de/preview/DT0400.9783110186192_A21912582/preview-9783110186192_A21912582.pdf)
describes predicate-final clauses, zero copulas, discourse-sensitive argument
order, final functional particles, general interrogatives and their possible
associates. Its content-question pattern uses raised brows and a backward head
position, unlike the ASL pattern discussed in the same paper. Argument order
is not simply an invariant permutation of English words.

[Zeshan (ed., 2006), *Interrogative and Negative Constructions in Sign Languages*](https://hmk.am/wp-content/uploads/2022/12/453832.pdf),
especially the IPSL material and printed pp. 339–344, describes clause-scoped
question signals and contrasts polar and content questions. The Karachi sample
uses eye widening, gaze and forward head position for polar questions; brow
raise is optional. That sample is not a universal prescription for Indian
regional varieties. The implementation's polar cue is an explicitly
experimental profile requiring regional signer review. Negative and question
constructions also differ across these descriptions; no universal stacking rule
is asserted.

The engineering choices below are our restricted implementation of selected
patterns, not rules certified by those authors or by ISLRTC.

## Implemented behavior

- Parse a small explicit English clause grammar into subject, object/destination,
  predicate, temporal frame, question type, polarity, tense and aspect. Preserve
  source token IDs, character spans, original forms and segment times.
- For simple supported clauses, order the predicate after its arguments. Plan
  explicit temporal frames first. Do not infer a topic, omit a participant, or
  create a spatial locus without evidence.
- For adjective predicates, represent the English copula in an audited omission
  record. Never treat negators, modals, tense or aspect as generic stopwords.
- Plan neutral `NEG` and general interrogative `G-WH` as grammatical lexemes,
  not automatic aliases for dictionary `NO` and `WHAT`. FACE/PLACE/TIME
  associates retain specific question intent where applicable. Missing assets
  withhold animation. Negative content questions require construction review.
- Bake clause-wide candidate face/head cues separately from sentiment. Scope
  resets at the following clause. Preserve sentence boundaries.
- Crop internal dictionary entry/exit rests and explicitly blend active poses
  within a clause. This mechanical coarticulation still needs human review.
- Reordered signs receive monotonic estimated output intervals within the
  original clause window. Original token times remain provenance. Exact spoken
  word synchronization is not possible after changing constituent order.

The supported English templates are a pronoun/simple noun subject plus a
listed present verb and simple object/place, or a subject plus copula and a
listed adjective; basic inverted questions and explicit temporal adjuncts are
recognized. These are finite templates, not a dependency parser. Clauses may
cross STT segment boundaries; punctuation separates clauses.

Examples:

| Input | Candidate plan | Animation |
| --- | --- | --- |
| You go home. | YOU HOME GO | Available, unreviewed |
| Are you happy? | YOU HAPPY + polar scope | Available, experimental regional cue |
| Today you eat food. | TODAY YOU FOOD EAT | Available, unreviewed |
| Tomorrow you drink water. | TOMORROW YOU WATER DRINK | Available, unreviewed |
| You are not happy. | YOU HAPPY NEG | Requires grammatical NEG motion |
| Where do you go? | YOU GO PLACE G-WH | Requires PLACE and G-WH resources |
| You are going home. | YOU HOME GO; progressive retained | Requires aspect realization |

Modal force, ambiguous tense, complex NPs, article/reference context, third-person
loci, verb agreement, classifiers, role shift, coordination, embedded clauses,
unresolved text and polite/imperative force block sentence animation. Unrecognized
material is reported rather than silently dropped. Any blocked clause withholds
the whole sentence sequence; there is no partial positive-looking translation.

## Interfaces and verification

`POST /api/plan-isl` accepts `{ "text": "You go home.", "mode": "grammar" }` and
requires neither Groq nor Blender. `POST /api/preview-text` defaults to grammar
mode. Text/video jobs return `render_status: plan_only` with the plan when
resources are missing. Uploaded transcripts remain downloadable.

`mode: vocabulary` explicitly retains the former input-order isolated-sign
review. It is not a sentence translator. Library exposes both modes and shows
roles, missing resources, omissions, cues and research links.

Run the Python regressions and frontend checks documented in README. Run
`blender --background --python-exit-code 1 --python tools/review_isl_grammar.py`
for a real seven-unit, three-clause export. Artifacts live in ignored
`data/grammar-review/`. The checks cover ordering, active-pose bridges, scoped
eye cues, absence of cue leakage, arm rotation continuity and GLB integrity.
These checks do not establish language quality.

Next linguistic work: choose a target regional profile with fluent ISL signers,
review sentence-level examples, source/author grammatical lexemes independently,
and add contrastive tests for argument roles, question intent, negation, reference,
aspect and discourse. Approve constructions and motions separately.
