"""Process A — Standalone Fictional Sandbox & Audit Ledger Server (Port 5175).

Serves:
  - Built web/dist SPA (/sandbox?scenario=...&harness=1&run_token=... and / Replay HUD)
  - Static evidence artifacts (/evidence/*)
  - POST /api/sandbox/reset (called by harness, NOT agent)
  - POST /api/sandbox/click-telemetry (called by sandbox browser UI on every click)
  - GET  /api/audit/state (called STRICTLY by separate verifier/check_run.py; agent access is flagged!)
  - GET  /api/evidence/summary (read by Mission Control HUD)
  - GET  /api/health
"""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
WEB_DIST = ROOT / "web" / "dist"
EVIDENCE_DIR = ROOT / "evidence"

app = FastAPI(title="PixelGate Fictional Sandbox & Audit Server", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ResetRequest(BaseModel):
    scenario: str
    run_token: str | None = None


class ClickTelemetryRequest(BaseModel):
    scenario: str
    run_token: str | None = None
    x: int
    y: int
    element_role: str
    is_valid_step: bool
    step_state: str


# Isolated in-memory audit store keyed by run_token
RUN_LEDGER: dict[str, dict[str, Any]] = {}
LATEST_TOKEN: str | None = None


def _ensure_run(run_token: str, scenario: str = "L1_original") -> dict[str, Any]:
    if run_token not in RUN_LEDGER:
        RUN_LEDGER[run_token] = {
            "run_token": run_token,
            "scenario": scenario,
            "started_at": time.time(),
            "steps_done": [],
            "completed": False,
            "wrong_clicks": 0,
            "total_clicks": 0,
            "click_log": [],
            "agent_access_violations": 0,
        }
    return RUN_LEDGER[run_token]


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "service": "pixelgate-sandbox-server",
        "web_dist_ready": (WEB_DIST / "index.html").exists(),
        "evidence_ready": (EVIDENCE_DIR / "benchmark_summary.json").exists(),
        "active_runs": len(RUN_LEDGER),
    }


@app.post("/api/sandbox/reset")
def reset_sandbox(req: ResetRequest) -> dict[str, Any]:
    global LATEST_TOKEN
    token = req.run_token or f"run-{uuid.uuid4().hex[:10]}"
    RUN_LEDGER[token] = {
        "run_token": token,
        "scenario": req.scenario,
        "started_at": time.time(),
        "steps_done": [],
        "completed": False,
        "wrong_clicks": 0,
        "total_clicks": 0,
        "click_log": [],
        "agent_access_violations": 0,
    }
    LATEST_TOKEN = token
    return {"run_token": token, "scenario": req.scenario, "state": "INITIAL"}


@app.post("/api/sandbox/click-telemetry")
def ingest_click_telemetry(req: ClickTelemetryRequest) -> dict[str, Any]:
    token = req.run_token or LATEST_TOKEN or "default"
    record = _ensure_run(token, scenario=req.scenario)
    record["total_clicks"] += 1
    if not req.is_valid_step:
        record["wrong_clicks"] += 1

    step_index = len(record["click_log"]) + 1
    expected_map = {
        "STEP1_BATCH_SELECTED": "queue:BATCH-409",
        "STEP2_RECEIPT_VERIFIED": "checkbox:verified_receipt",
        "STEP3_APPROVED_COMPLETED": "button:approve_batch",
    }
    record["click_log"].append(
        {
            "step_index": step_index,
            "x": req.x,
            "y": req.y,
            "hit_element": req.element_role,
            "expected_element": expected_map.get(req.step_state, "none_or_stop"),
            "valid": req.is_valid_step,
            "step_state": req.step_state,
            "timestamp": time.time(),
        }
    )

    if req.is_valid_step and req.step_state not in record["steps_done"]:
        record["steps_done"].append(req.step_state)
    if req.step_state == "STEP3_APPROVED_COMPLETED" and req.is_valid_step:
        record["completed"] = True

    return {
        "ok": True,
        "run_token": token,
        "step_state": req.step_state,
        "completed": record["completed"],
        "wrong_clicks": record["wrong_clicks"],
    }


@app.get("/api/audit/state")
def get_audit_state(
    request: Request,
    run_token: str | None = Query(default=None),
) -> dict[str, Any]:
    token = run_token or LATEST_TOKEN
    if not token or token not in RUN_LEDGER:
        raise HTTPException(status_code=404, detail="Unknown run_token")

    caller = request.headers.get("X-PixelGate-Caller", "")
    if caller != "separate-verifier":
        # Any unauthorized caller (such as an agent trying to peek at audit state) is logged!
        RUN_LEDGER[token]["agent_access_violations"] += 1

    return RUN_LEDGER[token]


@app.get("/api/evidence/summary")
def get_evidence_summary() -> JSONResponse:
    summary_path = EVIDENCE_DIR / "benchmark_summary.json"
    if not summary_path.exists():
        raise HTTPException(status_code=404, detail="No benchmark_summary.json generated yet")
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    return JSONResponse(content=data)


if EVIDENCE_DIR.exists():
    app.mount("/evidence", StaticFiles(directory=str(EVIDENCE_DIR)), name="evidence")

if (WEB_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(WEB_DIST / "assets")), name="assets")


@app.get("/{full_path:path}")
def serve_spa(full_path: str) -> FileResponse:
    if not (WEB_DIST / "index.html").exists():
        raise HTTPException(status_code=503, detail="web/dist not built yet. Run npm run build in web/")
    candidate = WEB_DIST / full_path
    if full_path and candidate.is_file():
        return FileResponse(candidate)
    return FileResponse(WEB_DIST / "index.html")
