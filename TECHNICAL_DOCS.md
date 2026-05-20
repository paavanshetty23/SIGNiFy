# Signify - Technical Documentation

## Architecture Overview

Signify is a full-stack application designed to make video content more accessible through automated transcription and key phrase extraction for sign language translation.

### System Architecture

```
┌─────────────────┐
│   User Browser  │
│   (React App)   │
└────────┬────────┘
         │ HTTP/REST
         │
┌────────▼────────┐
│  FastAPI        │
│  Backend        │
│  ┌───────────┐  │
│  │ Routes    │  │
│  │ Worker    │  │
│  │ Services  │  │
│  └───────────┘  │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
┌───▼───┐ ┌──▼────┐
│ GROQ  │ │ File  │
│ API   │ │ System│
└───────┘ └───────┘
```

## Backend Architecture

### Tech Stack
- **Framework**: FastAPI 0.109.0
- **Server**: Uvicorn with auto-reload
- **STT**: GROQ Whisper Large V3 Turbo
- **NLP**: spaCy 3.7.2 with en_core_web_sm model
- **ML**: scikit-learn 1.4.0 for TF-IDF
- **Video Processing**: ffmpeg, yt-dlp
- **Environment**: python-dotenv

### Project Structure

```
backend/
├── app/
│   ├── __init__.py           # Package initialization
│   ├── main.py               # FastAPI application & CORS setup
│   ├── routes.py             # API endpoint definitions
│   ├── worker.py             # Background processing pipeline
│   ├── stt_service.py        # GROQ Whisper integration
│   ├── extract_service.py    # NLP key phrase extraction
│   └── utils.py              # Helper functions & file I/O
├── requirements.txt          # Python dependencies
├── .env.template            # Environment variable template
└── sample_output.json       # Example output structure
```

### Core Components

#### 1. Main Application (`main.py`)

**Responsibilities:**
- Initialize FastAPI application
- Configure CORS middleware
- Load environment variables
- Create storage directory on startup
- Include API routes

**Key Features:**
- Auto-reload for development
- Configurable host/port from environment
- Comprehensive logging setup

#### 2. API Routes (`routes.py`)

**Endpoints:**

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/process-video` | Submit video for processing |
| GET | `/api/job-status/{job_id}` | Poll processing status |
| GET | `/api/result/{job_id}` | Retrieve final JSON result |
| GET | `/api/download/{job_id}` | Download result as file |
| GET | `/api/health` | Health check |

**Process Flow:**
1. Accept file upload OR YouTube URL
2. Generate unique job ID (UUID)
3. Save uploaded file to storage
4. Start background processing task
5. Return job ID immediately
6. Client polls for status

#### 3. Background Worker (`worker.py`)

**Processing Pipeline:**

```
1. Input Reception
   ├── File Upload → Save to disk
   └── YouTube URL → Download with yt-dlp

2. Audio Extraction
   └── ffmpeg: Extract & normalize to 16kHz mono WAV

3. Speech-to-Text
   └── GROQ Whisper API: Transcribe audio

4. Text Processing
   ├── Clean transcript (lowercase, remove fillers)
   └── Extract segments with timestamps

5. Key Phrase Extraction
   ├── spaCy: POS tagging & noun chunks
   ├── TF-IDF: Importance ranking
   └── Filter & sort phrases

6. Result Generation
   └── Save JSON to filesystem
```

**Status Updates:**
- `starting` → Job initialized
- `downloading` → Fetching from YouTube
- `extracting_audio` → Processing audio
- `transcribing` → Running STT
- `extracting` → Extracting key phrases
- `done` → Complete
- `error` → Failed with message

#### 4. STT Service (`stt_service.py`)

**GROQ Integration:**

```python
# API Call Structure
POST {GROQ_API_BASE_URL}/audio/transcriptions
Headers:
  Authorization: Bearer {GROQ_API_KEY}
Body (multipart/form-data):
  file: audio_file.wav
  model: whisper-large-v3-turbo
  response_format: verbose_json
  temperature: 0.0
```

**Response Format:**
```json
{
  "text": "Full transcript...",
  "segments": [
    {"start": 0.0, "end": 3.2, "text": "..."}
  ],
  "language": "en"
}
```

**Stub Mode:**
When `STUB_MODE=true`, returns mock transcript for testing without API key.

#### 5. Extract Service (`extract_service.py`)

**Key Phrase Extraction Algorithm:**

1. **spaCy NLP Processing:**
   - Tokenization
   - POS tagging (NOUN, VERB, ADJ)
   - Dependency parsing
   - Noun chunk extraction

2. **Candidate Generation:**
   - Extract noun chunks (1-3 words)
   - Extract important single words
   - Filter stopwords and short tokens

3. **TF-IDF Ranking:**
   ```python
   TfidfVectorizer(
     max_features=max_units * 2,
     ngram_range=(1, 3),
     stop_words='english'
   )
   ```

4. **Scoring:**
   ```
   importance = (tfidf_score * 0.7) + (frequency_score * 0.3)
   ```

5. **Selection:**
   - Sort by importance
   - Return top N units (default: 30)
   - Include importance score (0-1) and type

**Fallback Mode:**
If spaCy unavailable, uses simple extraction:
- Regex tokenization
- Manual stopword filtering
- Bigram/trigram extraction
- Frequency-based ranking

#### 6. Utilities (`utils.py`)

**Functions:**

| Function | Purpose |
|----------|---------|
| `get_storage_dir()` | Get/create data directory |
| `save_job_status()` | Write status JSON to disk |
| `get_job_status()` | Read status JSON from disk |
| `save_result()` | Write final result JSON |
| `get_result()` | Read result JSON |
| `clean_text()` | Remove fillers & normalize |

**Text Cleaning:**
- Lowercase conversion
- Filler word removal (uh, um, like, you know)
- Multiple space normalization
- Basic punctuation fixes

### Data Storage

**Filesystem-based (No Database):**

```
data/
├── {job_id}_upload.mp4      # Original upload
├── {job_id}_youtube.mp4     # Downloaded from YouTube
├── {job_id}_normalized.wav  # Processed audio
├── {job_id}.status          # Status JSON
└── {job_id}.json            # Final result JSON
```

**Advantages:**
- Simple MVP implementation
- No database setup required
- Easy debugging (inspect files)
- Suitable for demo/development

**Production Considerations:**
- Scale: Use object storage (S3, Azure Blob)
- Cleanup: Implement TTL/cleanup jobs
- Concurrency: Add locking mechanisms
- Persistence: Consider PostgreSQL for metadata

### Environment Configuration

```env
# Required
GROQ_API_KEY=gsk_...              # GROQ API key
GROQ_API_BASE_URL=https://...    # API endpoint

# Optional
STORAGE_DIR=./data                # Data directory
HOST=0.0.0.0                     # Server host
PORT=8000                        # Server port
STUB_MODE=false                  # Testing mode
```

## Frontend Architecture

### Tech Stack
- **Framework**: React 18.2.0
- **Build Tool**: Vite 5.0.8
- **Styling**: Tailwind CSS 3.4.0
- **HTTP Client**: Axios 1.6.5
- **Dev Server**: Vite with HMR

### Project Structure

```
frontend/
├── src/
│   ├── main.jsx         # Entry point
│   ├── App.jsx          # Main component
│   ├── api.js           # API client
│   └── index.css        # Global styles + Tailwind
├── index.html           # HTML template
├── vite.config.js       # Vite configuration
├── tailwind.config.js   # Tailwind configuration
├── postcss.config.js    # PostCSS configuration
└── package.json         # Dependencies
```

### Component Architecture

**App.jsx** - Single Page Application

**State Management:**
```javascript
const [inputMode, setInputMode] = useState('file');
const [selectedFile, setSelectedFile] = useState(null);
const [youtubeUrl, setYoutubeUrl] = useState('');
const [jobId, setJobId] = useState(null);
const [status, setStatus] = useState(null);
const [result, setResult] = useState(null);
const [error, setError] = useState(null);
const [isProcessing, setIsProcessing] = useState(false);
```

**User Flow:**

```
1. Input Selection
   ├── Upload Video → File picker
   └── YouTube URL → Text input

2. Submission
   └── POST /api/process-video
       └── Receive job_id

3. Processing Monitor
   └── Poll GET /api/job-status/{job_id}
       └── Every 2.5 seconds
       └── Update progress UI

4. Results Display
   ├── Transcript (scrollable)
   ├── Key Phrases (grid)
   └── Download Button
```

**Polling Mechanism:**
```javascript
useEffect(() => {
  if (!jobId || !isProcessing) return;
  
  const pollInterval = setInterval(async () => {
    const statusData = await getJobStatus(jobId);
    
    if (statusData.status === 'done') {
      const resultData = await getResult(jobId);
      setResult(resultData);
      setIsProcessing(false);
      clearInterval(pollInterval);
    }
  }, 2500);
  
  return () => clearInterval(pollInterval);
}, [jobId, isProcessing]);
```

### API Client (`api.js`)

**Functions:**

| Function | Method | Endpoint |
|----------|--------|----------|
| `processVideo()` | POST | `/api/process-video` |
| `getJobStatus()` | GET | `/api/job-status/{id}` |
| `getResult()` | GET | `/api/result/{id}` |
| `downloadResult()` | GET | `/api/download/{id}` |

**Configuration:**
- Base URL: `/api` (proxied to backend)
- Automatic JSON serialization
- FormData for file uploads

### Styling Strategy

**Tailwind CSS Classes:**
- Responsive grid layouts
- Dark mode support
- Gradient backgrounds
- Loading animations
- Accessible forms

**Key Components:**
- Form inputs with focus states
- Loading spinner with animation
- Progress indicators
- Responsive card layouts
- Error/success messages

## Data Flow

### Complete Request Lifecycle

```
1. User Action (Frontend)
   └── Select file OR enter YouTube URL
   └── Click "Process Video"

2. API Request (Frontend → Backend)
   POST /api/process-video
   Body: FormData { file: File } OR { youtube_url: string }
   
3. Job Creation (Backend)
   ├── Generate UUID
   ├── Save file to disk
   ├── Create status file
   └── Return { job_id }

4. Background Processing (Backend Worker)
   ├── Update status: "downloading"
   ├── Download/extract audio → ffmpeg
   ├── Update status: "transcribing"
   ├── Call GROQ API → Whisper
   ├── Update status: "extracting"
   ├── Run spaCy + TF-IDF
   ├── Generate JSON result
   └── Update status: "done"

5. Status Polling (Frontend → Backend)
   GET /api/job-status/{job_id} (every 2.5s)
   Response: { status, step, message }
   
6. Result Retrieval (Frontend → Backend)
   GET /api/result/{job_id}
   Response: Complete JSON with transcript + key_units
   
7. Display Results (Frontend)
   ├── Render transcript
   ├── Display key phrases grid
   └── Enable download button
```

## Output JSON Schema

```typescript
interface SignifyResult {
  job_id: string;
  video_source: {
    type: "upload" | "youtube";
    original_name: string;
  };
  language: string;
  transcript: string;
  segments: Array<{
    start: number;
    end: number;
    text: string;
  }>;
  key_units: Array<{
    text: string;
    importance: number;  // 0.0 - 1.0
    type: "phrase" | "word" | "noun";
  }>;
  generated_at: string;  // ISO 8601
}
```

**Design Rationale:**
- **Segments**: Enable precise timing for sign animation
- **key_units**: Short, ranked phrases for translation
- **importance**: Priority for limited animation resources
- **type**: Helps animation system choose rendering strategy

## Security Considerations

### Current Implementation (MVP)

**Strengths:**
- API keys in environment variables
- CORS configured (currently wide-open)
- No hardcoded secrets
- Input validation on endpoints

**Limitations:**
- No authentication/authorization
- No rate limiting
- No file size limits
- CORS allows all origins
- No input sanitization on YouTube URLs

### Production Recommendations

1. **Authentication:**
   ```python
   from fastapi.security import HTTPBearer
   security = HTTPBearer()
   ```

2. **Rate Limiting:**
   ```python
   from slowapi import Limiter
   limiter = Limiter(key_func=get_remote_address)
   ```

3. **File Validation:**
   - Maximum file size (e.g., 100MB)
   - MIME type validation
   - Virus scanning

4. **URL Validation:**
   - Whitelist YouTube domains
   - Prevent SSRF attacks

5. **CORS:**
   ```python
   allow_origins=["https://yourdomain.com"]
   ```

## Performance Characteristics

### Backend

**Processing Time Factors:**
- Video length: ~1x realtime (5min video → 5min process)
- Audio extraction: Fast (<5s for most videos)
- Transcription: Depends on GROQ API (~0.5x realtime)
- Key extraction: Fast (<1s for typical transcript)

**Bottlenecks:**
- Network: GROQ API call
- Disk I/O: File operations
- CPU: ffmpeg encoding

**Optimization Opportunities:**
- Stream processing (chunk audio)
- Parallel segment processing
- Result caching
- Queue system (Celery, RQ)

### Frontend

**Load Time:**
- Initial: ~1-2s (Vite build)
- React hydration: ~100-200ms
- Tailwind CSS: Optimized/purged

**Polling Overhead:**
- Request every 2.5s
- Minimal payload (<1KB)
- Stops on completion

**Optimization:**
- WebSocket for real-time updates
- Server-Sent Events (SSE)
- Progressive result display

## Development Workflow

### Local Development

```bash
# Terminal 1: Backend
cd backend
source venv/bin/activate
uvicorn app.main:app --reload

# Terminal 2: Frontend
cd frontend
npm run dev
```

**Hot Reload:**
- Backend: Uvicorn auto-reloads on Python file changes
- Frontend: Vite HMR updates browser instantly

### Debugging

**Backend:**
```python
import logging
logger = logging.getLogger(__name__)
logger.info(f"Debug: {variable}")
```

**Frontend:**
```javascript
console.log('Debug:', variable);
```

**API Testing:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- curl/Postman for endpoint testing

### Testing Strategies

**Backend Unit Tests:**
```python
# test_extract_service.py
def test_key_phrase_extraction():
    service = ExtractService()
    result = service.extract_key_units("Sample text")
    assert len(result) > 0
    assert result[0]['importance'] <= 1.0
```

**Frontend Tests:**
```javascript
// App.test.jsx
import { render, screen } from '@testing-library/react';
test('renders upload button', () => {
  render(<App />);
  expect(screen.getByText(/Upload Video/i)).toBeInTheDocument();
});
```

**Integration Tests:**
- End-to-end: Playwright, Cypress
- API: pytest with httpx

## Deployment

### Production Checklist

**Backend:**
- [ ] Set production environment variables
- [ ] Configure proper CORS origins
- [ ] Add authentication
- [ ] Set up logging/monitoring
- [ ] Configure reverse proxy (nginx)
- [ ] Set up HTTPS/SSL
- [ ] Implement rate limiting
- [ ] Add health checks
- [ ] Set up database (if scaling)
- [ ] Configure CDN for media

**Frontend:**
- [ ] Build production bundle: `npm run build`
- [ ] Configure API base URL for production
- [ ] Enable minification
- [ ] Set up CDN for static assets
- [ ] Configure caching headers
- [ ] Add analytics (optional)
- [ ] Set up error tracking (Sentry)

### Deployment Options

**Backend:**
1. **Docker + Cloud Run/App Service**
2. **Kubernetes cluster**
3. **Traditional VPS (Ubuntu + systemd)**
4. **Serverless (AWS Lambda + API Gateway)**

**Frontend:**
1. **Vercel (recommended for Vite)**
2. **Netlify**
3. **AWS S3 + CloudFront**
4. **Static hosting on same server**

## Scaling Considerations

### Horizontal Scaling

**Current Limitations:**
- Filesystem-based storage (single server)
- No queue system (background tasks tied to process)
- Polling creates connection overhead

**Scaling Strategy:**

1. **Separate Services:**
   ```
   Load Balancer
   ├── API Server 1
   ├── API Server 2
   └── API Server N
   
   Message Queue (Redis/RabbitMQ)
   ├── Worker 1
   ├── Worker 2
   └── Worker N
   
   Object Storage (S3/Azure Blob)
   ```

2. **Database:**
   - PostgreSQL for job metadata
   - Redis for caching/sessions

3. **Async Processing:**
   - Celery for task queue
   - Redis for result backend
   - WebSocket for real-time updates

4. **CDN:**
   - CloudFlare for frontend
   - S3 for media files

## Future Enhancements

### Backend
- [ ] Multi-language support (auto-detect)
- [ ] Batch processing API
- [ ] Webhook notifications
- [ ] Custom vocabulary support
- [ ] ASL-specific phrase optimization
- [ ] Speaker diarization
- [ ] Confidence scores for phrases
- [ ] Export to SRT/VTT formats

### Frontend
- [ ] Multi-file upload
- [ ] Drag-and-drop interface
- [ ] Progress visualization
- [ ] Result history/dashboard
- [ ] Shareable links
- [ ] Embed widget
- [ ] Accessibility improvements (WCAG AAA)
- [ ] Mobile app (React Native)

### Infrastructure
- [ ] Containerization (Docker)
- [ ] CI/CD pipeline
- [ ] Automated testing
- [ ] Load testing
- [ ] Monitoring dashboards
- [ ] Cost optimization

## Render Pipeline Notes (2026-04)

### Lookup Robustness
- The render pipeline now normalizes tokens before animation orchestration.
- Normalization currently includes:
   - lowercasing and phrase rewrite hooks (for example, "united states" -> "usa")
   - lightweight lemma generation (for example, "made" -> "make")
   - stopword and non-sign POS filtering for common filler tokens
- Registry lookup tries candidate forms in order: original token, then lemma, then configured language fallback chain.

### Unknown-Word Policy
- Unknown words are no longer dropped silently during animation.
- When no sign is found and fingerspelling is enabled, the animator now emits a readable fingerspelling fallback sequence.
- Pacing controls are configurable in settings:
   - `render.fingerspelling_frames_per_char`
   - `render.fingerspelling_hold_frames`

### Vocabulary Expansion Workflow
- Add new signs in the language pack file (for ISL: `models/signs/isl_signs.py`).
- Include key aliases for inflections and common variants.
- Register the sign in `ALL_ISL_SIGNS`.
- Add or update regression tests in `models/pipeline/test_render_pipeline_lookup.py` for:
   - lemma resolution
   - fallback-chain behavior
   - sentence-level coverage of critical examples

## Troubleshooting Guide

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| "Module not found" | Missing dependencies | `pip install -r requirements.txt` |
| "ffmpeg not found" | Not installed/in PATH | Install ffmpeg, add to PATH |
| "GROQ API error" | Invalid/missing API key | Check `.env` file |
| "Port in use" | Another process running | Change PORT in `.env` |
| "CORS error" | Frontend/backend mismatch | Verify proxy in `vite.config.js` |
| "spaCy model error" | Model not downloaded | `python -m spacy download en_core_web_sm` |

### Logs

**Backend Logs:**
- Console output (INFO level)
- Check for ERROR/WARNING messages
- Traceback for exceptions

**Frontend Logs:**
- Browser console (F12)
- Network tab for API calls
- React DevTools for state

## Contributing Guidelines

### Code Style

**Python:**
- Follow PEP 8
- Type hints encouraged
- Docstrings for functions
- Max line length: 100 chars

**JavaScript:**
- ESLint configuration provided
- Prettier for formatting
- Functional components (hooks)
- Descriptive variable names

### Pull Request Process

1. Fork repository
2. Create feature branch
3. Write tests
4. Update documentation
5. Submit PR with description

## License

MIT License - See [LICENSE](LICENSE) file.

---

**For questions or support, check the main [README.md](README.md)**
