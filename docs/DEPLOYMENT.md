# MarineVision Deployment Guide

This guide covers Docker Compose deployment, database setup, and edge deployment scenarios.

## Docker Compose Deployment

### Quick Start

1. **Validate compose configuration**:
   ```bash
   docker compose config -q
   ```

2. **Start services**:
   ```bash
   docker compose up --build
   ```

3. **Run database migrations** (first deployment only):
   ```bash
   docker compose exec api alembic upgrade head
   ```
   
   **Note**: In development mode (SQLite), tables are auto-created. In production (PostgreSQL docker-compose), migrations are required.

4. **Access**:
   - Frontend: http://localhost:3001
   - API: http://localhost:8001
   - Swagger Docs: http://localhost:8001/docs
   - Database: `postgresql://marinevision:marinevision@localhost:5432/marinevision`

5. **Stop services**:
   ```bash
   docker compose down
   ```

### Service Details

#### Database (`db` service)

- **Image**: `postgres:16-alpine`
- **Credentials**: marinevision / marinevision
- **Database**: marinevision
- **Port**: 5432 (host)
- **Volume**: `db_data` (persistent storage)
- **Healthcheck**: pg_isready every 10s

The database uses an anonymous volume `db_data` for data persistence. To inspect or backup:

```bash
# Find volume
docker volume ls | grep db_data

# Backup
docker run --rm -v marinevision_db_data:/data -v $(pwd):/backup \
  postgres:16-alpine pg_dump -U marinevision -d marinevision > backup.sql

# Restore
docker run --rm -v marinevision_db_data:/data -v $(pwd):/backup \
  postgres:16-alpine psql -U marinevision -d marinevision < backup.sql
```

#### API Service (`api`)

- **Image**: Built from `backend/Dockerfile`
- **Port**: 8001 (host) → 8000 (container)
- **Environment**: PostgreSQL connection, vision engine config
- **Volume**: `./data` mounted to `/app/data` (inspection uploads, reports, frames)
- **Dependencies**: Waits for `db` service healthcheck

**Customization via environment variables**:

```yaml
environment:
  # Database
  MARINEVISION_DATABASE_URL: postgresql+psycopg://marinevision:marinevision@db:5432/marinevision
  MARINEVISION_DATA_DIR: /app/data
  
  # Vision Engine
  MARINEVISION_DETECTOR_BACKEND: auto              # auto | yolo | classical
  MARINEVISION_YOLO_WEIGHTS_PATH: ./ml/weights/marinevision.pt
  MARINEVISION_CONFIDENCE_THRESHOLD: "0.35"        # 0.0–1.0
  MARINEVISION_VIDEO_SAMPLE_FPS: "1.0"             # Frames per second
  MARINEVISION_VIDEO_MAX_FRAMES: "120"             # Max frames to process
  MARINEVISION_MAX_UPLOAD_MB: "100"                # Upload size limit
  
  # Integration (DockyardOS)
  MARINEVISION_API_KEY: ""                         # Set to enable /api/v1/integration endpoints
  MARINEVISION_DOCKYARDOS_API_URL: ""              # Set to enable ticket push (POST /api/v1/tickets)
  MARINEVISION_DOCKYARDOS_TIMEOUT_SECONDS: "10.0"
  MARINEVISION_ALLOW_EXTERNAL_FETCH: "false"       # Allow image_url ingestion (SSRF-guarded)
  
  # Network
  MARINEVISION_CORS_ORIGINS: "http://localhost:3001"  # Comma-separated allowed origins
  MARINEVISION_RATE_LIMIT: "120/minute"            # slowapi format; exempts /healthz
```

**Integration Security Notes**:
- `API_KEY`: Empty string disables `/api/v1/integration/*` endpoints (returns 503)
- `ALLOW_EXTERNAL_FETCH`: Enables `image_url` field in integration requests; guards against SSRF
- `DOCKYARDOS_API_URL`: Empty string disables automatic ticket push on high/critical findings

#### Frontend Service (`frontend`)

- **Image**: Built from `frontend/Dockerfile`
- **Port**: 3001 (host) → 80 (nginx)
- **Routes**:
  - `/` → React SPA index.html (default)
  - `/api/*` → proxied to `api:8000`
  - `/healthz` → proxied to `api:8000`
  - Static files (*.js, *.css, etc.) cached 1 year
  - SPA routing: 404s rewrite to `/index.html`

---

## Database Setup

### Local Development (SQLite)

Default configuration uses SQLite (`data/marinevision.db`). No setup required; tables auto-created on startup.

```bash
cd backend
MARINEVISION_AUTO_CREATE_TABLES=true uvicorn app.main:app
```

### Docker Compose (PostgreSQL)

Alembic migrations run automatically on service startup. To manually upgrade:

```bash
docker compose exec api alembic upgrade head
```

To create a new migration after schema changes:

```bash
docker compose exec api alembic revision --autogenerate -m "Describe change"
```

Review generated migration in `backend/alembic/versions/`, then:

```bash
docker compose exec api alembic upgrade head
```

### Manual PostgreSQL Setup

Connect directly to the database:

```bash
psql postgresql://marinevision:marinevision@localhost:5432/marinevision
```

Common operations:

```sql
-- List tables
\dt

-- Show schema for inspections table
\d inspections

-- Export data
\copy (SELECT * FROM inspections LIMIT 10) TO STDOUT WITH CSV;
```

---

## Data Persistence

### Directory Structure

Inspection data is stored in `./data/` (host) → `/app/data` (container):

```
./data/
├── uploads/
│   └── {inspection_id}/
│       └── original.{ext}              # Original uploaded file
├── derived/
│   └── {inspection_id}/
│       ├── annotated.jpg               # Annotated image (or annotated frame)
│       ├── frame_0000.jpg              # Video frame #0
│       ├── frame_0000_annotated.jpg    # Video frame #0 annotated
│       └── ...
└── reports/
    └── {report_id}.{html|pdf|json}    # Generated report
```

### Backup Strategy

1. **Database** (PostgreSQL):
   ```bash
   docker compose exec db pg_dump -U marinevision -d marinevision > backup.sql
   ```

2. **Data files**:
   ```bash
   tar -czf data_backup.tar.gz ./data/
   ```

3. **Combined backup**:
   ```bash
   # Full backup script
   #!/bin/bash
   timestamp=$(date +%Y%m%d_%H%M%S)
   docker compose exec db pg_dump -U marinevision -d marinevision \
     > backup_${timestamp}.sql
   tar -czf data_backup_${timestamp}.tar.gz ./data/
   ```

### Restore Procedure

1. **Restore database**:
   ```bash
   docker compose exec -T db psql -U marinevision -d marinevision < backup.sql
   ```

2. **Restore data files**:
   ```bash
   tar -xzf data_backup.tar.gz
   ```

---

## Production Deployment

### Recommendations

1. **Environment variables**:
   - Set `MARINEVISION_API_KEY` for integration security
   - Configure `MARINEVISION_DOCKYARDOS_API_URL` if using ticket push
   - Set `MARINEVISION_ALLOW_EXTERNAL_FETCH=true` only if needed (SSRF risk)
   - Use strong credentials for PostgreSQL

2. **Database**:
   - Use managed PostgreSQL (AWS RDS, Azure Database, etc.) for HA
   - Enable automated backups
   - Use connection pooling (PgBouncer) for high concurrency

3. **Reverse Proxy**:
   - Terminate SSL/TLS at nginx or ALB/CloudFront
   - Set `X-Forwarded-Proto`, `X-Real-IP`, `X-Forwarded-For` headers
   - Rate limit at proxy level (WAF rules)

4. **Storage**:
   - Use S3/GCS/Azure Blob for persistent uploads (modify `StorageService`)
   - Implement lifecycle policies to archive old inspections
   - Sync replicas across availability zones

5. **Container Registry**:
   ```bash
   # Build and push images to private registry
   docker build -t registry.example.com/marinevision-api:latest backend/
   docker build -t registry.example.com/marinevision-frontend:latest frontend/
   
   docker push registry.example.com/marinevision-api:latest
   docker push registry.example.com/marinevision-frontend:latest
   ```

6. **Kubernetes Deployment** (example):
   ```yaml
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: marinevision-api
   spec:
     replicas: 2
     selector:
       matchLabels:
         app: marinevision-api
     template:
       metadata:
         labels:
           app: marinevision-api
       spec:
         containers:
         - name: api
           image: registry.example.com/marinevision-api:latest
           ports:
           - containerPort: 8000
           env:
           - name: MARINEVISION_DATABASE_URL
             valueFrom:
               secretKeyRef:
                 name: marinevision-secrets
                 key: database-url
           livenessProbe:
             httpGet:
               path: /healthz
               port: 8000
             initialDelaySeconds: 10
             periodSeconds: 30
   ```

---

## Edge Deployment

MarineVision supports deployment on edge devices (Jetson, Raspberry Pi) for on-site processing without internet dependency.

### Jetson (TensorRT)

1. **Export model to TensorRT**:
   ```bash
   cd ml
   python export/export_edge.py --half --format torchscript
   ```

2. **Deploy on Jetson**:
   ```bash
   # Copy backend + model to Jetson
   scp -r backend/ marinevision@jetson:/opt/marinevision/
   scp ml/weights/marinevision.pt marinevision@jetson:/opt/marinevision/
   
   # Install on Jetson (Python 3.10+)
   pip install -r requirements.txt
   
   # Run with TensorRT
   MARINEVISION_DETECTOR_BACKEND=yolo \
   MARINEVISION_YOLO_WEIGHTS_PATH=/opt/marinevision/marinevision.pt \
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

3. **Configuration**:
   - Use `MARINEVISION_VIDEO_MAX_FRAMES=30` (reduce processing)
   - Set `MARINEVISION_CONFIDENCE_THRESHOLD=0.5` (higher threshold for edge)
   - Use `MARINEVISION_DATABASE_URL=sqlite:///./marinevision.db` (local SQLite)

### Raspberry Pi (NCNN)

1. **Export model to NCNN**:
   ```bash
   cd ml
   python export/export_edge.py --format onnx
   # Use third-party ONNX→NCNN converter
   ```

2. **Deploy on Raspberry Pi**:
   ```bash
   # Minimal dependencies on RPi 4+
   pip install numpy opencv-python-headless pydantic fastapi uvicorn
   
   # Set detector to classical (NCNN support in roadmap)
   MARINEVISION_DETECTOR_BACKEND=classical \
   MARINEVISION_VIDEO_MAX_FRAMES=10 \
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

3. **Network Sync**:
   - Process locally
   - Sync completed inspections to cloud via periodic API calls
   - Cache external asset data locally

### Performance & Scaling

#### API Performance

- **Concurrency**: uvicorn default workers × CPU count
- **Tuning**:
  ```bash
  uvicorn app.main:app \
    --host 0.0.0.0 --port 8000 \
    --workers 4 \
    --loop uvloop \
    --http httptools
  ```

- **Monitoring**: Expose metrics at `/metrics` (optional Prometheus integration)

#### Vision Engine Performance

| Scenario | Config | Latency |
|---|---|---|
| Small image, classical | backend=classical, confidence=0.35 | 500ms–2s |
| Large video, YOLO | backend=yolo, max_frames=120, sample_fps=1.0 | 30–60s |
| Jetson (TensorRT) | Optimized weights, confidence=0.5 | 2–10s per frame |

#### Database Scaling

- **Indexing**: Existing on `status`, `severity`, `created_at`
- **Partitioning**: Consider partitioning `detections` by `inspection_id` (time-series)
- **Connection pooling**: PgBouncer `max_client_conn=1000`, `default_pool_size=25`

---

## Troubleshooting

### API won't start

```bash
# Check logs
docker compose logs api

# Verify database connection
docker compose exec api python -c \
  "from sqlalchemy import create_engine; \
  engine = create_engine(os.getenv('MARINEVISION_DATABASE_URL')); \
  print(engine.execute('SELECT 1'))"
```

### Processing hangs or fails

```bash
# Check background task logs
docker compose logs api | grep "process_inspection"

# Manually retry inspection
docker compose exec api python -c \
  "from app.services.inspection_service import process_inspection; \
  process_inspection('INSPECTION_ID')"
```

### Database connection pool exhausted

Increase `PgBouncer` pool size or tune in `backend/app/core/config.py`:

```python
# SQLAlchemy engine config
create_engine(
    DATABASE_URL,
    pool_size=20,           # Increase from default 5
    max_overflow=10,        # Allow overflow connections
    pool_pre_ping=True,     # Test connection before use
)
```

### Out of disk space

```bash
# Check data directory
du -sh ./data/

# Clean old inspections
docker compose exec api python -c \
  "from app.services.inspection_service import cleanup_old; \
  cleanup_old(days=30)"  # (if cleanup method implemented)
```

### High latency on video processing

1. Reduce `MARINEVISION_VIDEO_MAX_FRAMES` (process fewer frames)
2. Increase `MARINEVISION_VIDEO_SAMPLE_FPS` (e.g., 0.5 = 1 frame every 2 seconds)
3. Reduce `MARINEVISION_CONFIDENCE_THRESHOLD` (skip low-confidence detections early)

---

## Monitoring & Logging

### Application Logs

Structured logging configured in `app/core/logging.py`:

```python
import logging
logger = logging.getLogger(__name__)
logger.info("Inspection processed", extra={"inspection_id": id, "backend": backend})
```

All logs include timestamp, level, module, and context.

### Health Checks

```bash
# Container health
docker compose ps

# Detailed health
curl http://localhost:8001/healthz
# Response: {"status": "ok", "backend": "classical", "version": "1.0.0"}
```

### Metrics (Optional Prometheus Integration)

Add to `backend/requirements.txt`:

```
prometheus-fastapi-instrumentator
```

Then in `app/main.py`:

```python
from prometheus_fastapi_instrumentator import Instrumentator
Instrumentator().instrument(app).expose(app)
```

Metrics available at `http://localhost:8001/metrics`.

---

## Upgrade & Maintenance

### Upgrade from Previous Version

1. **Backup**:
   ```bash
   docker compose exec db pg_dump -U marinevision -d marinevision > backup.sql
   tar -czf data_backup.tar.gz ./data/
   ```

2. **Pull latest**:
   ```bash
   git pull origin main
   ```

3. **Rebuild and restart**:
   ```bash
   docker compose up --build -d
   docker compose exec api alembic upgrade head
   ```

4. **Verify**:
   ```bash
   docker compose logs api | tail -50
   curl http://localhost:8001/healthz
   ```

### Regular Maintenance

- **Weekly**: Check disk usage, review error logs
- **Monthly**: Prune old Docker images, archive old inspections
- **Quarterly**: Test backup/restore procedures, security audit

---

## Security Checklist

- [ ] Change default PostgreSQL credentials
- [ ] Set `MARINEVISION_API_KEY` (enable integration security)
- [ ] Use HTTPS/TLS in production (reverse proxy)
- [ ] Limit CORS origins to trusted domains
- [ ] Enable `MARINEVISION_ALLOW_EXTERNAL_FETCH` only if needed
- [ ] Rotate API keys periodically
- [ ] Monitor disk usage (data directory can grow)
- [ ] Implement log rotation and archival
- [ ] Restrict network access to database (internal only)
- [ ] Run API as non-root user (Dockerfile already does this)

---

See [README.md](../README.md) for quickstart and [docs/API.md](API.md) for endpoint reference.
