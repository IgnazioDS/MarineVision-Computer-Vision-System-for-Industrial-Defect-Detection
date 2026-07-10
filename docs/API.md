# MarineVision API Reference

Base URL: `/api/v1`

All endpoints (except `/healthz`) return an **envelope response** with structure:

```json
{
  "success": true|false,
  "data": {...} | null,
  "error": "message" | null,
  "meta": {...} | null
}
```

- **success**: boolean indicating request success
- **data**: response payload (null on error)
- **error**: user-friendly error message (null on success)
- **meta**: optional pagination/metadata

## Health Check

### GET /healthz

Health check endpoint (no envelope). Used by load balancers and container orchestration.

**Response** (200):
```json
{
  "status": "ok",
  "backend": "classical|yolo|auto",
  "version": "1.0.0"
}
```

**Notes**:
- No rate limiting
- Useful for container health probes
- `backend` field shows resolved detector name

---

## Assets

Asset represents a physical entity being inspected (vessel, crane, engine, etc.).

### POST /assets

Create a new asset.

**Request**:
```json
{
  "name": "Engine A1",
  "asset_type": "engine",
  "location": "Starboard deck",
  "description": "Main propulsion engine",
  "external_id": "engine-01"
}
```

**Parameters**:
- `name` (string, required, 1–255 chars)
- `asset_type` (enum, optional, default: `other`): `vessel|crane|pipeline|engine|pump|generator|electrical_panel|hull|deck_equipment|other`
- `location` (string, optional, default: `""`)
- `description` (string, optional, default: `""`)
- `external_id` (string, optional, unique): DockyardOS asset slug (e.g., `engine-01`)

**Response** (201):
```json
{
  "success": true,
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "Engine A1",
    "asset_type": "engine",
    "location": "Starboard deck",
    "description": "Main propulsion engine",
    "external_id": "engine-01",
    "created_at": "2026-07-10T14:30:00+00:00",
    "updated_at": "2026-07-10T14:30:00+00:00"
  }
}
```

**Error** (409):
```json
{
  "success": false,
  "data": null,
  "error": "Asset with external_id 'engine-01' already exists"
}
```

---

### GET /assets

List assets with pagination and filtering.

**Query Parameters**:
- `page` (int, default: 1): page number
- `page_size` (int, default: 20, max: 100): items per page
- `asset_type` (enum, optional): filter by type
- `search` (string, optional): filter by name (case-insensitive substring)

**Response** (200):
```json
{
  "success": true,
  "data": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "Engine A1",
      "asset_type": "engine",
      "location": "Starboard deck",
      "description": "Main propulsion engine",
      "external_id": "engine-01",
      "created_at": "2026-07-10T14:30:00+00:00",
      "updated_at": "2026-07-10T14:30:00+00:00"
    }
  ],
  "meta": {
    "total": 15,
    "page": 1,
    "page_size": 20
  }
}
```

---

### GET /assets/{id}

Get a single asset by ID.

**Path Parameters**:
- `id` (string): asset UUID

**Response** (200):
```json
{
  "success": true,
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "Engine A1",
    "asset_type": "engine",
    "location": "Starboard deck",
    "description": "Main propulsion engine",
    "external_id": "engine-01",
    "created_at": "2026-07-10T14:30:00+00:00",
    "updated_at": "2026-07-10T14:30:00+00:00"
  }
}
```

**Error** (404):
```json
{
  "success": false,
  "data": null,
  "error": "Asset not found"
}
```

---

### PATCH /assets/{id}

Update an asset. At least one field required.

**Request** (all fields optional):
```json
{
  "name": "Engine A1 - Revised",
  "location": "Port deck",
  "description": "Backup engine"
}
```

**Response** (200):
```json
{
  "success": true,
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "Engine A1 - Revised",
    "asset_type": "engine",
    "location": "Port deck",
    "description": "Backup engine",
    "external_id": "engine-01",
    "created_at": "2026-07-10T14:30:00+00:00",
    "updated_at": "2026-07-10T15:45:00+00:00"
  }
}
```

---

### DELETE /assets/{id}

Delete an asset and cascade-delete all associated inspections and their files.

**Response** (200):
```json
{
  "success": true,
  "data": {
    "deleted": true
  }
}
```

---

## Inspections

Inspection represents a single processing job (image or video upload).

### POST /inspections

Upload an image or video for inspection. Returns immediately (202) and processes in background.

**Request** (multipart/form-data):
- `file` (binary, required): image or video file
- `asset_id` (string, required): UUID of asset to inspect
- `title` (string, optional, default: filename stem)
- `notes` (string, optional)

**Supported Extensions**:
- Images: `jpg`, `jpeg`, `png`, `bmp`, `webp`
- Videos: `mp4`, `avi`, `mov`, `mkv`

**Response** (201):
```json
{
  "success": true,
  "data": {
    "id": "660e8400-e29b-41d4-a716-446655440001",
    "asset_id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "Engine inspection",
    "notes": "Routine monthly check",
    "status": "pending",
    "source_type": "image",
    "detector_backend": "",
    "external_ref": null,
    "error_message": "",
    "summary": null,
    "created_at": "2026-07-10T14:30:00+00:00",
    "started_at": null,
    "completed_at": null,
    "asset": { ... }
  }
}
```

**Errors**:
- (404): Asset not found
- (400): Invalid file extension
- (413): File size exceeds `max_upload_mb`

---

### GET /inspections

List inspections with pagination and filtering.

**Query Parameters**:
- `page` (int, default: 1): page number
- `page_size` (int, default: 20, max: 100): items per page
- `asset_id` (string, optional): filter by asset
- `status` (enum, optional): `pending|processing|completed|failed`
- `severity` (enum, optional): filter by max_severity — `critical|high|medium|low`
- `date_from` (ISO 8601, optional): filter created_at ≥ date (UTC)
- `date_to` (ISO 8601, optional): filter created_at ≤ date (UTC)

**Response** (200):
```json
{
  "success": true,
  "data": [
    {
      "id": "660e8400-e29b-41d4-a716-446655440001",
      "asset_id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "Engine inspection",
      "notes": "",
      "status": "completed",
      "source_type": "image",
      "detector_backend": "classical",
      "external_ref": null,
      "error_message": "",
      "summary": {
        "total": 3,
        "by_severity": { "critical": 1, "high": 1, "medium": 1, "low": 0 },
        "by_class": { "corrosion": 2, "crack": 1 },
        "max_severity": "critical",
        "frames_processed": 1,
        "backend": "classical"
      },
      "created_at": "2026-07-10T14:30:00+00:00",
      "started_at": "2026-07-10T14:30:05+00:00",
      "completed_at": "2026-07-10T14:31:00+00:00",
      "asset": { ... }
    }
  ],
  "meta": {
    "total": 45,
    "page": 1,
    "page_size": 20
  }
}
```

---

### GET /inspections/{id}

Get a single inspection with full details: media list and detections.

**Path Parameters**:
- `id` (string): inspection UUID

**Response** (200):
```json
{
  "success": true,
  "data": {
    "id": "660e8400-e29b-41d4-a716-446655440001",
    "asset_id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "Engine inspection",
    "notes": "",
    "status": "completed",
    "source_type": "image",
    "detector_backend": "classical",
    "external_ref": null,
    "error_message": "",
    "summary": { ... },
    "created_at": "2026-07-10T14:30:00+00:00",
    "started_at": "2026-07-10T14:30:05+00:00",
    "completed_at": "2026-07-10T14:31:00+00:00",
    "asset": { ... },
    "media": [
      {
        "id": "770e8400-e29b-41d4-a716-446655440002",
        "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
        "kind": "original",
        "frame_index": null,
        "width": 1920,
        "height": 1080,
        "created_at": "2026-07-10T14:30:00+00:00"
      },
      {
        "id": "770e8400-e29b-41d4-a716-446655440003",
        "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
        "kind": "annotated",
        "frame_index": null,
        "width": 1920,
        "height": 1080,
        "created_at": "2026-07-10T14:31:00+00:00"
      }
    ],
    "detections": [
      {
        "id": "880e8400-e29b-41d4-a716-446655440004",
        "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
        "media_id": "770e8400-e29b-41d4-a716-446655440002",
        "defect_class": "corrosion",
        "confidence": 0.82,
        "severity": "high",
        "bbox_x": 0.15,
        "bbox_y": 0.20,
        "bbox_w": 0.25,
        "bbox_h": 0.30,
        "area_ratio": 0.075,
        "details": { "method": "hsv_mask" },
        "created_at": "2026-07-10T14:31:00+00:00"
      }
    ]
  }
}
```

---

### DELETE /inspections/{id}

Delete an inspection and cascade-delete media, detections, and associated report files.

**Response** (200):
```json
{
  "success": true,
  "data": {
    "deleted": true
  }
}
```

---

## Detections

### GET /inspections/{id}/detections

Get detections for an inspection with optional severity filter.

**Query Parameters**:
- `severity` (enum, optional): filter by severity — `critical|high|medium|low`

**Response** (200):
```json
{
  "success": true,
  "data": [
    {
      "id": "880e8400-e29b-41d4-a716-446655440004",
      "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
      "media_id": "770e8400-e29b-41d4-a716-446655440002",
      "defect_class": "corrosion",
      "confidence": 0.82,
      "severity": "high",
      "bbox_x": 0.15,
      "bbox_y": 0.20,
      "bbox_w": 0.25,
      "bbox_h": 0.30,
      "area_ratio": 0.075,
      "details": { "method": "hsv_mask" },
      "created_at": "2026-07-10T14:31:00+00:00"
    }
  ]
}
```

---

## Media

### GET /media/{id}/file

Download media file (image or video frame) by ID.

**Path Parameters**:
- `id` (string): media UUID

**Response** (200):
- Content-Type: `image/jpeg`, `image/png`, etc.
- Body: raw image bytes

---

## Reports

### POST /inspections/{id}/reports

Generate a report for a completed inspection.

**Path Parameters**:
- `id` (string): inspection UUID

**Request**:
```json
{
  "format": "html|pdf|json"
}
```

**Response** (201):
```json
{
  "success": true,
  "data": {
    "id": "990e8400-e29b-41d4-a716-446655440005",
    "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
    "format": "html",
    "created_at": "2026-07-10T14:32:00+00:00"
  }
}
```

**Error** (409):
```json
{
  "success": false,
  "data": null,
  "error": "Report generation requires inspection status = completed"
}
```

---

### GET /reports

List reports with pagination and optional inspection filter.

**Query Parameters**:
- `page` (int, default: 1)
- `page_size` (int, default: 20, max: 100)
- `inspection_id` (string, optional): filter by inspection

**Response** (200):
```json
{
  "success": true,
  "data": [
    {
      "id": "990e8400-e29b-41d4-a716-446655440005",
      "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
      "format": "html",
      "created_at": "2026-07-10T14:32:00+00:00"
    }
  ],
  "meta": {
    "total": 12,
    "page": 1,
    "page_size": 20
  }
}
```

---

### GET /reports/{id}/file

Download a report file.

**Path Parameters**:
- `id` (string): report UUID

**Response** (200):
- Content-Type: `text/html`, `application/pdf`, `application/json`
- Body: report content

---

## Statistics

### GET /stats/overview

Get system-wide statistics: asset counts, inspection status breakdown, detection severity/class distribution, per-day trends, top assets.

**Response** (200):
```json
{
  "success": true,
  "data": {
    "assets_total": 5,
    "inspections_total": 23,
    "detections_total": 67,
    "inspections_by_status": {
      "pending": 2,
      "processing": 1,
      "completed": 18,
      "failed": 2
    },
    "detections_by_severity": {
      "critical": 8,
      "high": 15,
      "medium": 28,
      "low": 16
    },
    "detections_by_class": {
      "corrosion": 22,
      "crack": 18,
      "leak": 12,
      "cable_disorder": 8,
      "safety_hazard": 5,
      "missing_bolt": 2
    },
    "inspections_per_day": [
      { "date": "2026-07-09", "count": 2 },
      { "date": "2026-07-10", "count": 3 }
    ],
    "top_assets": [
      {
        "asset_id": "550e8400-e29b-41d4-a716-446655440000",
        "asset_name": "Engine A1",
        "detections": 18,
        "critical": 3
      }
    ]
  }
}
```

---

## Integration (DockyardOS)

### POST /integration/inspections

Create an inspection via integration API (requires `X-API-Key` header).

**Headers**:
- `X-API-Key` (string, required): API key (503 if not set in config)

**Request**:
```json
{
  "external_ref": "ticket-12345",
  "asset_external_id": "engine-01",
  "asset_name": "Engine A1",
  "asset_type": "engine",
  "image_base64": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
  "callback_url": "https://dockyard-os.example.com/api/callbacks/inspection/12345"
}
```

**Parameters**:
- `external_ref` (string, required, 1–128): unique integration reference ID
- `asset_external_id` (string, optional): DockyardOS asset ID (lookup/create asset)
- `asset_name` (string, optional): asset name (used if creating new asset)
- `asset_type` (enum, optional, default: `other`)
- `image_base64` (string, optional): Base64-encoded image
- `image_url` (string, optional): External image URL (http/https only, SSRF-guarded)
- `callback_url` (string, optional): SSRF-guarded POST callback on completion

**Rules**:
- Exactly ONE of `image_base64` or `image_url` required
- `image_url` requires `allow_external_fetch=true` in config
- Asset resolution: by `asset_external_id` first; create if missing
- Callback is best-effort (logged on failure, never blocks response)

**Response** (202):
```json
{
  "success": true,
  "data": {
    "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
    "external_ref": "ticket-12345",
    "status": "pending"
  }
}
```

**Errors**:
- (401): Missing or invalid `X-API-Key`
- (400): `allow_external_fetch=false` and `image_url` provided
- (409): `external_ref` already exists
- (422): Neither `image_base64` nor `image_url` provided

---

### GET /integration/inspections/{external_ref}

Get inspection status by external reference ID (requires `X-API-Key` header).

**Path Parameters**:
- `external_ref` (string): external reference ID from creation

**Response** (200):
```json
{
  "success": true,
  "data": {
    "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
    "external_ref": "ticket-12345",
    "status": "completed",
    "summary": {
      "total": 3,
      "by_severity": { "critical": 1, "high": 1, "medium": 1, "low": 0 },
      "by_class": { "corrosion": 2, "crack": 1 },
      "max_severity": "critical",
      "frames_processed": 1,
      "backend": "classical"
    }
  }
}
```

---

## Error Handling

All error responses follow the envelope format. Common HTTP status codes:

| Status | Meaning |
|---|---|
| 200 | Success |
| 201 | Resource created |
| 202 | Accepted (async processing) |
| 400 | Validation error (bad input) |
| 401 | Unauthorized (missing/invalid auth) |
| 404 | Resource not found |
| 409 | Conflict (duplicate external_id, etc.) |
| 413 | Payload too large |
| 422 | Unprocessable entity (validation failed) |
| 429 | Too many requests (rate limited) |
| 500 | Server error (logged internally, generic message) |

### Example Error Response (400):

```json
{
  "success": false,
  "data": null,
  "error": "Invalid file extension. Supported: jpg, jpeg, png, bmp, webp (images), mp4, avi, mov, mkv (video)"
}
```

---

## Rate Limiting

Default limit: `120 requests/minute` per client IP. Limit information in response headers:

- `X-RateLimit-Limit`: limit
- `X-RateLimit-Remaining`: remaining requests
- `X-RateLimit-Reset`: reset time (Unix epoch)

---

## CORS

Frontend is allowed to make requests from configured origins (default: `http://localhost:5173,http://localhost:3001`).

---

## Interactive Documentation

Swagger UI available at: **GET /docs**

ReDoc (alternative) at: **GET /redoc**

See endpoints, try requests, inspect schemas interactively.
