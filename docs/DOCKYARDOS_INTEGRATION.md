# MarineVision ↔ DockyardOS Integration Guide

MarineVision integrates bidirectionally with **DockyardOS**, an industrial operations platform. This enables:

1. **Outbound** (→ DockyardOS): Push high/critical defect findings as tickets
2. **Inbound** (← DockyardOS): Accept inspection requests via API with polling

---

## Architecture Overview

```
DockyardOS                          MarineVision
    │                                   │
    ├─────────────────────────────────→│ POST /api/v1/integration/inspections
    │  (Image + asset + external_ref)   │ with X-API-Key
    │                                   │
    │←─────────────────────────────────┤ 202 Accepted (async)
    │  (inspection_id, external_ref)    │
    │                                   │ [background processing]
    │                                   │
    │ (when critical/high findings)    │
    │←─────────────────────────────────┤ POST /api/v1/tickets
    │  (Ticket with detection summary)  │ [ticket push]
    │                                   │
    ├─────────────────────────────────→│ GET /api/v1/integration/inspections/{external_ref}
    │  (poll for status)                │ Query status
    │                                   │
    │←─────────────────────────────────┤ {"status": "completed", "summary": {...}}
    
    NOTE: When callback_url is provided, MarineVision POSTs final status to it (SSRF-guarded, best-effort).
         Use polling for now.
```

---

## Configuration

### Enable Integration

1. **Set API key** (enables `/api/v1/integration` endpoints):
   ```bash
   export MARINEVISION_API_KEY="your-secret-key"
   ```

2. **Enable external image fetch** (if using `image_url`):
   ```bash
   export MARINEVISION_ALLOW_EXTERNAL_FETCH=true
   ```

3. **Set DockyardOS URL** (for ticket push):
   ```bash
   export MARINEVISION_DOCKYARDOS_API_URL="https://dockyard-os.example.com"
   export MARINEVISION_DOCKYARDOS_TIMEOUT_SECONDS=10.0
   ```

---

## Inbound: Inspection Request API

### Overview

DockyardOS submits inspection requests to MarineVision. The request includes:
- Image data (base64 or URL)
- Asset metadata (external ID, name, type)
- External reference (for tracking / deduplication)
- Optional callback URL (SSRF-guarded POST of final status on completion/failure)

Response is **202 Accepted** — processing happens asynchronously.

**Use polling** via `GET /api/v1/integration/inspections/{external_ref}` to check inspection status.

### Endpoint

**POST** `/api/v1/integration/inspections`

### Authentication

**Header**: `X-API-Key`

```bash
curl -X POST http://localhost:8001/api/v1/integration/inspections \
  -H "X-API-Key: your-secret-key" \
  -H "Content-Type: application/json" \
  -d '{...}'
```

**Response** (401 Unauthorized):
```json
{
  "success": false,
  "data": null,
  "error": "Invalid or missing X-API-Key"
}
```

**Response** (503 Service Unavailable): API key not configured
```json
{
  "success": false,
  "data": null,
  "error": "Integration endpoints disabled (API_KEY not set)"
}
```

### Request Format

#### Option 1: Base64 Image

```json
{
  "external_ref": "dockyard-ticket-abc123",
  "asset_external_id": "engine-01",
  "asset_name": "Main Engine",
  "asset_type": "engine",
  "image_base64": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
  "callback_url": "https://dockyard-os.example.com/api/callbacks/inspection/abc123"
}
```

#### Option 2: External URL (SSRF-Guarded)

```json
{
  "external_ref": "dockyard-ticket-xyz789",
  "asset_external_id": "pump-02",
  "asset_name": "Feed Pump",
  "asset_type": "pump",
  "image_url": "https://cdn.example.com/images/inspection-2026-07-10.jpg",
  "callback_url": "https://dockyard-os.example.com/api/callbacks/inspection/xyz789"
}
```

### Parameters

| Field | Type | Required | Notes |
|---|---|---|---|
| `external_ref` | string (1–128) | YES | Unique inspection reference. Reuse → 409 Conflict. |
| `asset_external_id` | string | NO | DockyardOS asset ID (e.g., `engine-01`). If missing, `asset_name` required. |
| `asset_name` | string | NO | Asset display name (used when creating new asset). |
| `asset_type` | enum | NO | Asset type; default `other`. See §5 for enum values. |
| `image_base64` | string | NO (one of two) | Base64-encoded image. Max size per `max_upload_mb`. |
| `image_url` | string | NO (one of two) | External image URL (http/https). Only if `allow_external_fetch=true`. |
| `callback_url` | string | NO | SSRF-guarded. Best-effort POST on completion. |

### Validation Rules

1. **Exactly ONE of `image_base64` or `image_url`** (else 422):
   ```json
   {
     "success": false,
     "data": null,
     "error": "Exactly one of 'image_base64' or 'image_url' required"
   }
   ```

2. **`image_url` requires `allow_external_fetch=true`** (else 400):
   ```json
   {
     "success": false,
     "data": null,
     "error": "External image fetch disabled. Set MARINEVISION_ALLOW_EXTERNAL_FETCH=true"
   }
   ```

3. **`image_url` must be http/https** (else 400):
   ```json
   {
     "success": false,
     "data": null,
     "error": "Only http/https schemes allowed"
   }
   ```

4. **Asset resolution**:
   - If `asset_external_id` provided → lookup asset by external_id; create if missing
   - If only `asset_name` provided → create new asset (auto-generated external_id if needed)
   - If neither provided → 422
   ```json
   {
     "success": false,
     "data": null,
     "error": "Either 'asset_external_id' or 'asset_name' required"
   }
   ```

5. **`external_ref` must be unique** (else 409):
   ```json
   {
     "success": false,
     "data": null,
     "error": "external_ref 'dockyard-ticket-abc123' already exists"
   }
   ```

### Response

#### Success (202 Accepted)

```json
{
  "success": true,
  "data": {
    "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
    "external_ref": "dockyard-ticket-abc123",
    "status": "pending"
  }
}
```

**Fields**:
- `inspection_id`: MarineVision inspection UUID (use for queries)
- `external_ref`: echo of request parameter (correlation)
- `status`: current status (`pending`, then transitions to `processing` → `completed` or `failed`)

### Query Status (Polling Alternative)

After POST, poll inspection status via:

**GET** `/api/v1/integration/inspections/{external_ref}`

```bash
curl -X GET "http://localhost:8001/api/v1/integration/inspections/dockyard-ticket-abc123" \
  -H "X-API-Key: your-secret-key"
```

**Response** (200):

```json
{
  "success": true,
  "data": {
    "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
    "external_ref": "dockyard-ticket-abc123",
    "status": "completed",
    "summary": {
      "total": 3,
      "by_severity": {
        "critical": 1,
        "high": 1,
        "medium": 1,
        "low": 0
      },
      "by_class": {
        "corrosion": 2,
        "crack": 1
      },
      "max_severity": "critical",
      "frames_processed": 1,
      "backend": "classical"
    }
  }
}
```

---

## SSRF Guard

Both `image_url` and `callback_url` are validated against Server-Side Request Forgery (SSRF) attacks:

### Image URL SSRF Protection

When `image_url` is provided:

1. **DNS resolution** of the hostname
2. **IP address check**:
   - Reject loopback (127.0.0.1, ::1)
   - Reject private ranges (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16)
   - Reject link-local (169.254.0.0/16)
   - Reject multicast (224.0.0.0/4)

3. **Scheme enforcement**: Only `http` or `https`

**Example rejection** (trying to scan internal network):

```bash
curl -X POST http://localhost:8001/api/v1/integration/inspections \
  -H "X-API-Key: key" \
  -d '{"image_url": "http://192.168.1.1/internal.jpg", ...}'

# Response (400)
{
  "success": false,
  "data": null,
  "error": "URL resolves to private IP range (disallowed)"
}
```

### Callback URL SSRF Protection

Callback URLs undergo the same validation before being called.

---

## Outbound: Ticket Push to DockyardOS

### Overview

When an inspection **completes** and detects **critical or high severity** defects, MarineVision automatically pushes a ticket to DockyardOS.

### Conditions

Ticket is pushed **if and only if**:
1. ✓ Inspection status = `completed`
2. ✓ `MARINEVISION_DOCKYARDOS_API_URL` is configured (non-empty)
3. ✓ `asset.external_id` is set (links to DockyardOS asset)
4. ✓ `summary.max_severity` ∈ `{critical, high}`

If any condition fails, ticket push is skipped (logged at INFO level, never blocks).

### Endpoint

**POST** `{DOCKYARDOS_API_URL}/api/v1/tickets`

### Request Format

```json
{
  "asset_id": "engine-01",
  "title": "[MarineVision] CRITICAL: corrosion detected on Main Engine",
  "description": "Inspection #660e8400 completed. Summary: 3 defects (1 critical, 1 high, 1 medium). Top defects: corrosion (2), crack (1). Inspection: http://marinevision.example.com/#/inspections/660e8400",
  "severity": "critical"
}
```

### Fields

| Field | Value | Notes |
|---|---|---|
| `asset_id` | `asset.external_id` | Links ticket to DockyardOS asset |
| `title` | `[MarineVision] {SEVERITY}: {top_class} detected on {asset.name}` | Human-readable summary |
| `description` | Formatted summary + MarineVision inspection link | Full context for DockyardOS operator |
| `severity` | `critical`, `high`, `warning`, `info` | Mapped from MarineVision severity |

### Severity Mapping

| MarineVision | DockyardOS |
|---|---|
| `critical` | `critical` |
| `high` | `high` |
| `medium` | `warning` |
| `low` | `info` |

### Error Handling

If ticket push **fails** (network error, 4xx/5xx response, timeout):

1. **Logged as warning** (not blocking)
2. **Never re-raised** into the inspection pipeline
3. **Inspection still marked completed** (not failed)
4. **Retry** via manual inspection query or integration status check

Example log:

```
WARNING - Failed to push ticket to DockyardOS for inspection 660e8400: Connection timeout after 10s
```

---

## Callback Flow (Async Completion Notification)

### Overview

**Status**: Implemented. When a `callback_url` is supplied in the integration
request it is persisted on the inspection and MarineVision POSTs the final status
back to that URL once processing finishes.

Polling via `GET /api/v1/integration/inspections/{external_ref}` remains available
as an alternative or fallback.

### Behavior

After the inspection finishes (success **or** failure):

1. Status is `completed` or `failed`.
2. Best-effort HTTP POST to `callback_url`, **SSRF-guarded** (same loopback/
   private/link-local/reserved/multicast rejection as image fetching), redirects
   not followed.
3. Timeout: `MARINEVISION_DOCKYARDOS_TIMEOUT_SECONDS` (default 10s).
4. **Never blocks or fails** inspection completion — any error is logged and swallowed.

### Callback Request Format

**POST** `{callback_url}` · **Content-Type**: `application/json`

Payload: `{external_ref, inspection_id, status, summary}` (§11).

#### Success Callback

```json
{
  "external_ref": "dockyard-ticket-abc123",
  "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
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
```

#### Failure Callback

`summary` is `null` on failure; retrieve the `error_message` via
`GET /api/v1/integration/inspections/{external_ref}` if needed.

```json
{
  "external_ref": "dockyard-ticket-abc123",
  "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
  "status": "failed",
  "summary": null
}
```

### Response Handling

MarineVision does not inspect the callback response body. It logs:
- ✓ 2xx → INFO `Integration callback delivered`
- ✗ non-2xx / timeout / connection error → WARNING `Integration callback failed`

---

## End-to-End Example Workflow

### Step 1: DockyardOS Submits Inspection

```bash
curl -X POST https://marinevision.example.com/api/v1/integration/inspections \
  -H "X-API-Key: secret-key-123" \
  -H "Content-Type: application/json" \
  -d '{
    "external_ref": "ticket-98765",
    "asset_external_id": "engine-northside",
    "asset_name": "North Engine",
    "asset_type": "engine",
    "image_base64": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
    "callback_url": "https://dockyard-os.example.com/api/webhooks/inspection-complete"
  }'
```

**Response** (202):
```json
{
  "success": true,
  "data": {
    "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
    "external_ref": "ticket-98765",
    "status": "pending"
  }
}
```

### Step 2: MarineVision Processes (Background Task)

- Validates image
- Runs vision engine (classical or YOLO)
- Detects 4 defects (1 critical, 2 high, 1 medium)
- Saves annotated media
- Computes summary

### Step 3: Automatic Ticket Push

Since `max_severity = critical` and `asset.external_id = engine-northside`:

MarineVision POSTs to DockyardOS `/api/v1/tickets`:

```json
{
  "asset_id": "engine-northside",
  "title": "[MarineVision] CRITICAL: corrosion detected on North Engine",
  "description": "Inspection #660e8400 completed. Summary: 4 defects (1 critical, 2 high, 1 medium). Top defects: corrosion (2), leak (1), crack (1).",
  "severity": "critical"
}
```

### Step 4: Optional Status Poll

DockyardOS can poll at any time:

```bash
curl -X GET https://marinevision.example.com/api/v1/integration/inspections/ticket-98765 \
  -H "X-API-Key: secret-key-123"
```

**Response**:
```json
{
  "success": true,
  "data": {
    "inspection_id": "660e8400-e29b-41d4-a716-446655440001",
    "external_ref": "ticket-98765",
    "status": "completed",
    "summary": { ... }
  }
}
```

---

## Security Best Practices

1. **API Key Management**:
   - Generate strong, random keys (≥32 chars)
   - Rotate periodically
   - Never commit to git
   - Use environment variables or secrets manager

2. **HTTPS Only**:
   - All integration endpoints should use HTTPS in production
   - Validate SSL certificates

3. **Callback Verification** (DockyardOS side):
   - Verify callbacks come from MarineVision IP range
   - Implement replay protection (nonce or timestamp)
   - Validate JSON signature (optional, via HMAC)

4. **SSRF Mitigation** (MarineVision side):
   - Private IP ranges blocked
   - DNS rebinding protection (re-resolve before fetch)
   - Size limit on external fetches

5. **Rate Limiting**:
   - Integration endpoints subject to global rate limit
   - Consider higher limits for trusted IPs (via reverse proxy)

---

## Troubleshooting

### Callback not being delivered

**Status**: Callback delivery is implemented (SSRF-guarded, best-effort). Polling remains available as a fallback.

To poll inspection status:
```bash
curl -X GET "http://localhost:8001/api/v1/integration/inspections/your-external-ref" \
  -H "X-API-Key: your-key"
```

Callback delivery is implemented; if a callback is not received, verify the callback_url is publicly reachable (SSRF guard rejects private/loopback hosts) and fall back to polling.

### Ticket push not creating ticket in DockyardOS

1. Verify `external_id` is set on asset:
   ```bash
   curl http://localhost:8001/api/v1/assets/{asset_id}
   ```

2. Verify DockyardOS URL is configured:
   ```bash
   echo $MARINEVISION_DOCKYARDOS_API_URL
   ```

3. Check MarineVision logs for ticket push errors:
   ```bash
   docker compose logs api | grep "ticket"
   ```

### 401 Unauthorized on integration endpoint

- Verify `X-API-Key` header is present and matches `MARINEVISION_API_KEY`
- Check API key is not empty (else returns 503)

### 400 SSRF guard rejection

- For `image_url`: ensure URL points to public internet, not private/internal IP
- For `callback_url`: same rule applies

### External image fetch fails

- Ensure `MARINEVISION_ALLOW_EXTERNAL_FETCH=true`
- Check image URL is publicly accessible
- Verify image size < `max_upload_mb`

---

## Changelog

### v1.0.0 (Current)

**Implemented**:
- Inbound integration API with base64 + URL image support
- SSRF guards for URLs (blocks private/loopback/link-local IPs)
- Automatic ticket push to DockyardOS (on critical/high severity findings)
- Integration status polling via `GET /api/v1/integration/inspections/{external_ref}`
- Asset auto-creation if external_id doesn't exist
- External reference deduplication (409 on reuse)

**Planned**:
- (none — callback notifications are implemented)
- Per-inspection callback URL storage

---

See [docs/API.md](API.md) for full API reference and [README.md](../README.md) for system overview.
