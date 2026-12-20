#!/usr/bin/env python3
"""Upload a synthetic corrosion image, check processing, and download a report."""

import argparse
import json
import time
from pathlib import Path

import cv2
import httpx
import numpy as np


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://localhost:8001")
    parser.add_argument("--dockyard-url", help="Also verify automatic ticket creation")
    parser.add_argument("--output", type=Path, default=Path("output/playwright/inspection-report.html"))
    args = parser.parse_args()

    def data(response: httpx.Response):
        response.raise_for_status()
        envelope = response.json()
        if not envelope.get("success"):
            raise RuntimeError(envelope.get("error", "Request failed"))
        return envelope["data"]

    try:
        with httpx.Client(base_url=args.api_url.rstrip("/"), timeout=30) as client:
            assets = data(client.get("/api/v1/assets", params={"page_size": 100}))
            asset = next((a for a in assets if a.get("external_id") == "engine-01"), None)
            if asset is None:
                asset = data(client.post("/api/v1/assets", json={
                    "name": "Main Engine 01", "asset_type": "engine",
                    "location": "Engine room", "external_id": "engine-01",
                }))

            image = np.full((480, 640, 3), 128, dtype=np.uint8)
            cv2.circle(image, (320, 240), 70, (50, 100, 150), -1)
            encoded, image_bytes = cv2.imencode(".png", image)
            if not encoded:
                raise RuntimeError("Could not encode the synthetic image")
            inspection = data(client.post("/api/v1/inspections",
                data={"asset_id": asset["id"], "title": "Synthetic corrosion demo",
                      "notes": "Generated color patch; this is not field validation."},
                files={"file": ("synthetic-corrosion.png", image_bytes.tobytes(), "image/png")}))
            inspection_id = inspection["id"]
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                inspection = data(client.get(f"/api/v1/inspections/{inspection_id}"))
                if inspection["status"] == "completed":
                    break
                if inspection["status"] == "failed":
                    raise RuntimeError(f"Inspection failed: {inspection}")
                time.sleep(1)
            else:
                raise RuntimeError("Inspection processing timed out")

            detections = inspection["detections"]
            if not any(d["defect_class"] == "corrosion" for d in detections):
                raise RuntimeError("Expected a corrosion detection on the synthetic image")
            report = data(client.post(f"/api/v1/inspections/{inspection_id}/reports",
                                      json={"format": "html"}))
            download = client.get(f"/api/v1/reports/{report['id']}/file")
            download.raise_for_status()
            if "html" not in download.headers.get("content-type", "") or not download.content:
                raise RuntimeError("The HTML report download was empty or had the wrong format")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_bytes(download.content)

            result = {"inspection_id": inspection_id, "status": inspection["status"],
                      "detections": len(detections), "report": str(args.output)}
            if args.dockyard_url:
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    tickets = data(httpx.get(args.dockyard_url.rstrip("/") + "/api/v1/tickets",
                                              params={"asset_id": "engine-01"}, timeout=10))
                    ticket = next((t for t in tickets if inspection_id in (t.get("description") or "")), None)
                    if ticket:
                        result["dockyard_ticket_id"] = ticket["id"]
                        break
                    time.sleep(1)
                else:
                    raise RuntimeError("No DockyardOS ticket found; configure the MarineVision API integration URL")
            print(json.dumps(result, indent=2))
            return 0
    except (httpx.HTTPError, RuntimeError) as exc:
        print("Demo failed:", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
