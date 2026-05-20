# Signify - Quick Start Guide

This guide will help you get Signify up and running in under 5 minutes using Docker (works on Windows, Linux, and macOS).

## Prerequisites Check

**Option 1: Docker (Recommended)**
- [ ] Docker Desktop installed ([Windows/Mac](https://www.docker.com/products/docker-desktop) | [Linux](https://docs.docker.com/engine/install/))
- [ ] Docker Compose (included with Docker Desktop)

**Option 2: Local Development**
- [ ] Python 3.10+ (`python --version` or `python3 --version`)
- [ ] Node.js 16+ (`node --version`)
- [ ] ffmpeg installed
- [ ] Git (optional, for cloning)

### Installing Docker

**Windows/Mac:**
1. Download [Docker Desktop](https://www.docker.com/products/docker-desktop)
2. Install and restart computer
3. Start Docker Desktop
4. Verify: `docker --version`

**Linux (Ubuntu/Debian):**
```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo apt-get install docker-compose-plugin

# Verify
docker --version
docker compose version
```

## Quick Start with Docker (5 Minutes)

### 1. Navigate to Project Directory

```bash
cd signify
```

### 2. Create Environment File

```bash
make setup
```

This creates a `.env` file. Edit it and add your GROQ API key:

```bash
# Linux/Mac
nano .env

# Windows
notepad .env
```

Change this line:
```env
GROQ_API_KEY=your_groq_api_key_here
```

**Get your free GROQ API key:**
1. Visit https://console.groq.com
2. Sign up (it's free!)
3. Navigate to API Keys section
4. Create a new API key
5. Copy and paste into `.env`

**For testing without an API key:** Set `STUB_MODE=true` in `.env`

### 3. Start Signify

**Development mode** (with hot reload):
```bash
make dev
```

**Production mode:**
```bash
make up
```

### 4. Open in Browser

**Development mode:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

**Production mode:**
- Application: http://localhost
- Backend API: http://localhost:8000

### 5. Stop Signify

```bash
# Stop containers
make down

# Or stop and remove everything
make clean
```

## Quick Start Without Docker

If you prefer local development without Docker:

### 1. Install System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y ffmpeg python3-pip nodejs npm
pip3 install yt-dlp
```

**macOS:**
```bash
brew install ffmpeg python@3.11 node
pip3 install yt-dlp
```

**Windows:**
```powershell
winget install Gyan.FFmpeg
pip install yt-dlp
```

### 2. Setup Project

```bash
make setup-local
```

### 3. Configure API Key

Edit `backend/.env` and add your GROQ API key.

### 4. Run Application

**Terminal 1:**
```bash
make run-backend
```

**Terminal 2:**
```bash
make run-frontend
```

**Terminal 3 (alternative - run both):**
```bash
# Linux/Mac - use screen or tmux
screen -S backend
make run-backend
# Ctrl+A, D to detach

screen -S frontend
make run-frontend
```

### 5. Open Browser

Navigate to: http://localhost:5173

## Testing the Application

### Test with File Upload:
1. Select "Upload Video" mode
2. Choose a short video file (< 1 minute recommended for testing)
3. Click "Process Video"
4. Wait for processing (30-60 seconds)
5. View transcript and key phrases
6. Download JSON

### Test with YouTube:
1. Select "YouTube URL" mode
2. Paste a YouTube video URL (short videos work best)
3. Click "Process Video"
4. Wait for processing
5. View results

### Example YouTube URLs for Testing:
- Short tech talks
- Educational content
- News clips
- TED Talks

## Troubleshooting

### Docker Issues

**Docker not running:**
```bash
# Check if Docker is running
docker ps

# Start Docker Desktop (Windows/Mac)
# Or start Docker service (Linux)
sudo systemctl start docker
```

**Port already in use:**
```bash
# Check what's using the port
# Linux/Mac:
lsof -i :8000
lsof -i :5173

# Windows:
netstat -ano | findstr :8000

# Kill the process or change ports in docker-compose.yml
```

**Permission denied (Linux):**
```bash
# Add your user to docker group
sudo usermod -aG docker $USER
newgrp docker

# Or run with sudo
sudo make dev
```

**Containers won't start:**
```bash
# View logs
make logs

# Rebuild containers
make build

# Clean and restart
make clean
make dev
```

### Local Development Issues

**Backend won't start:**

**"Module not found" errors:**
```bash
cd backend
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

**"ffmpeg not found":**
```bash
# Linux
sudo apt-get install ffmpeg

# Mac
brew install ffmpeg

# Windows
winget install Gyan.FFmpeg
# Restart terminal
```

**"Port 8000 already in use":**
Edit `backend/.env`:
```env
PORT=8001
```

### Frontend Issues

**"npm command not found":**
Install Node.js from https://nodejs.org

**Dependencies missing:**
```bash
cd frontend
npm install
```

**Port 5173 in use:**
Edit `frontend/vite.config.js` and change the port.

### Processing Issues

**GROQ API errors:**
- Check your API key in `.env`
- Verify you have credits remaining at console.groq.com
- Try setting `STUB_MODE=true` for testing

**YouTube download fails:**
```bash
pip install -U yt-dlp

# Or in Docker:
docker-compose exec backend pip install -U yt-dlp
docker-compose restart backend
```

**spaCy model missing:**
```bash
python -m spacy download en_core_web_sm

# Or in Docker:
docker-compose exec backend python -m spacy download en_core_web_sm
docker-compose restart backend
```

## Next Steps

Once everything is running:

1. **Try uploading a test video** - Start with something short (30-60 seconds)
2. **Review the JSON output** - Check the structure for your animation pipeline
3. **Customize key phrase extraction** - Modify `backend/app/extract_service.py`
4. **Integrate with your sign language animation** - Use the JSON output

## API Documentation

Once backend is running, visit:
- API Docs: http://localhost:8000/docs
- Alternative Docs: http://localhost:8000/redoc

## Getting Help

- Check [README.md](README.md) for detailed documentation
- Review [TECHNICAL_DOCS.md](TECHNICAL_DOCS.md) for architecture details
- Check logs in terminal output
- Verify `.env` configuration

## Success Checklist

- [ ] Backend running on http://localhost:8000
- [ ] Frontend running on http://localhost:5173
- [ ] Can access the web interface
- [ ] Can upload or provide YouTube URL
- [ ] Processing completes successfully
- [ ] Can view transcript and key phrases
- [ ] Can download JSON result

---

**You're all set!** 🎉

Start uploading videos and making content more accessible!
