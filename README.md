# MarineVision — Computer Vision System for Industrial Defect Detection

MarineVision is a computer-vision inspection system for shipyards and industrial plants. It ingests images and video of machinery, detects defects (corrosion, cracks, leaks, missing bolts, damaged components, cable disorder, safety hazards, surface wear), classifies severity, produces inspection reports, and integrates with **DockyardOS** as an inspection module.

## Features

- **Multi-format input**: Image (JPG, PNG, BMP, WebP) and video (MP4, AVI, MOV, MKV) inspection
- **Dual-backend vision engine**: YOLO deep learning (when available) with automatic fallback to classical OpenCV
- **Defect classification**: 8-class taxonomy with severity scoring (critical → low)
- **Real-time processing**: Video frame sampling at configurable FPS with background task processing
- **Report generation**: HTML (self-contained), PDF, and JSON export formats
- **Inspection history**: Full asset and media tracking with temporal queries
- **DockyardOS integration**: Push high/critical findings as tickets; inbound webhook callback support
- **API-first design**: RESTful `/api/v1` endpoints with full envelope structure; rate limiting; CORS
- **Production-ready**: PostgreSQL, Docker Compose deployment, SQLAlchemy with Alembic migrations, pytest suite

## Architecture

```mermaid
graph TB
    subgraph Frontend["Frontend (React 18 + Vite)"]
        UI["UI / Dashboard<br/>Asset CRUD | Inspection Upload<br/>Report Download | Stats"]
    end
    
    subgraph API["API (FastAPI + SQLAlchemy)"]
        Router["/api/v1 Router<br/>Health | Assets | Inspections<br/>Media | Reports | Stats<br/>Integration"]
        Services["Services<br/>StorageService<br/>InspectionService<br/>ReportService<br/>DockyardOSClient<br/>IntegrationService"]
        Vision["Vision Engine<br/>VisionConfig<br/>DetectorBackend<br/>ClassicalDetector | YoloDetector<br/>Severity Scoring<br/>Annotate & Video"]
        Repos["Repositories<br/>AssetRepository<br/>InspectionRepository<br/>MediaRepository<br/>DetectionRepository<br/>ReportRepository<br/>StatsRepository"]
    end
    
    subgraph Data["Data Layer"]
        DB["PostgreSQL 16<br/>Assets | Inspections<br/>Media | Detections<br/>Reports"]
        Storage["File Storage<br/>./data<br/>Original Images<br/>Annotated Output<br/>Reports"]
    end
    
    subgraph ML["ML (Optional)"]
        Weights["YOLO Weights<br/>./ml/weights/"]
        Training["Training Pipeline<br/>./ml/training"]
    end
    
    subgraph External["External Integration"]
        DockyardOS["DockyardOS<br/>Ticket Push<br/>Callback Webhook"]
    end
    
    UI -->|HTTP| Router
    Router -->|Service Layer| Services
    Services -->|Query/Command| Repos
    Services -->|Process| Vision
    Repos -->|CRUD| DB
    Services -->|Read/Write| Storage
    Vision -->|Load Model| Weights
    Services -->|POST /tickets| DockyardOS
    DockyardOS -->|POST callback| Services
```

## Quick Start

### Local Development (Python 3.12)

1. **Create virtual environment** (optional, recommended):
   ```bash
   python3.12 -m venv venv
   source venv/bin/activate  # macOS/Linux
   # or: venv\Scripts\activate  # Windows
   ```

2. **Install dependencies**:
   ```bash
   pip install -r backend/requirements.txt
   pip install -r backend/requirements-dev.txt
   ```

3. **Start backend** (port 8001):
   ```bash
   cd backend
   uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
   ```

4. **Start frontend** (port 5173):
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

5. **Visit**:
   - Frontend: http://localhost:5173
   - API docs: http://localhost:8001/docs

### Docker Compose

1. **Ensure Docker and Docker Compose are installed**.

2. **Start services**:
   ```bash
   docker compose up --build
   ```

3. **Services available**:
   - Frontend: http://localhost:3001
   - API: http://localhost:8001
   - Database: localhost:5432 (postgres user)

4. **Stop services**:
   ```bash
   docker compose down
   ```

## Configuration

All settings are controlled via environment variables with prefix `MARINEVISION_`. Copy `.env.example` to `.env` and adjust:

| Setting | Type | Default | Notes |
|---|---|---|---|
| `DATABASE_URL` | string | `sqlite:///./data/marinevision.db` | PostgreSQL in docker; SQLite for local dev |
| `DATA_DIR` | string | `./data` | Storage directory for uploads, frames, reports |
| `DETECTOR_BACKEND` | string | `auto` | `auto` (YOLO→classical), `yolo`, `classical` |
| `YOLO_WEIGHTS_PATH` | string | `./ml/weights/marinevision.pt` | YOLO model weights location |
| `CONFIDENCE_THRESHOLD` | float | `0.35` | Detection confidence threshold (0–1) |
| `VIDEO_SAMPLE_FPS` | float | `1.0` | Video frame sample rate (frames/sec) |
| `VIDEO_MAX_FRAMES` | int | `120` | Max frames to process per video |
| `MAX_UPLOAD_MB` | int | `100` | File upload size limit |
| `API_KEY` | string | `` | Empty = integration endpoints disabled (503); set to enable `/api/v1/integration` |
| `ALLOW_EXTERNAL_FETCH` | bool | `False` | Allow external `image_url` ingestion in integration (SSRF-guarded) |
| `DOCKYARDOS_API_URL` | string | `` | DockyardOS base URL for ticket push; empty = disabled |
| `DOCKYARDOS_TIMEOUT_SECONDS` | float | `10.0` | HTTP timeout for DockyardOS calls |
| `CORS_ORIGINS` | string | `http://localhost:5173,http://localhost:3001` | Comma-separated CORS allowed origins |
| `RATE_LIMIT` | string | `120/minute` | Rate limit rule (slowapi format) |
| `AUTO_CREATE_TABLES` | bool | `True` | Auto-create tables on startup (dev only) |

## Defect Taxonomy & Severity Model

### Defect Classes (8-class YOLO index order)

1. **Corrosion** — rust, oxidation, material degradation
2. **Crack** — fractures, splits, structural breaks
3. **Leak** — fluid seepage, rupture, breach
4. **Missing Bolt** — absent fasteners, incomplete assembly
5. **Damaged Component** — dents, breakage, deformation
6. **Cable Disorder** — tangled, loose, misrouted wiring
7. **Safety Hazard** — exposed edges, sharp objects, hazardous placement
8. **Surface Wear** — polishing, abrasion, gradual surface loss

### Severity Calculation

Severity is computed per detection from defect class, confidence, and bbox area:

```
score = CLASS_WEIGHT[class] × confidence × (1.0 + min(area_ratio, 0.5))

Critical:  score ≥ 0.75
High:      score ≥ 0.55
Medium:    score ≥ 0.35
Low:       score < 0.35
```

Class weights reflect risk:
- Leak, Crack, Safety Hazard: 0.95–1.0
- Missing Bolt: 0.9
- Damaged Component: 0.85
- Corrosion: 0.7
- Cable Disorder: 0.6
- Surface Wear: 0.5

## Testing

### Backend Tests

Run pytest with coverage (80% target on `app/` code):

```bash
cd backend
pytest --cov=app --cov-fail-under=80
```

### Test Categories

- **Unit**: Configuration, envelope, vision detectors, severity scoring
- **Integration**: Repository CRUD, API endpoints, inspection workflows
- **E2E**: Full inspection lifecycle (upload → process → report)

All fixtures defined in `tests/conftest.py`; helper image builders in `tests/helpers/images.py`.

### Frontend Tests

```bash
cd frontend
npm test
```

## Repository Layout

```
MarineVision/
├── README.md (this file)
├── ARCHITECTURE.md (system contract)
├── docker-compose.yml (dev deployment)
├── .env.example (configuration template)
│
├── backend/
│   ├── requirements.txt (core deps)
│   ├── requirements-dev.txt (test deps)
│   ├── requirements-ml.txt (YOLO extras)
│   ├── pyproject.toml (pytest config)
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── alembic.ini & alembic/ (database migrations)
│   │
│   └── app/
│       ├── main.py (FastAPI app setup)
│       ├── core/ (config, logging, envelope, errors)
│       ├── db/ (SQLAlchemy base, session)
│       ├── models/ (ORM: Asset, Inspection, Detection, Media, Report)
│       ├── schemas/ (Pydantic v2 request/response models)
│       ├── repositories/ (data access layer)
│       ├── services/ (business logic, processing, integration)
│       ├── vision/ (engine, detectors, severity, annotation)
│       ├── api/ (routes: /v1/assets, /inspections, /media, /reports, etc.)
│       └── templates/ (report.html.j2 for Jinja2 rendering)
│
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf (proxy & SPA routing)
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   │
│   ├── src/
│   │   ├── main.tsx (entry)
│   │   ├── index.css (dark industrial design system)
│   │   ├── api/ (client: request, endpoints)
│   │   ├── types.ts (TypeScript schema mirrors)
│   │   ├── components/ (SeverityBadge, StatusBadge, etc.)
│   │   └── pages/ (Dashboard, Inspections, Assets, Reports)
│   │
│   └── tests/ (vitest)
│
├── ml/
│   ├── README.md (training & deployment docs)
│   ├── dataset.yaml (YOLO 8-class config)
│   ├── training/
│   │   ├── train.py (argparse CLI)
│   │   └── validate.py (evaluation)
│   ├── export/
│   │   └── export_edge.py (ONNX for Jetson/RPi)
│   └── weights/ .gitkeep
│
└── docs/
    ├── API.md (endpoint reference)
    ├── DEPLOYMENT.md (compose, alembic, edge deployment)
    └── DOCKYARDOS_INTEGRATION.md (ticket push, callbacks, SSRF guard)
```

## DockyardOS Integration

MarineVision acts as an inspection module for **DockyardOS**, a sibling industrial-systems platform.

### Outbound: Ticket Push

When an inspection completes with **critical or high severity** detections:
- Asset must have `external_id` set (e.g., `engine-01`)
- DockyardOS URL must be configured
- System POST's a ticket to DockyardOS `/api/v1/tickets` with detection summary and severity mapping

### Inbound: Integration API

Enable by setting `MARINEVISION_API_KEY`. Partners POST to `/api/v1/integration/inspections`:
- Base64-encoded image OR external URL (SSRF-guarded)
- Asset lookup/create by `external_id`
- Optional callback URL for async completion notification

See [docs/DOCKYARDOS_INTEGRATION.md](docs/DOCKYARDOS_INTEGRATION.md) for full details.

## ML Training & Edge Deployment

### Training

Custom models are trained in `ml/`:

```bash
cd ml
python training/train.py \
  --data dataset.yaml \
  --model yolov8n.pt \
  --epochs 100 \
  --device cuda
```

Weights saved to `ml/weights/marinevision.pt`.

### Edge Deployment

Export models for **Jetson (TensorRT)** or **Raspberry Pi (NCNN)**:

```bash
cd ml
python export/export_edge.py --half
```

See [ml/README.md](ml/README.md) for detailed workflow.

## Deployment

### Docker Compose

See [docker-compose.yml](docker-compose.yml):
- **db**: PostgreSQL 16 with healthcheck
- **api**: Backend on port 8001, data volume at `./data`
- **frontend**: React SPA + nginx proxy on port 3001

### Database Migrations

On first deployment, run:

```bash
docker compose exec api alembic upgrade head
```

Or locally:

```bash
cd backend
alembic upgrade head
```

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for production, scaling, and edge deployment notes.

## API Documentation

Full endpoint reference at [docs/API.md](docs/API.md):
- Asset CRUD
- Inspection upload, status, retrieval
- Media file download
- Report generation and download
- Statistics and analytics
- Integration endpoints (DockyardOS)

Interactive API docs (Swagger UI): http://localhost:8001/docs

## Contributing

1. Read [ARCHITECTURE.md](ARCHITECTURE.md) — binding system contract
2. Test locally: `pytest --cov=app --cov-fail-under=80`
3. Follow conventions in §3: immutability, repository pattern, envelope responses, error handling
4. Max 800 lines/file, 50 lines/function, 4-level nesting
5. All external input validated via pydantic schemas

## License

[Add appropriate license here]

---

**Questions?** See [docs/](docs/) for API, deployment, and integration details. For issues or contributions, use the issue tracker.
