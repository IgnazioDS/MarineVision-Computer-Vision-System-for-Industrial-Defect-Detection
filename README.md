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
- **Deployment tooling**: PostgreSQL, Docker Compose deployment, SQLAlchemy with Alembic migrations, pytest suite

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

1. **Create and activate a Python environment** (from the repository root):
   ```bash
   python3.12 -m venv "$HOME/.venvs/marinevision"
   source "$HOME/.venvs/marinevision/bin/activate"
   ```
   Keeping the environment outside the checkout supports paths containing `:`.

2. **Install dependencies**:
   ```bash
   cd backend
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   ```

3. **Start backend** (port 8001):
   ```bash
   cd backend
   uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
   ```
   Database defaults to SQLite at `./data/marinevision.db`; tables auto-created on startup.

4. **Start frontend** (port 5173):
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

5. **Visit**:
   - Frontend: http://localhost:5173
   - API docs: http://localhost:8001/docs
   - Health check: http://localhost:8001/healthz

### Docker Compose

1. **Ensure Docker and Docker Compose are installed**.

2. **Start services**:
   ```bash
   docker compose up --build
   ```

3. **Services available**:
   - Frontend: http://localhost:3001
   - API: http://localhost:8001
   - Database: localhost:5433 (user: marinevision)

4. **Stop services**:
   ```bash
   docker compose down
   ```

Compose stores uploads, derived images, and reports in the persistent
`media_data` named volume. Database data is stored in `db_data`. A normal
`docker compose down` preserves both volumes; `down -v` removes the demo data.

## Reproducible inspection demo

With the API running and the Python dependencies installed, run from the
repository root:

```bash
python scripts/smoke_demo.py
```

This uploads a generated rust-colored patch, waits for processing, verifies a
corrosion finding, and downloads an HTML report to
`output/playwright/inspection-report.html`.

To check the complete inspection-to-ticket flow, start DockyardOS on port 8000
and configure the MarineVision API before starting it:

```bash
# Docker Desktop / Docker Engine with host-gateway support:
MARINEVISION_DOCKYARDOS_API_URL=http://host.docker.internal:8000 docker compose up -d --build
python scripts/smoke_demo.py --dockyard-url http://localhost:8000
```

For a locally run API, set `MARINEVISION_DOCKYARDOS_API_URL=http://localhost:8000`
in its environment instead. The demo uses the shared `engine-01` asset identity
and checks that DockyardOS receives a ticket containing the inspection ID.

## Scope and limitations

The default OpenCV backend uses color, shape, and contrast heuristics for
**corrosion, cracks, and leaks**. The eight-class taxonomy describes the optional
YOLO backend, which requires separately trained weights; trained industrial
weights are not included. Synthetic examples demonstrate the software workflow
and do not establish accuracy on real inspections. Review findings manually.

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

### YOLO Backend Activation

By default, MarineVision uses **auto** mode: attempts YOLO if the model weights exist, falls back to classical OpenCV.

### Using YOLO Deep Learning

1. **Obtain trained weights**:
   ```bash
   # Train custom model (requires requirements-ml.txt)
   cd ml
   python training/train.py \
     --data dataset.yaml \
     --model yolov8n.pt \
     --epochs 100 \
     --device cuda
   ```
   Weights saved to `ml/weights/marinevision.pt`.

2. **Activate YOLO backend**:
   ```bash
   # Local development
   export MARINEVISION_DETECTOR_BACKEND=yolo
   export MARINEVISION_YOLO_WEIGHTS_PATH=./ml/weights/marinevision.pt
   cd backend && uvicorn app.main:app --port 8001
   
   # Or in .env for docker compose
   MARINEVISION_DETECTOR_BACKEND=yolo
   MARINEVISION_YOLO_WEIGHTS_PATH=./ml/weights/marinevision.pt
   docker compose up --build
   ```

3. **Verify**:
   ```bash
   curl http://localhost:8001/healthz
   # Response includes "backend": "yolo"
   ```

### Classical Backend (Default Fallback)

OpenCV-based heuristics (no ML dependencies):
- Detects corrosion, crack, leak via HSV color masks and contour analysis
- Fast on CPU-only systems
- Always available

### Performance Notes

| Backend | Speed | Accuracy | Requirements |
|---|---|---|---|
| Classical | 500ms–2s per image | Good for industrial wear | opencv-python-headless |
| YOLO | 2–10s per image (GPU: 500ms–2s) | Better; requires training | ultralytics, torch, GPU optional |

## Severity Calculation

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

### Backend Tests (233 total)

Run pytest with coverage (target ≥80% on `app/` code):

```bash
cd backend
pytest --cov=app --cov-fail-under=80
```

**Coverage**: Omits `app/vision/detectors/yolo.py` (requires ultralytics).

**Test structure**:
- **Unit**: Configuration, envelope, vision detectors, severity scoring, repositories
- **Integration**: Repository CRUD, API endpoints, inspection workflows, storage
- **E2E**: Full inspection lifecycle (upload → process → report generation)

**Fixtures** (`tests/conftest.py`):
- `tmp_data_dir` — temporary storage directory
- `db_session` — SQLite test database
- `client` — FastAPI TestClient

**Helpers** (`tests/helpers/images.py`):
- `clean_plate_image()` — baseline image
- `rust_patch_image()` — corrosion detection test
- `cracked_plate_image()` — crack detection test
- `encode_jpg(image)` — PNG→JPEG encoding for upload testing

### Frontend Tests

```bash
cd frontend
npm test
```

Uses **vitest** with jsdom; tests client API wrapper, severity badges, and dashboard components.

### Seed Demo Data

Populate test assets (cross-linked with DockyardOS):

```bash
cd backend
python -c "from app.db.session import SessionLocal; from app.seed import seed_assets; \
  db = SessionLocal(); created = seed_assets(db); print(f'Created {created} assets')"
```

Creates 9 canonical assets (engines, pumps, generators, etc.) with external IDs for integration testing.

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

## Screenshots

Visual walkthrough of the UI:

- **Dashboard** — Overview stats, severity distribution chart, recent inspections table
- **Inspection Upload** — Drag-drop zone, asset selector with quick-create, submit
- **Inspection Detail** — Real-time processing status, detection table with severity badges, annotated image viewer, report download buttons
- **Assets** — CRUD table, filter by type, external_id display for DockyardOS linking
- **Reports** — List, download as HTML/PDF/JSON

*(Screenshots coming soon)*

---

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
