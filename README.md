# Signify 🎥✨

**Try it in your browser: https://paavanshetty23.github.io/SIGNiFy/** ([how the website works and how to collect reviews](docs/WEBSITE.md))

See the [review and demo checklist](docs/NEXT_ACTIONS.md) for the next project milestone.
The [video-to-avatar guide](docs/VIDEO_TO_AVATAR.md) documents how to acquire an original source, author its motion, and validate new signs.
The [speech-to-ISL plan guide](docs/SPEECH_TO_ISL.md) documents clause timing, explanation links and the video review workflow.

## Female VRM preview and independent motion

Fresh previews now default to a locally bundled female VRM avatar with skinned,
articulated hands. Avatar style lets you compare it with the original procedural
model. The avatar and motion JSON are downloadable separately; the original GLB
remains a compatibility export. Existing jobs need a fresh preview to obtain a
motion profile. Both Library and video results support the new viewer.

The change includes rest-pose/palm mapping, arm reach, fingertip adjustments,
calibrated face anchors, deterministic motion filtering and independent facial
cues. Retargeted contact and ISL correctness remain unreviewed. Read
[avatar research, asset attribution, architecture and limitations](docs/AVATAR_RESEARCH.md).

The avatar revision passed 101 Python tests and 11 frontend motion/playback
tests, lint/build, and a 2,334-frame geometry review against the bundled VRM rig.

## Grammar-aware sentence candidates

The Library workbench now defaults to a bounded sentence-planning profile.
Try **You go home.** or **Are you happy?** and select **Analyze sentence plan**.
It shows semantic roles, a candidate gloss order, clause-scoped face/head cues,
retained tense/aspect, missing resources and unresolved meaning before rendering.
Supported clauses use active-pose bridges rather than returning to rest after
every dictionary sign. Signer approval remains pending.

Video-to-avatar processing uses the same planner. Unavailable constructions
return a transcript and reviewable plan (`render_status: plan_only`), rather
than a misleading partial sentence animation. **Isolated vocabulary review**
is a separate explicit mode. No Groq key is required for text planning.

Read [the grammar research, supported scope and verification instructions](docs/ISL_GRAMMAR.md).
This is not full ISL grammar: regional variation, spatial agreement, classifiers,
discourse and missing grammatical motions require further signer-led work.

## Current milestone: ISL vocabulary demonstration

Open `/library` for a no-key text-to-animation workbench. It contains 24
ISLRTC reference-based motion candidates: hello, goodbye, thank you,
please, sorry, yes, no, help, water, food, good, bad, happy, sad, friend, home,
come, go, you, what. Each sign has an exact original
video link, selected variant, publisher check, full reference window,
sampled-frame observations, research-file fingerprint, and review status.
Original videos load only when requested. Candidate previews have play,
pause, seeking, unsupported-word display, and GLB download controls.

The animations **require review by an ISL signer**. Full source clips have been analyzed with MediaPipe Holistic. Wrist trajectories,
palm orientations, and critical handshapes are authored to preserve contact.
Tracking contributes subtle head motion and noncritical finger bends; coverage
is not an accuracy score. Gathered fingertips are calibrated to the avatar's
finger lengths; complete hand orientations interpolate with quaternion slerp.
Depth, contacts and facial markers remain approximate. This is not measured
3D motion capture.
This prototype is not a grammatical ISL translator. No signer has approved
these animations, and source identity checks do not imply motion correctness.

The avatar is now an original stylized female bust with a shaped face,
shoulder-length hair, detailed eyes, a fitted blue blouse, rounded arms, and articulated
fingers with rounded tips and nails. Torso and sleeves form a continuous
garment mesh. The browser uses a clean studio backdrop and soft lighting.
All geometry is generated locally; no external avatar asset is required.
The avatar has visible, separately weighted finger segments. The new
reference candidates use baked wrist-target placement instead of relying
on the older assumed shoulder rotations. Vocabulary review uses these isolated motions and neutral holds for missing
words. Sentence mode uses the grammar planner described above and withholds
animation if any required construction or motion is missing.

Source provenance is tracked in `models/signs/isl_reference_library.json`.
Refined motion estimates and quality counts are in `models/signs/isl_reference_tracks.json`.
To reproduce them, use a separate Python 3.11 environment with
`requirements_reference_motion.txt`, run `tools/track_isl_references.py`, then
`tools/build_reference_tracks.py`. Raw landmarks stay under ignored `data/`.
The original ISLRTC clips used for research remain in ignored `data/isl_references/`;
they are not redistributed in this repository. Usage guidance and attribution
are recorded in the manifest; commercial clearance has not been obtained.
For local research, `python tools/fetch_isl_references.py` re-fetches the selected
videos using yt-dlp and records their SHA-256 fingerprints. The discovery
index is AI4Bharat's published dictionary index; original publisher identity
was checked separately against original YouTube metadata.
In vocabulary review, unsupported words are displayed while the avatar rests; the demo disables
approximate gesture synthesis and the old generic-handshape spelling fallback.

Video playback drives the avatar's animation clock, including pause and seek.
Grammar-mode output intervals are estimated within source clauses after reordering;
original token times remain provenance, not measured word alignment.
Long transcripts (over 1,200 characters) and invalid/missing segment times
skip rendering with an explanation. The transcript remains downloadable if
rendering fails. Failed speech API calls never substitute demo text.

### Run locally on Windows

Use Python 3.11 for the pinned backend dependencies, Node.js, Blender 4.5,
and ffmpeg. Copy `.env.example` to `.env`, set a real `GROQ_API_KEY`, and set
`BLENDER_PATH` / `FFMPEG_PATH` if the executables are not on PATH.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
# Optional local ffmpeg binary if ffmpeg is not on PATH:
.venv/Scripts/python.exe -m pip install imageio-ffmpeg
./tools/start_backend.ps1
```

In a second terminal:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1
```

Open http://127.0.0.1:5173/process and upload a short video (100 MB maximum).
Or open http://127.0.0.1:5173/library and enter text, without a Groq API key.
The local proxy defaults to port 8000; Docker uses its backend service name.
Use `./tools/start_backend.ps1 -Stub` only for fixed sample transcription.
Stub results carry a prominent demo-data label and do not describe the upload.
The helper detects the project-local portable Blender used during validation.

### Validation commands

```powershell
.venv/Scripts/python.exe -m unittest discover -s models/pipeline -p 'test_*.py'
.venv/Scripts/python.exe -m unittest discover -s backend/tests -v
node --test frontend/src/animationTiming.test.mjs
# Inspect a generated GLB and confirm neutral holds for unsupported words:
.venv/Scripts/python.exe tools/validate_demo_export.py data/<job-id>.glb
cd frontend
npm.cmd run lint
npm.cmd run build
```

The November 29, 2026 validation used Python 3.14 with an isolated local install
of scikit-learn because Python 3.11 was unavailable on that machine. This does
not validate installing the older pinned requirements on Python 3.14.
Actual ffmpeg extraction, Blender 4.5.1 GLB export, and browser loading/playback
were exercised using a synthetic video and explicitly labelled stub transcript.
The latest grammar revision passed 98 Python regression tests, four playback
timing tests, lint, and the production frontend build. Its real Blender clause
export and live browser planning, blocked-resource feedback, playback and seeking
were also checked. The sample GLB
contained nine timed units and passed 36 arm/hand/finger track checks for its
unsupported word. Video streaming supports HTTP byte ranges for browser seeking.
The contact-calibrated revision validates all twenty candidates with
	ools/review_reference_motion.py inside Blender. It produces a GLB, timing
sidecar, evaluated fingertip coordinates, per-frame arm-rotation measurements,
and diagnostic images under ignored data/motion-review/. Run the GLB validator
against data/motion-review/review.glb afterward. The rotation and contact
measurements check avatar mechanics; they do not establish ISL accuracy.
The latest mechanical checks keep gathered fingertip clusters within 0.025 m,
place the water thumb within 0.035 m of the avatar's mouth anchor, and reject
arm rotation steps of 35 degrees or more at 30 fps. These are rig tolerances,
not language-quality scores. A saved-scene re-export removes obsolete actions
so the browser cannot blend earlier candidate motions into the latest one.
The source durations are retained instead of compressing every sign into two
seconds. Exact authored contact and reversal keys survive track resampling.
Real Groq recognition and linguistic correctness still require a real recording,
credentials, and ISL signer review. Generated samples are under ignored `data/`.

> **Video transcription and key phrase extraction to support sign language translation and accessibility**

Signify is a web application that transcribes video content using GROQ Whisper Large V3 Turbo and extracts key phrases to help create sign language translations. Built with React, FastAPI, and Docker.

---

## 📋 Table of Contents

- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Prerequisites](#-prerequisites)
- [Quick Start](#-quick-start)
- [Usage](#-usage)
- [Project Structure](#-project-structure)
- [Configuration](#-configuration)
- [Development](#-development)
- [Troubleshooting](#-troubleshooting)
- [License](#-license)

---

## ✨ Features

- 📹 **Video Upload** - Support for MP4, AVI, MOV, WebM, MP3, WAV formats
- 🔗 **YouTube Integration** - Direct transcription from YouTube URLs
- 🎙️ **High-Quality Transcription** - Powered by GROQ Whisper Large V3 Turbo
- 🔑 **Key Phrase Extraction** - NLP-powered extraction using spaCy and TF-IDF
- 📊 **JSON Export** - Download full results in structured JSON format
- 🐳 **Docker-Ready** - One-command setup with Docker Compose
- 💫 **Modern UI** - Clean, professional interface with smooth animations

---

## 🛠️ Tech Stack

**Frontend:**
- React 18
- Vite 5
- Tailwind CSS 3.4
- Axios

**Backend:**
- Python 3.11
- FastAPI 0.109
- GROQ Whisper API
- spaCy NLP
- scikit-learn
- ffmpeg & yt-dlp

**Infrastructure:**
- Docker & Docker Compose
- nginx (production)

---

## 📦 Prerequisites

Before you begin, ensure you have the following installed:

- **Docker Desktop** ([Download](https://www.docker.com/products/docker-desktop))
- **Make** (Windows: comes with Git Bash or WSL)
- **GROQ API Key** (Get free key at [console.groq.com](https://console.groq.com))

> **Note:** Docker will handle all other dependencies automatically.

---

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd signify
```

### 2. Setup Environment

```bash
make setup
```

This creates a `.env` file. Open it and add your GROQ API key:

```bash
notepad .env
```

Update the following line:
```env
GROQ_API_KEY=your_actual_groq_api_key_here
```

> **Don't have a GROQ API key?** Set `STUB_MODE=true` in `.env` to test without real transcription.

### 3. Start the Application

```bash
make dev-bg
```

This will:
- Build Docker containers
- Start backend on http://localhost:8000
- Start frontend on http://localhost:5173
- Run in background mode

### 4. Open in Browser

Navigate to **http://localhost:5173** and start transcribing! 🎉

---

## 💡 Usage

### Upload a Video

1. Click **"Upload Video"** button
2. Select your video/audio file
3. Click **"Process Video"**
4. Wait for transcription (progress shown in real-time)
5. View transcript and key phrases
6. Download JSON results

### Use YouTube URL

1. Click **"YouTube URL"** button
2. Paste a public YouTube video URL
3. Click **"Process Video"**
4. Results appear after processing

### Example Result

```json
{
  "job_id": "abc123",
  "transcript": "Full transcribed text...",
  "key_units": [
    {"text": "important phrase", "importance": 0.95},
    {"text": "another key term", "importance": 0.87}
  ]
}
```

---

## 🧍 Run 3D Sign Model (Blender)

Use these commands from the project root to render sign-language GLB output.

### Windows PowerShell (Blender full path)

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" \
  --background \
  --python models/run_render.py -- \
  --text "the usa president Trump made a bold statement" \
  --language isl \
  --output models/output/sentence.glb \
  --format glb
```

### If `blender` is already in PATH

```powershell
blender --background --python models/run_render.py -- \
  --text "hello friend" \
  --language isl \
  --output models/output/test_hello.glb \
  --format glb
```

### Render from JSON input

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" \
  --background \
  --python models/run_render.py -- \
  --input backend/sample_output.json \
  --language isl \
  --output models/output/from_json.glb \
  --format glb
```

### List available signs in a language

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.0\blender.exe" \
  --background \
  --python models/run_render.py -- \
  --language isl \
  --list-signs
```

Generated files are written under `models/output/` unless another output path is provided.

---

## 📁 Project Structure

```
signify/
├── backend/              # FastAPI backend
│   ├── app/
│   │   ├── main.py      # App entry point
│   │   ├── routes.py    # API endpoints
│   │   ├── worker.py    # Video processing
│   │   ├── stt_service.py    # GROQ integration
│   │   ├── extract_service.py # NLP extraction
│   │   └── utils.py     # Helper functions
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/            # React frontend
│   ├── src/
│   │   ├── App.jsx     # Main component
│   │   ├── api.js      # API client
│   │   ├── index.css   # Styles
│   │   └── main.jsx    # Entry point
│   ├── Dockerfile
│   └── package.json
│
├── docker-compose.yml          # Production setup
├── docker-compose.dev.yml      # Development setup
├── Makefile                    # Easy commands
├── .env.example               # Environment template
└── README.md                  # You are here!
```

---

## ⚙️ Configuration

### Environment Variables

Create a `.env` file in the root directory:

```env
# GROQ API Configuration
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=whisper-large-v3-turbo

# Server Configuration
BACKEND_PORT=8000
FRONTEND_PORT=5173

# Optional: Enable stub mode for testing
STUB_MODE=false
```

### API Key Setup

1. Visit [console.groq.com](https://console.groq.com)
2. Sign up for a free account
3. Generate an API key
4. Add to `.env` file

---

## 🔧 Development

### Available Commands

```bash
# Setup
make setup           # Create .env file

# Running
make dev             # Start dev mode (foreground with logs)
make dev-bg          # Start dev mode (background)
make up              # Start production mode
make down            # Stop all containers

# Monitoring
make logs            # View all logs
make logs-backend    # View backend logs only
make logs-frontend   # View frontend logs only
make status          # Check container status

# Maintenance
make restart         # Restart containers
make build           # Rebuild containers
make rebuild         # Rebuild from scratch (no cache)
make clean           # Remove everything (containers, volumes, data)

# Debugging
make shell-backend   # Open backend container shell
make shell-frontend  # Open frontend container shell
```

### Development Workflow

```bash
# 1. Start development
make dev-bg

# 2. Make code changes (hot reload enabled)

# 3. View logs if needed
make logs

# 4. Restart if you change dependencies
make restart

# 5. Stop when done
make down
```

### Testing with Stub Mode

If you don't have a GROQ API key yet:

```bash
# In .env file
STUB_MODE=true
```

This will return mock transcription results for testing the UI.

---

## 🐛 Troubleshooting

### Port Already in Use

**Error:** `Port 5173 or 8000 already in use`

**Solution:**
```bash
make down
# Wait a few seconds
make dev-bg
```

### Docker Not Running

**Error:** `Cannot connect to Docker daemon`

**Solution:**
- Start Docker Desktop
- Wait for it to fully start (green icon in system tray)
- Try command again

### YouTube Download Fails

**Error:** `HTTP Error 403: Forbidden`

**Solution:**
```bash
# Update yt-dlp to latest version
docker-compose -f docker-compose.dev.yml exec backend pip install --upgrade yt-dlp
```

### spaCy Model Missing

**Warning:** `spaCy model 'en_core_web_sm' not found`

**Note:** This is expected. The app uses a fallback extraction method that works well.

### Container Won't Start

**Solution:**
```bash
# Remove everything and start fresh
make clean
make build
make dev-bg
```

### View Detailed Logs

```bash
# All logs
make logs

# Just backend
make logs-backend

# Just frontend
make logs-frontend
```

---

## 📚 Additional Documentation

- [TECHNICAL_DOCS.md](TECHNICAL_DOCS.md) - Detailed technical documentation
- [API Documentation](http://localhost:8000/docs) - Interactive API docs (when running)

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---

## 📄 License

This project is licensed under the MIT License.

---

## 🌟 Acknowledgments

- GROQ for the amazing Whisper API
- The open-source community for the tools and libraries

---

## 📞 Support

If you encounter any issues or have questions:

1. Check the [Troubleshooting](#-troubleshooting) section
2. Review [TECHNICAL_DOCS.md](TECHNICAL_DOCS.md)
3. Check existing GitHub issues
4. Create a new issue with details

---

**Made with ❤️ to support accessibility for the deaf and hard of hearing community**

Signify is an accessibility tool that helps make video content more accessible to the deaf and hard of hearing community. It transcribes videos using GROQ's Whisper Large V3 Turbo model and extracts key phrases optimized for sign language animation.

## Features

- 🎥 **Video Upload** - Upload local video files for processing
- 🔗 **YouTube Support** - Process videos directly from YouTube URLs
- 🎤 **Speech-to-Text** - Powered by GROQ Whisper Large V3 Turbo
- 🔑 **Key Phrase Extraction** - Automatically identifies important words/phrases for sign language
- 📊 **Real-time Progress** - Track processing status with live updates
- 📥 **JSON Export** - Download structured results for animation pipelines

## Quick Start

### Prerequisites

**Option 1: Docker (Recommended - Works on All Platforms)**
- Docker Desktop or Docker Engine
- Docker Compose

**Option 2: Local Development**
- Python 3.10 or higher
- Node.js 16 or higher
- ffmpeg (for audio processing)
- yt-dlp (for YouTube downloads)

### Setup with Docker (Recommended)

1. **Clone and setup:**
```bash
# Create .env file
make setup

# Edit .env and add your GROQ API key
nano .env  # or use your preferred editor
```

2. **Start in development mode** (with hot reload):
```bash
make dev
```

This will start:
- Backend: http://localhost:8000
- Frontend: http://localhost:5173
- API Docs: http://localhost:8000/docs

3. **Or start in production mode:**
```bash
make up
```

This will start:
- Application: http://localhost
- Backend API: http://localhost:8000

**Useful Docker commands:**
```bash
make logs      # View logs
make down      # Stop containers
make restart   # Restart containers
make clean     # Clean up everything
```

### Setup Without Docker (Local Development)

1. **Install system dependencies:**

**Linux/macOS:**
```bash
# Ubuntu/Debian
sudo apt-get install ffmpeg python3-pip nodejs npm

# macOS
brew install ffmpeg python@3.11 node
```

**Windows:**
```powershell
# Install ffmpeg
winget install Gyan.FFmpeg

# Install yt-dlp
pip install yt-dlp
```

2. **Setup project:**
```bash
make setup-local
```

3. **Configure environment variables:**

Edit `backend/.env` and add your GROQ API key:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_API_BASE_URL=https://api.groq.com/openai/v1
STORAGE_DIR=./data
HOST=0.0.0.0
PORT=8000
STUB_MODE=false
```

4. **Run the application:**

Open two terminal windows:

**Terminal 1 - Backend:**
```bash
make run-backend
```

**Terminal 2 - Frontend:**
```bash
make run-frontend
```

5. **Access the application:**

Open your browser to: http://localhost:5173

### Getting a GROQ API Key

To get a GROQ API key:
- Visit https://console.groq.com
- Sign up for a free account
- Generate an API key from the dashboard

## Usage

1. Choose your input method:
   - **Upload Video**: Select a local video file
   - **YouTube URL**: Paste a YouTube video link

2. Click "Process Video"

3. Wait for processing to complete (typically 30-60 seconds)

4. View results:
   - Full transcript
   - Top key phrases ranked by importance
   - Download JSON for animation pipeline

## API Endpoints

The backend provides these REST endpoints:

- `POST /api/process-video` - Submit a video for processing
- `GET /api/job-status/{job_id}` - Check processing status
- `GET /api/result/{job_id}` - Get final results
- `GET /api/download/{job_id}` - Download result JSON
- `GET /api/health` - Health check

## Project Structure

```
signify/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI application
│   │   ├── routes.py         # API endpoints
│   │   ├── worker.py         # Background processing
│   │   ├── stt_service.py    # GROQ Whisper integration
│   │   ├── extract_service.py # Key phrase extraction
│   │   └── utils.py          # Helper functions
│   ├── requirements.txt
│   └── .env.template
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # Main React component
│   │   ├── api.js           # API client
│   │   └── main.jsx         # Entry point
│   ├── package.json
│   └── vite.config.js
├── Makefile
└── README.md
```

## Output JSON Schema

```json
{
  "job_id": "uuid",
  "video_source": {
    "type": "upload|youtube",
    "original_name": "filename or url"
  },
  "language": "en",
  "transcript": "Full cleaned transcript...",
  "segments": [
    {
      "start": 0.0,
      "end": 3.2,
      "text": "Hello everyone"
    }
  ],
  "key_units": [
    {
      "text": "machine learning",
      "importance": 0.93,
      "type": "phrase"
    }
  ],
  "generated_at": "2026-01-28T12:00:00"
}
```

## Makefile Commands

**Docker Commands (Recommended):**
```bash
make setup       # Create .env file
make dev         # Start in development mode (hot reload)
make up          # Start in production mode
make down        # Stop all containers
make logs        # View container logs
make build       # Rebuild containers
make restart     # Restart containers
make clean       # Remove containers and data
```

**Local Development Commands:**
```bash
make setup-local    # Install dependencies locally
make run-backend    # Run backend locally
make run-frontend   # Run frontend locally
```

**Development Tools:**
```bash
make shell-backend   # Open shell in backend container
make shell-frontend  # Open shell in frontend container
```

## Testing Without API Key

Set `STUB_MODE=true` in `.env` to use mock transcription for testing:

```env
STUB_MODE=true
```

This will generate plausible mock transcripts without calling the GROQ API.

## Technology Stack

**Backend:**
- FastAPI - Modern Python web framework
- GROQ Whisper Large V3 Turbo - Speech-to-text
- spaCy - Natural language processing
- scikit-learn - TF-IDF ranking
- yt-dlp - YouTube download
- ffmpeg - Audio processing

**Frontend:**
- React 18 - UI framework
- Vite - Build tool
- Tailwind CSS - Styling
- Axios - HTTP client

## Troubleshooting

**ffmpeg not found:**
```bash
# Windows
winget install Gyan.FFmpeg

# Mac
brew install ffmpeg

# Linux
sudo apt-get install ffmpeg
```

**yt-dlp not found:**
```bash
pip install yt-dlp
```

**spaCy model error:**
```bash
python -m spacy download en_core_web_sm
```

**Port already in use:**
Edit `.env` to change ports:
```env
PORT=8001  # Backend
```

Edit `vite.config.js` for frontend port.

## Contributing

This is an MVP focused on accessibility. Contributions welcome!

## License

MIT License - See LICENSE file for details.

## Acknowledgments

- GROQ for providing fast Whisper inference
- The open-source community for excellent tools
- The deaf and hard of hearing community for inspiration

---

**Built with ❤️ to make content more accessible**
