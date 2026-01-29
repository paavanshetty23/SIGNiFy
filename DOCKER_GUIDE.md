# Docker Cheat Sheet for Signify

Quick reference for Docker commands used in Signify.

## Getting Started

```bash
# Create .env file
make setup

# Start in development mode (recommended for development)
make dev

# Start in production mode
make up

# Stop containers
make down

# View logs
make logs
```

## Common Commands

### Starting & Stopping

```bash
# Development mode with hot reload
make dev
# or
docker-compose -f docker-compose.dev.yml up

# Production mode (detached)
make up
# or
docker-compose up -d

# Stop all containers
make down
# or
docker-compose down

# Stop and remove volumes
make clean
# or
docker-compose down -v
```

### Viewing Logs

```bash
# All logs (follow mode)
make logs
# or
docker-compose logs -f

# Backend logs only
docker-compose logs -f backend

# Frontend logs only
docker-compose logs -f frontend

# Last 100 lines
docker-compose logs --tail=100
```

### Rebuilding

```bash
# Rebuild all containers
make build
# or
docker-compose build

# Rebuild and start
docker-compose up --build

# Rebuild single service
docker-compose build backend
docker-compose build frontend
```

### Container Management

```bash
# List running containers
docker ps

# List all containers (including stopped)
docker ps -a

# Restart containers
make restart
# or
docker-compose restart

# Restart single service
docker-compose restart backend
```

### Accessing Containers

```bash
# Open bash shell in backend
make shell-backend
# or
docker-compose exec backend /bin/bash

# Open shell in frontend
make shell-frontend
# or
docker-compose exec frontend /bin/sh

# Run one-off command
docker-compose exec backend python --version
docker-compose exec frontend npm --version
```

### Debugging

```bash
# Check container status
docker-compose ps

# View resource usage
docker stats

# Inspect container
docker inspect signify-backend

# View container configuration
docker-compose config
```

## Development Workflow

### Typical Development Session

```bash
# 1. Start containers
make dev

# 2. View logs in another terminal
make logs

# 3. Make code changes (auto-reload will pick them up)

# 4. If you need to rebuild
make build
make dev

# 5. When done
make down
```

### Installing New Dependencies

**Backend (Python):**
```bash
# 1. Add package to backend/requirements.txt
echo "new-package==1.0.0" >> backend/requirements.txt

# 2. Rebuild backend
docker-compose build backend
docker-compose restart backend

# Or rebuild and restart in one go
docker-compose up -d --build backend
```

**Frontend (Node.js):**
```bash
# 1. Add package to frontend/package.json or run:
docker-compose exec frontend npm install new-package

# 2. Commit package.json changes

# 3. Rebuild for production
docker-compose build frontend
```

## Data Management

### Volumes

```bash
# List volumes
docker volume ls

# Inspect signify data volume
docker volume inspect signify_signify-data

# Remove unused volumes
docker volume prune

# Backup data volume
docker run --rm -v signify_signify-data:/data -v $(pwd):/backup \
  alpine tar czf /backup/signify-data-backup.tar.gz /data
```

### Cleaning Up

```bash
# Remove containers and volumes
make clean

# Remove all unused Docker resources
docker system prune

# Remove everything (be careful!)
docker system prune -a --volumes
```

## Troubleshooting

### Common Issues

**Port already in use:**
```bash
# Find process using port
lsof -i :8000  # Linux/Mac
netstat -ano | findstr :8000  # Windows

# Or change port in docker-compose.yml
```

**Container won't start:**
```bash
# Check logs for errors
docker-compose logs backend

# Try rebuilding
docker-compose build --no-cache backend
docker-compose up backend
```

**Permission issues (Linux):**
```bash
# Add user to docker group
sudo usermod -aG docker $USER
newgrp docker

# Or fix volume permissions
docker-compose exec backend chown -R $(id -u):$(id -g) /data
```

**Out of disk space:**
```bash
# Clean up Docker resources
docker system df  # Check usage
docker system prune -a --volumes
```

## Production Deployment

### Building for Production

```bash
# Build production images
docker-compose build

# Tag for registry
docker tag signify-backend:latest myregistry/signify-backend:v1.0
docker tag signify-frontend:latest myregistry/signify-frontend:v1.0

# Push to registry
docker push myregistry/signify-backend:v1.0
docker push myregistry/signify-frontend:v1.0
```

### Environment Variables

```bash
# Use different .env file
docker-compose --env-file .env.production up

# Override at runtime
GROQ_API_KEY=xxx docker-compose up
```

### Health Checks

```bash
# Check container health
docker ps

# HEALTHY = good
# UNHEALTHY = check logs
docker-compose logs backend

# Manual health check
curl http://localhost:8000/api/health
```

## Performance Tips

```bash
# Limit container resources
# Edit docker-compose.yml:
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G

# Monitor resource usage
docker stats

# Optimize images (multi-stage builds already used)
# Reduce image size by cleaning up
docker images | grep signify
```

## Useful Aliases (Optional)

Add to your `~/.bashrc` or `~/.zshrc`:

```bash
# Signify Docker shortcuts
alias sig-dev='cd ~/signify && make dev'
alias sig-up='cd ~/signify && make up'
alias sig-down='cd ~/signify && make down'
alias sig-logs='cd ~/signify && make logs'
alias sig-clean='cd ~/signify && make clean'
alias sig-backend='cd ~/signify && make shell-backend'
```

## Quick Reference

| Command | Description |
|---------|-------------|
| `make dev` | Start development mode |
| `make up` | Start production mode |
| `make down` | Stop containers |
| `make logs` | View logs |
| `make build` | Rebuild containers |
| `make clean` | Remove everything |
| `make restart` | Restart containers |
| `make shell-backend` | Backend shell |
| `make shell-frontend` | Frontend shell |

## URLs

- **Frontend (dev)**: http://localhost:5173
- **Frontend (prod)**: http://localhost
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

**For more details, see:**
- [README.md](README.md) - Full documentation
- [QUICKSTART.md](QUICKSTART.md) - Quick start guide
- [DEPLOYMENT.md](DEPLOYMENT.md) - Production deployment
