# News Dictionary Validation Report

Date: 2026-05-11

## Scope
This report documents safe dictionary expansion and animation pipeline updates for news-video usage in SIGNiFy.

## Baseline GLB inspected
- `models/output/paragraph_recap_news_pack.glb` (latest generated baseline in workspace)
- Rig/animation contract used for compatibility:
  - Single skin with full arm+finger hierarchy
  - Armature action + body/shape-key action export layout
  - Existing bone naming preserved (no rig-breaking changes)

## Trusted source policy
Only trusted references are listed for verification workflows. If a term/sign mapping was not confidently verifiable for this repository's motion data, it was marked unresolved.

### ASL trusted references
- https://www.gallaudet.edu/asl-connect/asl-for-free/
- https://www.handspeak.com/
- https://asl-lex.org/

### BSL trusted references
- https://bslsignbank.ucl.ac.uk/
- https://www.signbsl.com/
- https://www.signature.org.uk/

### ISL trusted references
- https://www.islrtc.nic.in/
- A Dictionary of Indian Sign Language (Vasishta et al.)
- Validated Deaf educator video references

## Dictionary structure updates
- Added language-specific conservative alias expansion for:
  - `models/signs/asl_signs.py`
  - `models/signs/bsl_signs.py`
- Kept ISL language-specific expansion and added explicit ISL unresolved review list:
  - `models/signs/isl_signs.py`
- Maintained strict language isolation: no ASL/BSL/ISL alias cross-mixing.

## Entry metadata model
The sign entry model in `models/signs/sign_library.py` now supports:
- canonical lemma (`lemma`)
- domain/category tags (`domain`, `category`)
- confidence (`confidence`)
- language-scoped aliases (`aliases_by_language`)
- non-manual marker notes (`non_manual_markers`)
- review status/notes (`review_status`, `notes`)

## Unresolved review lists (do not auto-map)
### ASL unresolved examples
- parliament (politics)
- inflation (economy)
- hurricane (weather)
- vaccination (health)
- cyberattack (technology)

### BSL unresolved examples
- prime minister (politics)
- inflation (economy)
- heatwave (weather)
- pandemic (health)
- cybersecurity (technology)

### ISL unresolved examples
- inflation (economy)
- monsoon alert (weather)
- vaccination drive (health)
- cyber crime (technology/crime)
- evacuation order (public safety)

## Sentiment-to-expression updates
The sentiment map includes and supports subtle non-manual states:
- neutral
- positive
- negative
- urgent
- serious
- emphasis

Key file:
- `models/config/sentiment_config.py`

## GLB animation pipeline improvements
### Motion quality
- Increased interpolation density for smoother transitions.
- Added subtle sentiment-driven posture offsets (spine/head/neck) in animator.
- Added label-aware tempo multipliers for urgent/serious/emphasis while preserving readability.

Key file:
- `models/animation/animator.py`

### Material realism
- Enhanced skin and clothing materials with subtle procedural bump and roughness variation.
- Added Blender-version-safe socket assignment guards.
- Kept topology/rig/export format unchanged.

Key file:
- `models/character/build_character.py`

## Final dictionary size summary
Measured from current code:
- ASL: 25 canonical signs, 147 unique vocabulary items (canonical + aliases)
- BSL: 25 canonical signs, 149 unique vocabulary items (canonical + aliases)
- ISL: 66 canonical signs, 471 unique vocabulary items (canonical + aliases)
- Total: 116 canonical signs, 767 unique vocabulary items

## Validation notes
- No fabricated sign motions were added.
- No cross-language sign mapping was introduced.
- Uncertain domain terms were explicitly placed in unresolved review lists.
