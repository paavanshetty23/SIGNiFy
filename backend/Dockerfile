FROM python:3.11-slim

# Install runtime dependencies for ffmpeg, yt-dlp workflows, and Blender rendering.
RUN apt-get update && apt-get install -y \
    ffmpeg \
    wget \
    blender \
    python3-numpy \
    libgl1 \
    libx11-6 \
    libxext6 \
    libxrender1 \
    libxkbcommon0 \
    libsm6 \
    libxi6 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app/backend

# Install Python dependencies first for better layer caching.
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    && pip install --no-cache-dir --upgrade yt-dlp

# Download spaCy model (optional - fallback extractor remains available).
RUN python -m spacy download en_core_web_sm || echo "spaCy model download failed - will use fallback extraction"

# Copy backend app and model rendering code.
COPY backend /app/backend
COPY models /app/models

# Create storage directory for job outputs.
RUN mkdir -p /data

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/api/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
