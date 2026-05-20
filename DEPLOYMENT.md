# Signify Deployment Guide

This guide covers various deployment options for Signify, from simple cloud hosting to enterprise-grade infrastructure.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Environment Setup](#environment-setup)
3. [Quick Deploy (Cloud Platforms)](#quick-deploy)
4. [Docker Deployment](#docker-deployment)
5. [Traditional VPS](#traditional-vps)
6. [Production Checklist](#production-checklist)

---

## Prerequisites

- GROQ API key (get from https://console.groq.com)
- Domain name (optional but recommended)
- SSL certificate (Let's Encrypt recommended)
- Hosting account (various options below)

---

## Environment Setup

### Environment Variables

**Backend (.env):**
```env
# Required
GROQ_API_KEY=gsk_your_production_key_here
GROQ_API_BASE_URL=https://api.groq.com/openai/v1

# Production settings
STORAGE_DIR=/var/signify/data
HOST=0.0.0.0
PORT=8000
STUB_MODE=false

# Security
ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
```

**Frontend (.env.production):**
```env
VITE_API_URL=https://api.yourdomain.com
```

---

## Quick Deploy (Cloud Platforms)

### Option 1: Vercel (Frontend) + Railway (Backend)

**Fastest deployment path - 10 minutes**

#### Backend on Railway:

1. **Create Railway Account**: https://railway.app
2. **New Project** → **Deploy from GitHub repo**
3. **Configure**:
   ```
   Root Directory: backend
   Build Command: pip install -r requirements.txt
   Start Command: uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
4. **Add Environment Variables**:
   - `GROQ_API_KEY`
   - `GROQ_API_BASE_URL`
   - `STORAGE_DIR=/data`
5. **Deploy** - Railway will provide a URL

#### Frontend on Vercel:

1. **Create Vercel Account**: https://vercel.com
2. **Import Project** from GitHub
3. **Configure**:
   ```
   Root Directory: frontend
   Framework Preset: Vite
   Build Command: npm run build
   Output Directory: dist
   ```
4. **Environment Variables**:
   - `VITE_API_URL=https://your-railway-backend.railway.app`
5. **Deploy** - Live in seconds!

**Cost**: Free tier available, ~$5-10/month for production

---

### Option 2: Render (Full Stack)

**Single platform for both frontend and backend**

1. **Create Render Account**: https://render.com
2. **New Blueprint** → Connect GitHub repo
3. **Create `render.yaml`**:

```yaml
services:
  - type: web
    name: signify-backend
    env: python
    buildCommand: pip install -r backend/requirements.txt
    startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
    envVars:
      - key: GROQ_API_KEY
        sync: false
      - key: GROQ_API_BASE_URL
        value: https://api.groq.com/openai/v1
      - key: STORAGE_DIR
        value: /data
    
  - type: web
    name: signify-frontend
    env: static
    buildCommand: cd frontend && npm install && npm run build
    staticPublishPath: frontend/dist
    envVars:
      - key: VITE_API_URL
        value: https://signify-backend.onrender.com
```

4. **Push to GitHub** - Render auto-deploys

**Cost**: Free tier available, ~$7/month for production

---

## Docker Deployment

### Create Dockerfile for Backend

**backend/Dockerfile:**
```dockerfile
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Install yt-dlp
RUN pip install yt-dlp

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download spaCy model
RUN python -m spacy download en_core_web_sm

# Copy application code
COPY . .

# Create data directory
RUN mkdir -p /data

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Create Dockerfile for Frontend

**frontend/Dockerfile:**
```dockerfile
FROM node:18-alpine AS builder

WORKDIR /app

# Copy package files
COPY package*.json ./
RUN npm install

# Copy source and build
COPY . .
RUN npm run build

# Production stage with nginx
FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

**frontend/nginx.conf:**
```nginx
server {
    listen 80;
    server_name _;
    
    root /usr/share/nginx/html;
    index index.html;
    
    location / {
        try_files $uri $uri/ /index.html;
    }
    
    location /api {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Docker Compose

**docker-compose.yml:**
```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    container_name: signify-backend
    ports:
      - "8000:8000"
    environment:
      - GROQ_API_KEY=${GROQ_API_KEY}
      - GROQ_API_BASE_URL=https://api.groq.com/openai/v1
      - STORAGE_DIR=/data
    volumes:
      - signify-data:/data
    restart: unless-stopped
  
  frontend:
    build: ./frontend
    container_name: signify-frontend
    ports:
      - "80:80"
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  signify-data:
```

**Deploy:**
```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

---

## Traditional VPS

### Ubuntu Server Setup

**1. Provision Server:**
- Ubuntu 22.04 LTS
- 2GB RAM minimum
- 20GB storage

**2. Initial Setup:**
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install dependencies
sudo apt install -y python3.11 python3-pip nodejs npm ffmpeg nginx certbot

# Install yt-dlp
pip3 install yt-dlp
```

**3. Setup Application:**
```bash
# Clone repository
git clone https://github.com/yourusername/signify.git
cd signify

# Backend setup
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm

# Create .env
cp .env.template .env
nano .env  # Add your GROQ_API_KEY

# Frontend setup
cd ../frontend
npm install
npm run build
```

**4. Systemd Service for Backend:**

**/etc/systemd/system/signify-backend.service:**
```ini
[Unit]
Description=Signify Backend
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/signify/backend
Environment="PATH=/var/www/signify/backend/venv/bin"
ExecStart=/var/www/signify/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

**Enable and start:**
```bash
sudo systemctl daemon-reload
sudo systemctl enable signify-backend
sudo systemctl start signify-backend
sudo systemctl status signify-backend
```

**5. Nginx Configuration:**

**/etc/nginx/sites-available/signify:**
```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    
    # Frontend
    location / {
        root /var/www/signify/frontend/dist;
        try_files $uri $uri/ /index.html;
    }
    
    # Backend API
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**Enable site:**
```bash
sudo ln -s /etc/nginx/sites-available/signify /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

**6. SSL with Let's Encrypt:**
```bash
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

---

## Production Checklist

### Security

- [ ] Environment variables secured (no hardcoded secrets)
- [ ] HTTPS/SSL enabled
- [ ] CORS configured with specific origins
- [ ] Rate limiting implemented
- [ ] File upload size limits enforced
- [ ] Input validation on all endpoints
- [ ] Firewall configured (UFW/iptables)
- [ ] Regular security updates scheduled

### Performance

- [ ] Database setup (if scaling beyond filesystem)
- [ ] Redis for caching (optional)
- [ ] CDN for static assets
- [ ] Compression enabled (gzip)
- [ ] Worker process scaling configured
- [ ] Connection pooling optimized
- [ ] Load balancer setup (if multi-server)

### Monitoring

- [ ] Error logging configured (Sentry, LogRocket)
- [ ] Performance monitoring (New Relic, DataDog)
- [ ] Uptime monitoring (UptimeRobot, Pingdom)
- [ ] Analytics integrated (Google Analytics, Plausible)
- [ ] Health check endpoint tested
- [ ] Alerts configured for failures

### Backup

- [ ] Data backup strategy defined
- [ ] Automated daily backups
- [ ] Off-site backup storage
- [ ] Restore procedure tested
- [ ] Database dumps automated (if applicable)

### Documentation

- [ ] API documentation updated
- [ ] Deployment runbook created
- [ ] Incident response plan documented
- [ ] Rollback procedure defined
- [ ] Contact information current

### Testing

- [ ] Load testing completed
- [ ] Security audit performed
- [ ] End-to-end tests passing
- [ ] Staging environment validated
- [ ] Rollback tested successfully

---

## Scaling Strategies

### Vertical Scaling
- Upgrade server resources (CPU, RAM)
- Optimize worker count
- Increase connection limits

### Horizontal Scaling

**Architecture:**
```
           Load Balancer (nginx/HAProxy)
                    |
        +-----------+-----------+
        |           |           |
    Backend 1   Backend 2   Backend 3
        |           |           |
        +-----Redis/Queue------+
                    |
              Object Storage
               (S3/Azure)
```

**Required Changes:**
1. Replace filesystem storage with S3/Azure Blob
2. Implement Redis for job status
3. Use Celery for distributed tasks
4. Share sessions across servers (Redis)
5. WebSocket server for real-time updates

---

## Cost Estimates

| Deployment | Monthly Cost | Best For |
|------------|--------------|----------|
| Free Tier (Render/Railway) | $0 | Testing, demos |
| Basic Cloud (Vercel + Railway) | $5-15 | Small projects |
| VPS (DigitalOcean, Linode) | $10-20 | Full control |
| Docker (Cloud Run, ECS) | $20-50 | Scalability |
| Kubernetes | $50-200+ | Enterprise |

---

## Maintenance

### Daily
- Monitor error logs
- Check disk space
- Verify API credits remaining

### Weekly
- Review performance metrics
- Check for security updates
- Analyze usage patterns

### Monthly
- Update dependencies
- Review and optimize costs
- Backup verification
- Security audit

---

## Troubleshooting Production

### Backend Not Starting
```bash
# Check logs
sudo journalctl -u signify-backend -f

# Test manually
cd /var/www/signify/backend
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### High Memory Usage
```bash
# Check processes
htop

# Optimize workers
# Edit systemd service: --workers 2
```

### Slow Processing
- Verify GROQ API response times
- Check network latency
- Review ffmpeg performance
- Consider worker scaling

### Storage Issues
```bash
# Check disk space
df -h

# Clean old files
find /data -type f -mtime +7 -delete
```

---

## Support

- **Documentation**: See README.md and TECHNICAL_DOCS.md
- **Community**: GitHub Discussions
- **Issues**: GitHub Issues tracker
- **Emergency**: Check system logs first

---

**Ready to deploy? Start with the Quick Deploy option and scale as needed!**