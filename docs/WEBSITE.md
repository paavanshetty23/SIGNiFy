# The public website

https://paavanshetty23.github.io/SIGNiFy/

The website is static files on GitHub Pages. It costs nothing, has no server to start, and does not go to sleep. Every push to `main` tests, rebuilds and publishes it (`.github/workflows/website.yml`).

**One-time setup:** repository **Settings > Pages > Source: GitHub Actions**.

## What works there

| | Website | Your computer |
| --- | --- | --- |
| Sign library, home page | yes | yes |
| Sentences and word by word | yes, in the visitor's browser | yes, with Blender |
| Review signs beside the source video | yes | yes |
| Upload a video | no, it needs the backend | yes |
| Download GLB | no | yes |

Sentences are made by the same Python planner and animator, running in the browser with Pyodide (`models/web_engine.py`, `models/export/direct_motion.py`). The first sentence downloads about 6 MB. On eight test inputs, converted signs matched the Blender output to within about 0.1 degree. Hand-built signs can differ slightly between key poses.

Source videos are not copied. They play from ISLRTC's YouTube channel, RKMVERI, or the public data.gov.in copy. If one is blocked, the avatar plays alone.

## Getting reviews back

Answers stay in the reviewer's browser until they press **Send with Gmail** or **Other email app**. That opens a filled-in email to the team address in `frontend/src/reviewMail.mjs`; the reviewer presses Send. Long reviews are downloaded as a file to attach.

Save the email text as a `.txt` file, or use the attached `.json` file, then run:

```powershell
.tools\motion-env\Scripts\python.exe tools\import_reviews.py signify-review-name.json
.tools\motion-env\Scripts\python.exe tools\import_reviews.py email.txt
```

"I am a fluent ISL signer" is what the reviewer says about themselves. Confirm it before calling a sign reviewed.

## Build it yourself

```powershell
cd frontend; npm ci; cd ..
.tools\motion-env\Scripts\python.exe tools\build_site.py --base /
npx --prefix frontend vite preview frontend
```
