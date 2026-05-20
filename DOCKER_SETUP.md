# 🐳 Docker Setup Complete!

Signify now uses **Docker** for cross-platform compatibility (Windows, Linux, macOS).

## Quick Start

### 1. Create Environment File
```bash
make setup
```

Edit `.env` and add your GROQ API key:
```env
GROQ_API_KEY=your_api_key_here
```

### 2. Start Application

**Development Mode** (with hot reload):
```bash
make dev
```

**Production Mode**:
```bash
make up
```

### 3. Access Application

- **Development**: http://localhost:5173
- **Production**: http://localhost
- **API Docs**: http://localhost:8000/docs

### 4. Stop Application

```bash
make down
```

## What Changed

✅ **Removed Windows-specific .bat files**  
✅ **Added Docker and Docker Compose setup**  
✅ **Created Dockerfiles for backend and frontend**  
✅ **Updated Makefile with Docker commands**  
✅ **Cross-platform compatibility (Windows/Linux/macOS)**  

## Available Commands

```bash
make setup       # Create .env file
make dev         # Start in development mode
make up          # Start in production mode
make down        # Stop containers
make logs        # View logs
make build       # Rebuild containers
make clean       # Remove everything
make restart     # Restart containers
```

## Docker Files Created

- `docker-compose.yml` - Production configuration
- `docker-compose.dev.yml` - Development configuration
- `backend/Dockerfile` - Backend container image
- `frontend/Dockerfile` - Frontend container image with nginx
- `frontend/nginx.conf` - Nginx configuration
- `.env.example` - Environment template

## Documentation

- [QUICKSTART.md](QUICKSTART.md) - Quick setup guide
- [DOCKER_GUIDE.md](DOCKER_GUIDE.md) - Complete Docker reference
- [README.md](README.md) - Full documentation
- [DEPLOYMENT.md](DEPLOYMENT.md) - Production deployment

## Local Development (Without Docker)

If you prefer local development:

```bash
make setup-local     # Install dependencies
make run-backend     # Terminal 1
make run-frontend    # Terminal 2
```

---

**Your friends can now easily run Signify on Linux! 🎉**
