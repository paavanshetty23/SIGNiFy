# Signify 🎥✨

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

# Part - 2

# Sign Language Avatar System

## Project Overview

This project converts spoken English from YouTube videos into animated sign language using AI models and a 3D VRM avatar in Unity.

The system extracts audio from YouTube videos, converts speech into text, generates semantic gloss using an LLM, creates motion animations using QuickMagic AI, and finally plays those animations on a humanoid VRM avatar inside Unity.

The objective is to provide accessible sign language communication using AI-driven animation generation.

---

# Complete Pipeline

YouTube URL
↓
Audio Download
↓
Audio Conversion (.wav)
↓
Whisper Speech-to-Text
↓
English Transcript
↓
Semantic Gloss Generation (Groq AI LLM)
↓
Gloss Normalization
↓
QuickMagic AI Motion Generation
↓
FBX Export
↓
Unity Animation Import
↓
Animator Controller Playback
↓
VRM Avatar Animation

Output:

3D avatar performs sign language animation.

---

# System Architecture

Frontend:

- Unity 6.3 LTS
- VRM Avatar
- Animator Controller
- Animation Rigging Package
- UniGLTF

Backend:

- Flask Server
- Python

AI Models:

Speech Recognition:

- Whisper AI

Semantic Gloss Translation:

- Groq AI
- Model:
  llama-3.1-8b-instant

Motion Generation:

- QuickMagic AI

---

# Folder Structure

Assets/

Avatar_ai/

- VRM Avatar
- Materials
- Meshes
- BlendShapes
- Avatar Configuration

Animations/

- Generated Animation Clips (.anim)

FBX/

- Imported QuickMagic FBX Files

Controllers/

- SignController.controller

Scripts/

- GlossAnimationPlayer.cs
- MotionPlayer.cs
- JsonHelper.cs

StreamingAssets/

- JSON Landmark Motion Files

Scenes/

- MainScene.unity

Backend/

- server.py

---

# Installation

## Python Dependencies

Install:

```bash
pip install flask
pip install whisper
pip install torch
pip install transformers
pip install yt-dlp
pip install moviepy
pip install numpy
pip install pandas
pip install groq
```

---

# Unity Requirements

Unity Version:

```
Unity 6.3 LTS
```

Required Packages:

- VRM Package
- UniGLTF
- Animation Rigging
- Newtonsoft JSON

Install Animation Rigging:

Window
→ Package Manager

Search:

```
Animation Rigging
```

Install package.

---

# Backend Pipeline

## Step 1: YouTube Audio Extraction

Input:

```
YouTube URL
```

Example:

```
https://youtu.be/wrpmqMz-m4w?si=1ERZDRrannO9q0A2
```

Process:

1. Download audio
2. Convert audio into WAV
3. Prepare for speech recognition

Libraries:

- yt-dlp
- moviepy

Output:

```
audio.wav
```

---

## Step 2: Speech To Text

Model:

```
Whisper AI
```

Purpose:

Convert speech into English transcript.

Example:

Input Audio:

```
Can you help me today?
```

Output:

```
can you help me today
```

---

# Step 3: Semantic Gloss Generation

LLM Provider:

```
Groq AI
```

Model:

```
llama-3.1-8b-instant
```

Purpose:

Convert English transcript into sign-language-friendly gloss.

Prompt Objectives:

- Remove filler words
- Preserve semantic meaning
- Simplify spoken grammar
- Convert English sentence structure into sign-friendly structure

Example:

English:

```
Can you help me today?
```

Gloss:

```
help me today
```

Example:

English:

```
I am going to school tomorrow
```

Gloss:

```
tomorrow school go
```

Example:

English:

```
She carefully reads a book every morning
```

Gloss:

```
she careful read book morning
```

---

# Step 4: Gloss Normalization

Purpose:

Map unavailable glosses to existing animations.

Example:

```python
def resolve_gloss(word):

    word = word.lower().strip()

    replacements = {

        "maths":"math",

        "analytic":"analyze",

        "creativity":"creative",

        "mornings":"morning",

        "vice":"vice_versa",

        "versa":"SKIP",

        "one":"single"

    }

    if word in replacements:
        return replacements[word]

    return word
```

Purpose:

- Case insensitive matching
- Gloss normalization
- Handle unavailable animations
- Merge same-sign words

Example:

```
one
↓
single
```

Example:

```
Maths
↓
math
```

---

# Step 5: Motion Generation

Tool:

```
QuickMagic AI
```

Process:

1. Generate gloss animation
2. Export FBX
3. Download FBX

Output:

```
.glb / .fbx motion files
```

---

# Step 6: Unity Import

Import FBX into:

```
Assets/FBX/
```

FBX Settings:

Rig:

```
Animation Type:
Humanoid
```

Animation:

```
Import Animation ✓
```

Warnings:

Example:

```
translation animation discarded
```

Safe to ignore.

---

# Animator Controller Setup

Create:

```
SignController
```

Create States:

```
idle
a
book
care
habit
love
single
wake
...
```

Drag .anim files into Animator.

Assign:

Avatar

↓

Animator

↓

Controller

↓

```
SignController
```

---

# GlossAnimationPlayer.cs

Purpose:

- Fetch gloss timeline from Flask backend
- Check animation availability
- Play matching animation

Features:

- Case insensitive playback
- Missing animation warnings
- Transition blending

Parameters:

Transition Time:

```
0.18
```

Speed Multiplier:

```
1
```

---

# Animation Rigging

Purpose:

Prevent:

- Hand entering torso
- Hand entering skirt
- Robotic arm movement

Setup:

Install:

```
Animation Rigging
```

Add:

```
Rig Builder
```

Create:

```
Rig
```

Create:

```
LeftArmIK
RightArmIK
```

Component:

```
Two Bone IK Constraint
```

LeftArmIK:

Root:

```
J_Bip_L_UpperArm
```

Mid:

```
J_Bip_L_LowerArm
```

Tip:

```
J_Bip_L_Hand
```

Target:

```
LeftHandTarget
```

Hint:

```
LeftElbowHint
```

RightArmIK:

Root:

```
J_Bip_R_UpperArm
```

Mid:

```
J_Bip_R_LowerArm
```

Tip:

```
J_Bip_R_Hand
```

Target:

```
RightHandTarget
```

Hint:

```
RightElbowHint
```

Target Positions:

LeftHandTarget:

```
X=-0.45
Y=1.2
Z=0.25
```

RightHandTarget:

```
X=0.45
Y=1.2
Z=0.25
```

LeftElbowHint:

```
X=-0.25
Y=1.15
Z=-0.15
```

RightElbowHint:

```
X=0.25
Y=1.15
Z=-0.15
```

IK Weight:

```
0.25
```

Purpose:

Maintain natural signing while reducing clipping.

---

# Avatar Adjustments

Problem:

Skin and shirt colors similar.

Solution:

Modify material colors inside Unity.

Body:

```
N00_000_00_Body_00_SKIN
```

Clothes:

```
N00_002_03_Tops_01_CLOTH
```

Adjust colors for visual clarity.

---

# Common Issues

## Animation Missing

Console:

```
Animation missing: care
```

Fix:

Missing .anim state.

Add animation into Animator.

---

## Animator Controller Missing

Console:

```
Animator is not playing AnimatorController
```

Fix:

Assign:

```
SignController
```

Inside:

Animator → Controller

---

## Robotic Motion

Cause:

IK Weight too high.

Fix:

```
0.25
```

---

## Hand Through Body

Fix:

Animation Rigging

Two Bone IK Constraint

---

## GPU Crash

Example:

```
D3D11 swapchain device reset
```

Fix:

- Restart Unity
- Reduce heavy workload
- Save frequently

---

# Future Improvements

- Dynamic IK adjustment
- Better collision handling
- Facial expressions
- Real-time animation generation
- Better transition smoothing
- Continuous sign blending

---

# AI Models Used

Speech Recognition:

```
Whisper AI
```

Semantic Gloss:

```
Groq AI
llama-3.1-8b-instant
```

Motion Generation:

```
QuickMagic AI
```

Rendering:

```
Unity VRM
```

---

# Author

Project:

AI Sign Language Avatar System

Purpose:

Accessible communication using AI-powered sign language animation.
