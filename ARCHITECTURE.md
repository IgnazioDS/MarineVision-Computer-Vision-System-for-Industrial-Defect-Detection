# MarineVision — System Contract (v1)

**This document is binding.** Every module is built against it. If an implementation and
this document disagree, the implementation is wrong. It exists so that independent build
agents produce code that composes without drift.

MarineVision is a computer-vision inspection system for shipyards and industrial plants:
it ingests images/video of machinery, detects defects (corrosion, cracks, leaks, missing
bolts, damaged components, cable disorder, safety hazards, surface wear), classifies
severity, produces inspection reports, stores visual inspection history, and integrates
with **DockyardOS** (sibling project) as an inspection module.

## 1. Repository layout

```
MarineVision/
├── ARCHITECTURE.md                  (this file)
├── README.md
├── docker-compose.yml
├── .gitignore  .env.example
├── backend/
│   ├── requirements.txt  requirements-dev.txt  requirements-ml.txt
│   ├── pyproject.toml               (pytest + coverage config only)
│   ├── Dockerfile  .dockerignore
│   ├── alembic.ini  alembic/        (env.py + versions/)
│   ├── app/
│   │   ├── __init__.py  main.py
│   │   ├── core/    config.py  logging.py  envelope.py  errors.py  ratelimit.py
│   │   ├── db/      base.py  session.py
│   │   ├── models/  __init__.py  enums.py  asset.py  inspection.py  media.py  detection.py  report.py
│   │   ├── schemas/ __init__.py  asset.py  inspection.py  detection.py  media.py  report.py  stats.py  integration.py
│   │   ├── repositories/  __init__.py  asset_repo.py  inspection_repo.py  media_repo.py  detection_repo.py  report_repo.py  stats_repo.py
│   │   ├── services/  storage_service.py  inspection_service.py  report_service.py  dockyardos_client.py  integration_service.py
│   │   │   └── report_renderers/  __init__.py  html_renderer.py  pdf_renderer.py  json_renderer.py
│   │   ├── templates/ report.html.j2
│   │   ├── api/  __init__.py  deps.py
│   │   │   └── v1/  __init__.py  router.py  health.py  assets.py  inspections.py  media.py  reports.py  stats.py  integration.py
│   │   └── vision/  __init__.py  types.py  errors.py  preprocess.py  severity.py  annotate.py  video.py  engine.py
│   │       └── detectors/  __init__.py  base.py  classical.py  yolo.py  registry.py
│   └── tests/   conftest.py  helpers/images.py  unit/...  integration/...
├── frontend/    (Vite + React 18 + TypeScript; see §12)
├── ml/          README.md  dataset.yaml  training/train.py  training/validate.py  export/export_edge.py  weights/.gitkeep
└── docs/        API.md  DEPLOYMENT.md  DOCKYARDOS_INTEGRATION.md
```

## 2. Stack & runtime

- Python **3.12** (`/opt/homebrew/bin/python3.12` locally), FastAPI, SQLAlchemy 2.x,
  Alembic, pydantic v2 + pydantic-settings, OpenCV (`opencv-python-headless`), numpy,
  Jinja2, reportlab, slowapi (rate limiting), httpx, `psycopg[binary]`.
- ML extras (**requirements-ml.txt only**, never imported at module top level in `app/`):
  `ultralytics`, `torch`, `torchvision`.
- Dev: pytest, pytest-cov, ruff.
- Frontend: Vite, React 18, TypeScript, react-router-dom v6, recharts, vitest,
  @testing-library/react, jsdom. **No CSS framework** — hand-rolled design system in
  `src/index.css` (CSS custom properties).
- DB: PostgreSQL 16 in docker-compose; SQLite for local dev default and tests.
- Ports: API **8001** on host (DockyardOS owns 8000), frontend dev **5173**,
  frontend docker **3001**.

## 3. Conventions (binding, all modules)

1. **Envelope**: every `/api/v1` endpoint returns
   `{"success": bool, "data": ..., "error": str|null, "meta": obj|null}` via
   `app/core/envelope.py` helpers `ok(data=None, meta=None, status_code=200)` and
   `fail(message, status_code)` (both return `JSONResponse`, run `jsonable_encoder`).
   Errors use real HTTP codes (404/409/413/422/429/500) with the envelope body.
   `GET /healthz` is the only non-envelope endpoint.
2. **Repository pattern**: routes never touch SQLAlchemy queries directly; they call
   repositories (§8) through services or directly for simple CRUD.
3. **Immutability**: value objects are frozen dataclasses; pure functions never mutate
   inputs (e.g. `annotate()` copies the image). ORM rows are the pragmatic exception.
4. **Errors**: no bare `except: pass`. Log with `logging` (server detail), return
   user-friendly envelope messages (no stack traces / internal paths to clients).
5. **Validation**: all external input through pydantic schemas; file uploads validated
   for extension and size; integration inputs validated hard (§11).
6. **Size limits**: files < 800 lines (target 200–400), functions < 50 lines, nesting ≤ 4.
7. **No hardcoded secrets**; config via `Settings` only.
8. **Timestamps**: timezone-aware UTC (`datetime.now(timezone.utc)`), DB columns
   `DateTime(timezone=True)`.
9. **Type hints everywhere.** Tests for everything (target ≥80% coverage on `app/`).
10. The repo path contains spaces/colon/em-dash — **always quote paths** in shell commands.

## 4. Backend config — `app/core/config.py`

`class Settings(BaseSettings)`, env prefix `MARINEVISION_`, `.env` file supported,
`get_settings()` wrapped in `functools.lru_cache` (tests call `get_settings.cache_clear()`).

| field | type | default |
|---|---|---|
| `database_url` | str | `sqlite:///./data/marinevision.db` |
| `data_dir` | str | `./data` |
| `detector_backend` | str | `auto` (`auto`\|`yolo`\|`classical`) |
| `yolo_weights_path` | str | `./ml/weights/marinevision.pt` |
| `confidence_threshold` | float | `0.35` |
| `video_sample_fps` | float | `1.0` |
| `video_max_frames` | int | `120` |
| `max_upload_mb` | int | `100` |
| `api_key` | str | `""` (integration endpoints → 503 when empty) |
| `allow_external_fetch` | bool | `False` (gates `image_url` ingestion, §11) |
| `dockyardos_api_url` | str | `""` (outbound ticket push disabled when empty) |
| `dockyardos_timeout_seconds` | float | `10.0` |
| `cors_origins` | str | `http://localhost:5173,http://localhost:3001` (comma-separated) |
| `rate_limit` | str | `120/minute` |
| `auto_create_tables` | bool | `True` |

## 5. Enums — `app/models/enums.py` (all `class X(str, Enum)`, lowercase values)

- `Severity`: `critical | high | medium | low`. Ordering helper
  `SEVERITY_ORDER = {"critical": 3, "high": 2, "medium": 1, "low": 0}`.
- `InspectionStatus`: `pending | processing | completed | failed`
- `SourceType`: `image | video`
- `MediaKind`: `original | annotated | frame | frame_annotated`
- `ReportFormat`: `html | pdf | json`
- `DefectClass`: `corrosion | crack | leak | missing_bolt | damaged_component |
  cable_disorder | safety_hazard | surface_wear`
- `AssetType`: `vessel | crane | pipeline | engine | pump | generator |
  electrical_panel | hull | deck_equipment | other`

Canonical class index order (YOLO `dataset.yaml` must match): 0 corrosion, 1 crack,
2 leak, 3 missing_bolt, 4 damaged_component, 5 cable_disorder, 6 safety_hazard,
7 surface_wear.

## 6. Database schema (SQLAlchemy models; `Base` in `app/db/base.py`)

All PKs: `String(36)`, `default=lambda: str(uuid4())`. All FKs `ondelete="CASCADE"`
with `cascade="all, delete-orphan"` on relationships. Enum-valued columns stored as
`String` (values from §5).

- **assets**: `id`, `name` (String(255), indexed), `asset_type`, `location` (default `""`),
  `description` (Text, default `""`), `external_id` (String(64), nullable, unique —
  DockyardOS asset slug e.g. `engine-01`), `created_at`, `updated_at`.
- **inspections**: `id`, `asset_id` FK, `title` (String(255)), `notes` (Text default `""`),
  `status` (default `pending`, indexed), `source_type`, `detector_backend` (default `""`),
  `external_ref` (String(128), nullable, unique — integration correlation id),
  `error_message` (Text, default `""`), `summary` (JSON, nullable), `created_at` (indexed),
  `started_at` / `completed_at` (nullable).
- **media**: `id`, `inspection_id` FK, `kind`, `file_path` (relative to `data_dir`),
  `frame_index` (Integer, nullable — None for single images), `width`, `height`, `created_at`.
- **detections**: `id`, `inspection_id` FK (indexed), `media_id` FK (the **original/frame**
  media row the detection belongs to), `defect_class`, `confidence` (Float),
  `severity` (indexed), `bbox_x`, `bbox_y`, `bbox_w`, `bbox_h` (Float, normalized 0–1,
  top-left origin), `area_ratio` (Float), `details` (JSON, default `{}`), `created_at`.
- **reports**: `id`, `inspection_id` FK, `format`, `file_path`, `created_at`.

`inspection.summary` JSON shape (set on completion):

```json
{"total": 4, "by_severity": {"critical": 1, "high": 2, "medium": 1, "low": 0},
 "by_class": {"corrosion": 2, "crack": 1, "leak": 1},
 "max_severity": "critical", "frames_processed": 1, "backend": "classical"}
```
(`max_severity` is `null` when there are no detections; `by_class` only contains classes
with count > 0; `by_severity` always contains all four keys.)

## 7. Pydantic schemas — `app/schemas/` (v2, `model_config = ConfigDict(from_attributes=True)` on Out models)

- `AssetCreate` (name 1–255 required, asset_type: AssetType default `other`, location="",
  description="", external_id: str|None), `AssetUpdate` (all optional, ≥1 field),
  `AssetOut` (all columns).
- `InspectionOut`: id, asset_id, title, notes, status, source_type, detector_backend,
  external_ref, error_message, summary, created_at, started_at, completed_at,
  plus `asset: AssetOut | None`.
- `InspectionDetailOut`: `InspectionOut` fields + `detections: list[DetectionOut]` +
  `media: list[MediaOut]`.
- `DetectionOut`: id, inspection_id, media_id, defect_class, confidence, severity,
  bbox_x, bbox_y, bbox_w, bbox_h, area_ratio, details, created_at.
- `MediaOut`: id, inspection_id, kind, frame_index, width, height, created_at
  (NOT file_path — clients use `/api/v1/media/{id}/file`).
- `ReportOut`: id, inspection_id, format, created_at.
- `ReportCreate`: `{format: ReportFormat}`.
- `StatsOverviewOut`: see §10 stats shape.
- `IntegrationInspectionIn` / `IntegrationInspectionOut`: see §11.

## 8. Repositories — `app/repositories/` (constructor `def __init__(self, db: Session)`)

```python
class AssetRepository:
    def create(self, data: AssetCreate) -> Asset                     # raises DuplicateExternalIdError
    def get(self, asset_id: str) -> Asset | None
    def get_by_external_id(self, external_id: str) -> Asset | None
    def list(self, page: int, page_size: int, asset_type: str | None = None,
             search: str | None = None) -> tuple[list[Asset], int]   # (items, total), name ilike search
    def update(self, asset: Asset, data: AssetUpdate) -> Asset
    def delete(self, asset: Asset) -> None

class InspectionRepository:
    def create(self, asset_id: str, title: str, notes: str, source_type: str,
               external_ref: str | None = None) -> Inspection        # status=pending
    def get(self, inspection_id: str) -> Inspection | None
    def get_by_external_ref(self, external_ref: str) -> Inspection | None
    def list(self, page: int, page_size: int, asset_id: str | None = None,
             status: str | None = None, severity: str | None = None,
             date_from: datetime | None = None, date_to: datetime | None = None,
             ) -> tuple[list[Inspection], int]                        # created_at desc; severity filters summary max_severity
    def mark_processing(self, inspection: Inspection, backend: str) -> Inspection
    def mark_completed(self, inspection: Inspection, summary: dict) -> Inspection
    def mark_failed(self, inspection: Inspection, error_message: str) -> Inspection
    def delete(self, inspection: Inspection) -> None

class MediaRepository:
    def create(self, inspection_id: str, kind: str, file_path: str, width: int,
               height: int, frame_index: int | None = None) -> Media
    def get(self, media_id: str) -> Media | None
    def list_for_inspection(self, inspection_id: str) -> list[Media]

class DetectionRepository:
    def bulk_create(self, inspection_id: str, media_id: str,
                    processed: Sequence[ProcessedDetection]) -> list[Detection]
    def list_for_inspection(self, inspection_id: str,
                            severity: str | None = None) -> list[Detection]

class ReportRepository:
    def create(self, inspection_id: str, format: str, file_path: str) -> Report
    def get(self, report_id: str) -> Report | None
    def list(self, page: int, page_size: int,
             inspection_id: str | None = None) -> tuple[list[Report], int]

class StatsRepository:
    def overview(self) -> dict    # exact shape in §10
```

Domain errors in `app/core/errors.py`: `MarineVisionError(Exception)`,
`NotFoundError`, `DuplicateExternalIdError`, `InvalidUploadError`, `ConflictError` —
API layer maps them to 404/409/413/400.

## 9. Vision engine — `app/vision/` (NO torch/ultralytics imports at module top level anywhere under `app/`)

`app/vision/types.py` — copy verbatim:

```python
@dataclass(frozen=True)
class VisionConfig:
    backend: str = "auto"
    yolo_weights_path: str = "./ml/weights/marinevision.pt"
    confidence_threshold: float = 0.35
    video_sample_fps: float = 1.0
    video_max_frames: int = 120

@dataclass(frozen=True)
class RawDetection:
    defect_class: str
    confidence: float                        # 0..1
    bbox: tuple[float, float, float, float]  # normalized (x, y, w, h), top-left origin
    details: Mapping[str, object] = field(default_factory=dict)

@dataclass(frozen=True)
class ProcessedDetection:
    defect_class: str
    confidence: float
    bbox: tuple[float, float, float, float]
    area_ratio: float                        # bbox w*h (normalized)
    severity: str
    details: Mapping[str, object]

@dataclass(frozen=True)
class FrameOutput:
    frame_index: int | None                  # None for single images
    width: int
    height: int
    detections: tuple[ProcessedDetection, ...]
    annotated_bgr: "np.ndarray"

@dataclass(frozen=True)
class EngineResult:
    source_type: str                         # "image" | "video"
    backend: str                             # backend actually used
    frames: tuple[FrameOutput, ...]
```

- `errors.py`: `class VisionError(MarineVisionError)`.
- `detectors/base.py`:
  ```python
  class DetectorBackend(Protocol):
      name: str
      def is_available(self) -> bool: ...
      def detect(self, image_bgr: np.ndarray) -> list[RawDetection]: ...
  ```
- `detectors/classical.py` — `ClassicalDetector` (`name = "classical"`, always available).
  OpenCV heuristics producing only `corrosion`, `crack`, `leak`:
  - corrosion: HSV mask (hue 5–25, sat > 80, val 40–220) → morph open/close → contours
    with area ≥ 0.5% of image → confidence from local mask density, capped at 0.85.
  - crack: gray → CLAHE → adaptive threshold → morph close → contours that are elongated
    (minAreaRect aspect > 4) and dark relative to surroundings.
  - leak: dark, saturated blobs (low V, high S) ≥ 1% area in the bottom 60% of frame,
    base confidence 0.4.
  Heuristic confidences never exceed 0.85. `details` includes `{"method": ...}`.
- `detectors/yolo.py` — `YoloDetector` (`name = "yolo"`). `ultralytics` imported **inside
  methods only**. `is_available()`: import succeeds AND weights file exists. Maps model
  class names through `DEFECT_ALIASES` (identity for canonical names + aliases like
  `rust→corrosion`, `oil_leak→leak`, `bolt_missing→missing_bolt`); unmapped → skipped.
- `detectors/registry.py` — `resolve_backend(config: VisionConfig) -> DetectorBackend`:
  `auto` → yolo if available else classical; explicit `yolo`/`classical` → that backend or
  `VisionError` if unavailable.
- `preprocess.py`: `load_image_bgr(path: str) -> np.ndarray` (raises `VisionError` on
  unreadable), `resize_max(image, max_side=1920) -> np.ndarray` (returns new array).
- `severity.py` (pure):
  ```python
  CLASS_WEIGHTS = {"leak": 1.0, "crack": 0.95, "safety_hazard": 0.95,
                   "missing_bolt": 0.9, "damaged_component": 0.85, "corrosion": 0.7,
                   "cable_disorder": 0.6, "surface_wear": 0.5}   # unknown class → 0.7
  def severity_score(defect_class, confidence, area_ratio) -> float:
      # CLASS_WEIGHTS[class] * confidence * (1.0 + min(area_ratio, 0.5))
  def severity_for(score: float) -> str:
      # >= 0.75 critical, >= 0.55 high, >= 0.35 medium, else low
  def max_severity(severities: Iterable[str]) -> str | None
  ```
- `annotate.py`: `SEVERITY_COLORS_BGR = {"critical": (77, 72, 229), "high": (21, 107, 247),
  "medium": (61, 197, 255), "low": (88, 167, 70)}` (hex #E5484D/#F76B15/#FFC53D/#46A758).
  `annotate(image_bgr, detections: Sequence[ProcessedDetection]) -> np.ndarray` — copies,
  draws rectangles + `"{class} {severity} {conf:.0%}"` labels.
- `video.py`: `sample_frames(path, sample_fps, max_frames) -> Iterator[tuple[int, np.ndarray]]`
  (frame_index, frame) via `cv2.VideoCapture`; `VisionError` when unreadable.
- `engine.py`: `class VisionEngine:`
  `__init__(self, config: VisionConfig, backend: DetectorBackend | None = None)` (injectable
  for tests; None → `resolve_backend`). `process_image(path) -> EngineResult`,
  `process_video(path) -> EngineResult`. Pipeline per frame: detect → drop below
  `confidence_threshold` → compute `area_ratio = bbox_w * bbox_h` → severity → annotate.

## 10. API contract (base `/api/v1`, envelope per §3)

Rate limiting: slowapi, default limit `settings.rate_limit` keyed by client IP; `/healthz`
exempt. 429 → envelope. CORS from settings. Global handlers: `HTTPException`,
`RequestValidationError` (422), domain errors (§8), catch-all 500 (logged, generic message).

| Endpoint | Behavior |
|---|---|
| `GET /healthz` | no envelope: `{"status": "ok", "backend": <resolved detector name>, "version": "1.0.0"}` |
| `GET /api/v1/assets` | query `page=1`, `page_size=20` (max 100), `asset_type?`, `search?` → list[AssetOut], meta `{total, page, page_size}` |
| `POST /api/v1/assets` | `AssetCreate` → 201; 409 duplicate `external_id` |
| `GET /api/v1/assets/{id}` | AssetOut or 404 |
| `PATCH /api/v1/assets/{id}` | `AssetUpdate` → AssetOut |
| `DELETE /api/v1/assets/{id}` | 200 `{"deleted": true}`; cascades inspections + their files |
| `POST /api/v1/inspections` | **multipart form**: `file` (required), `asset_id` (required), `title?` (default: filename), `notes?` → 201 InspectionOut (pending); 404 unknown asset; 400 bad extension (images: jpg/jpeg/png/bmp/webp, video: mp4/avi/mov/mkv); 413 > `max_upload_mb`; schedules FastAPI `BackgroundTasks` processing |
| `GET /api/v1/inspections` | `page`, `page_size`, `asset_id?`, `status?`, `severity?`, `date_from?`, `date_to?` (ISO) → list[InspectionOut] created_at desc |
| `GET /api/v1/inspections/{id}` | InspectionDetailOut or 404 |
| `DELETE /api/v1/inspections/{id}` | 200; deletes rows + stored files |
| `GET /api/v1/inspections/{id}/detections` | `severity?` → list[DetectionOut] |
| `POST /api/v1/inspections/{id}/reports` | `ReportCreate` → 201 ReportOut; 409 unless status `completed` |
| `GET /api/v1/media/{id}/file` | `FileResponse` (image content-type) or 404 |
| `GET /api/v1/reports` | `page`, `page_size`, `inspection_id?` → list[ReportOut] |
| `GET /api/v1/reports/{id}/file` | `FileResponse` or 404 |
| `GET /api/v1/stats/overview` | StatsOverviewOut (shape below) |
| `POST /api/v1/integration/inspections` | header `X-API-Key`; `IntegrationInspectionIn` → **202** `{"inspection_id", "external_ref", "status"}` |
| `GET /api/v1/integration/inspections/{external_ref}` | header `X-API-Key` → `{"inspection_id", "external_ref", "status", "summary"}` |

Stats shape:

```json
{"assets_total": 0, "inspections_total": 0, "detections_total": 0,
 "inspections_by_status": {"pending":0,"processing":0,"completed":0,"failed":0},
 "detections_by_severity": {"critical":0,"high":0,"medium":0,"low":0},
 "detections_by_class": {"corrosion": 0},
 "inspections_per_day": [{"date": "2026-07-01", "count": 3}],
 "top_assets": [{"asset_id": "...", "asset_name": "...", "detections": 5, "critical": 1}]}
```
(`inspections_per_day`: last 14 days incl. today, zero-filled. `top_assets`: top 5 by
detection count. `detections_by_class`: only non-zero classes.)

Router modules each expose `router`; `app/api/v1/router.py` aggregates ALL of them
(assets, inspections, media, reports, stats, integration) — health is included by
`main.py` at app root. `app/api/deps.py`: `get_db()` yield-session dependency,
`require_api_key()` dependency (401 mismatch, 503 when `settings.api_key` empty).

## 11. Processing flow, storage, reports, DockyardOS integration

**StorageService** (`app/services/storage_service.py`, constructed with `data_dir: str`):
`save_bytes(rel_path, data) -> str`, `save_image_bgr(rel_path, image) -> str`
(`cv2.imwrite`), `absolute(rel_path) -> Path` (resolved path MUST stay under data_dir —
raise `MarineVisionError` on traversal), `delete_tree(rel_dir)`. DB `file_path` values
are **relative** to `data_dir`. Layout: uploads `uploads/{inspection_id}/original.{ext}`,
derived `derived/{inspection_id}/annotated.jpg` or `frame_{i:04d}.jpg` +
`frame_{i:04d}_annotated.jpg`, reports `reports/{report_id}.{ext}`.

**InspectionService** (`app/services/inspection_service.py`):
- `create_inspection(db, asset_id, filename, file_bytes, title, notes,
  external_ref=None) -> Inspection` — validates extension/size, stores original, creates
  inspection + media(kind=original, width/height 0 for video).
- `process_inspection(inspection_id: str) -> None` — background-task entrypoint; creates
  its **own session** (`SessionLocal()`); mark processing → `VisionEngine` from settings →
  process image/video → save annotated media (+ per-frame originals for video) →
  `DetectionRepository.bulk_create` per frame (media_id = the frame/original media row) →
  `build_summary(frames, backend) -> dict` (pure, §6 shape) → mark completed →
  best-effort DockyardOS push → best-effort integration callback. Exceptions → mark
  failed + `logger.exception`; never propagate.

**Reports** (`app/services/report_service.py` + `report_renderers/`):
`generate_report(db, inspection, fmt) -> Report`. HTML: Jinja2
`app/templates/report.html.j2`, self-contained (inline CSS, base64-embedded annotated
images), summary stats, severity-colored detection table, asset metadata, timestamps.
PDF: reportlab (title block, summary table, detections table, first annotated image, ≤4
frame images). JSON: full inspection + detections + summary dump.

**DockyardOS outbound** (`app/services/dockyardos_client.py`):
`push_ticket_for_inspection(inspection, asset, summary) -> bool`. Fires only when
`settings.dockyardos_api_url` is set AND `asset.external_id` is set AND
`summary["max_severity"] in {"critical", "high"}`. POST
`{url}/api/v1/tickets` JSON matching DockyardOS `TicketCreate`:
`{"asset_id": asset.external_id, "title": "[MarineVision] {SEVERITY}: {top defect class}
detected on {asset.name}", "description": <summary counts + inspection id>, "severity":
mapped}` — severity map: critical→critical, high→high, medium→warning, low→info.
httpx, `settings.dockyardos_timeout_seconds`; on ANY failure log warning and return
False (never raise into the pipeline).

**Integration inbound** (`app/services/integration_service.py` + `api/v1/integration.py`):
`IntegrationInspectionIn`: `external_ref` (1–128, required, unique — 409 on reuse),
`asset_external_id: str|None`, `asset_name: str|None`, `asset_type: AssetType = other`,
`image_base64: str|None`, `image_url: str|None`, `callback_url: str|None`.
Rules: exactly ONE of `image_base64`/`image_url` (else 422). Asset resolution: by
`asset_external_id` first; create (name = asset_name or external_id) when missing;
422 when neither identifier given. `image_url` allowed only when
`settings.allow_external_fetch` (else 400); scheme http/https only; **SSRF guard**:
resolve hostname, reject loopback/private/link-local ranges (`ipaddress` module); size
cap `max_upload_mb`. Same base64 size cap. Callback (also SSRF-guarded, best-effort):
POST `callback_url` JSON `{"external_ref", "inspection_id", "status", "summary"}` after
completion/failure.

## 12. Frontend contract (`frontend/`)

Vite + React 18 + TS. Dev proxy: `/api` and `/healthz` → `http://localhost:8001`.
Dark industrial theme via CSS custom properties in `src/index.css`: bg `#0B1116`,
panel `#111A22`, border `#1F2B36`, text `#E6EDF3`, muted `#8B98A5`, accent `#22B8CF`;
severity: critical `#E5484D`, high `#F76B15`, medium `#FFC53D`, low `#46A758`.

- `src/api/client.ts`: `request<T>(path, init?) -> Promise<{data: T, meta}>` — unwraps
  envelope, throws `ApiError(message, status)` on `success=false`/network failure.
- `src/api/endpoints.ts`: typed fns — `listAssets`, `createAsset`, `updateAsset`,
  `deleteAsset`, `listInspections(filters)`, `getInspection`, `createInspection(formData)`,
  `deleteInspection`, `listDetections`, `createReport`, `listReports`, `getStats`,
  `mediaFileUrl(id)`, `reportFileUrl(id)`.
- `src/types.ts`: mirrors §7 schemas (`Severity`, `InspectionStatus`, `Asset`,
  `Inspection`, `InspectionDetail`, `Detection`, `Media`, `Report`, `StatsOverview`).
- Components: `Layout` (sidebar nav + header), `SeverityBadge`, `StatusBadge`, `StatCard`,
  `FileDropzone` (drag-drop + file picker, accept images/video), `BBoxImage` (image with
  scaled bounding-box overlays + hover tooltips, toggle raw/annotated), `Pagination`,
  `EmptyState`, `Spinner`, `ErrorBanner`, `ConfirmDialog`.
- Pages (react-router): `/` **Dashboard** (stat cards, severity distribution chart,
  inspections-per-day bar chart — recharts, recent inspections table);
  `/inspections` list with filter bar + pagination; `/inspections/new` upload flow
  (dropzone, asset select with inline quick-create, submit → navigate to detail);
  `/inspections/:id` detail (poll every 2.5 s while pending/processing; BBoxImage;
  frame strip for videos; detections table; report buttons html/pdf/json; failure banner
  with error message); `/assets` CRUD (table + modal form); `/reports` list + download.
- Every page: loading / error / empty states.
- Tests (vitest, jsdom): client envelope unwrap + error path, SeverityBadge, BBoxImage
  scaling math, Dashboard smoke with mocked fetch.
- Scripts: `dev`, `build` (tsc && vite build), `test` (vitest run), `typecheck`.

## 13. ML tooling (`ml/` — requires requirements-ml.txt; NEVER imported by backend)

- `dataset.yaml`: YOLO dataset config, 8 classes in canonical index order (§5).
- `training/train.py`: argparse CLI (`--data`, `--model yolov8n.pt`, `--epochs 100`,
  `--imgsz 640`, `--batch 16`, `--device`, `--out ml/weights/marinevision.pt`) wrapping
  `ultralytics.YOLO(...).train`; copies best weights to `--out`.
- `training/validate.py`: runs val, prints per-class mAP table.
- `export/export_edge.py`: export ONNX (`--half` flag) + notes for TensorRT (Jetson) and
  NCNN (Raspberry Pi).
- `ml/README.md`: labeling workflow (CVAT/Roboflow), directory layout, training +
  deployment-to-backend instructions (`MARINEVISION_DETECTOR_BACKEND=yolo`).

## 14. Testing contract (backend)

- Config in `backend/pyproject.toml`: `[tool.pytest.ini_options]` `pythonpath=["."]`,
  `testpaths=["tests"]`; coverage `--cov=app --cov-fail-under=80`; omit
  `app/vision/detectors/yolo.py` from coverage (needs ultralytics).
- `tests/conftest.py` fixtures: `tmp_data_dir`; env overrides via `monkeypatch.setenv` +
  `get_settings.cache_clear()`; SQLite engine on a tmp **file** (`check_same_thread=False`)
  + `Base.metadata.create_all`; `db_session`; `client` = `TestClient(app)` built WITHOUT
  context manager, `get_db` overridden.
- `tests/helpers/images.py`: synthetic numpy BGR builders — `clean_plate_image()`,
  `rust_patch_image()` (rust-colored blob on gray), `cracked_plate_image()` (thin dark
  jagged line), `encode_jpg(image) -> bytes`.
- End-to-end API test: POST inspection with synthetic rust JPEG, classical backend →
  TestClient runs background tasks synchronously after response → assert completed,
  ≥1 corrosion detection, annotated media exists, summary populated. Integration API
  tested with base64 image + mocked callback (monkeypatch httpx).
- Vision unit tests use a `FakeDetector` implementing the protocol; classical detector
  tested against synthetic images (rust → corrosion found; clean plate → no detections).

## 15. Deployment

`docker-compose.yml` services: `db` (postgres:16-alpine, POSTGRES_USER/PASSWORD/DB
`marinevision`, volume, healthcheck), `api` (build `backend/`, env
`MARINEVISION_DATABASE_URL=postgresql+psycopg://marinevision:marinevision@db:5432/marinevision`,
port **8001:8000**, volume `./data:/app/data`, depends_on db healthy), `frontend`
(build `frontend/`, nginx serving static build + proxying `/api` and `/healthz` to
`api:8000`, port **3001:80**). `backend/Dockerfile`: python:3.12-slim, non-root user,
core requirements only (ML extras via build-arg `INSTALL_ML=false`), uvicorn
`app.main:app --host 0.0.0.0 --port 8000`. Alembic: `alembic upgrade head` documented;
dev relies on `auto_create_tables`.

## 16. Build-agent file ownership (build-time only)

| Agent | Owns |
|---|---|
| core | backend/{requirements*.txt, pyproject.toml}, app/{__init__,main}.py, app/core/*, app/db/*, app/api/{__init__,deps}.py, app/api/v1/{__init__,health}.py, initial app/api/v1/router.py (health-only), tests/conftest.py, tests/unit/test_{config,envelope,health}.py |
| data | app/models/*, app/schemas/*, app/repositories/*, alembic.ini, alembic/, tests/unit/test_{models,repositories,schemas}.py |
| vision | app/vision/**, tests/helpers/images.py, tests/unit/vision/* |
| frontend | frontend/** except Dockerfile/nginx.conf |
| ml | ml/** |
| deploy-docs | docker-compose.yml, backend/Dockerfile, backend/.dockerignore, frontend/Dockerfile, frontend/nginx.conf, README.md, docs/* |
| api-main (wave 2) | app/services/{storage,inspection}_service.py, app/api/v1/{assets,inspections,media,stats}.py, FINAL app/api/v1/router.py, related tests |
| api-reports-integration (wave 2) | app/services/{report_service,dockyardos_client,integration_service}.py, app/services/report_renderers/*, app/templates/*, app/api/v1/{reports,integration}.py, related tests |
