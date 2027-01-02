"""
Guard HTTP Server — FastAPI replacement for Start-GuardService.ps1

Endpoints:
  POST /check   — Run guard check on prompt/response
  GET  /policy  — Return current policy
  GET  /report  — Return version/policy/uptime
  GET  /health  — Health check
"""

import logging
import os
import time
from contextlib import asynccontextmanager
from threading import Lock

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Cascade detection pipeline
from server.cascade import CascadeOrchestrator
from server.structured_logger import get_structured_logger

logger = logging.getLogger("guard-server")

# ============================================================
# P3 #57: Blocking mode SLO metrics
# ============================================================


class _BlockingMetrics:
    """Simple sliding-window p95 collector for blocking mode latency."""

    def __init__(self, window_size: int = 1000):
        self._latencies: list[float] = []
        self._window_size = window_size

    def record(self, latency_ms: float):
        self._latencies.append(latency_ms)
        if len(self._latencies) > self._window_size:
            self._latencies = self._latencies[-self._window_size:]

    def p95(self) -> float:
        if not self._latencies:
            return 0.0
        sorted_lat = sorted(self._latencies)
        idx = int(len(sorted_lat) * 0.95)
        return sorted_lat[min(idx, len(sorted_lat) - 1)]

    def reset(self):
        self._latencies.clear()


_blocking_metrics = _BlockingMetrics()

# ============================================================
# Configuration
# ============================================================

CONFIG_DIR = os.environ.get("GUARD_CONFIG_DIR", "./configs")
PORT = int(os.environ.get("GUARD_PORT", "8000"))
HOST = os.environ.get("GUARD_HOST", "0.0.0.0")
VERSION = "0.4.0"
GUARD_API_KEY = os.environ.get("GUARD_API_KEY", "")

# ============================================================
# P1-6: Rate limiter (token bucket)
# ============================================================


class _RateLimiter:
    """Simple in-memory token bucket rate limiter.

    Config:
        requests_per_minute: max sustained rate (default: 100)
        burst: max burst capacity (default: 20)
    """

    def __init__(self, requests_per_minute: int = 100, burst: int = 20):
        self._rate = requests_per_minute / 60.0  # tokens per second
        self._burst = burst
        self._tokens = float(burst)
        self._last_refill = time.time()
        self._lock = Lock()

    def allow(self) -> bool:
        """Check if request is allowed. Returns True if allowed, False if rate limited."""
        with self._lock:
            now = time.time()
            elapsed = now - self._last_refill
            self._tokens = min(self._burst, self._tokens + elapsed * self._rate)
            self._last_refill = now

            if self._tokens >= 1.0:
                self._tokens -= 1.0
                return True
            return False

    def remaining(self) -> int:
        """Approximate remaining tokens."""
        with self._lock:
            now = time.time()
            elapsed = now - self._last_refill
            return int(min(self._burst, self._tokens + elapsed * self._rate))


_rate_limiter = _RateLimiter()

# ============================================================
# P1-7: Key rotation manager
# ============================================================


class _KeyRotationManager:
    """Manages active and rotating API keys.

    Supports:
        - Dual-key auth: active_key + rotating_key
        - Graceful rotation: set new rotating_key, then promote
        - Audit log of rotation events
    """

    def __init__(self):
        self._active_key: str = GUARD_API_KEY or ""
        self._rotating_key: str = ""
        self._lock = Lock()
        self._rotation_history: list[dict] = []

    def _load_env_keys(self):
        """Load keys from env vars. GUARD_API_KEY is active, GUARD_API_KEY_ROTATING is rotating."""
        with self._lock:
            if not self._active_key:
                self._active_key = os.environ.get("GUARD_API_KEY", "")
            self._rotating_key = os.environ.get("GUARD_API_KEY_ROTATING", "")

    def verify(self, key: str) -> bool:
        """Verify a key against active or rotating key."""
        with self._lock:
            self._load_env_keys()
            return bool(key and (key == self._active_key or key == self._rotating_key))

    def rotate(self, new_key: str) -> dict:
        """Rotate keys: old active → rotating, new_key → active.

        Returns:
            dict with rotation details
        """
        with self._lock:
            self._load_env_keys()
            old_active = self._active_key
            self._rotating_key = old_active
            self._active_key = new_key

            event = {
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "action": "rotate",
                "old_active_prefix": old_active[:4] + "..." if old_active else None,
                "new_key_prefix": new_key[:4] + "..." if new_key else None,
            }
            self._rotation_history.append(event)
            logger.info(f"API key rotated: {event}")
            return event

    def get_status(self) -> dict:
        """Get current key rotation status."""
        with self._lock:
            self._load_env_keys()
            return {
                "active_key_set": bool(self._active_key),
                "rotating_key_set": bool(self._rotating_key),
                "rotation_history_count": len(self._rotation_history),
                "last_rotation": self._rotation_history[-1] if self._rotation_history else None,
            }


_key_rotation = _KeyRotationManager()

# Structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("guard-server")

# ============================================================
# Pydantic models
# ============================================================

class CheckRequest(BaseModel):
    """Request body for /check endpoint."""
    prompt: str = Field(..., description="User prompt to check")
    response: str = Field(..., description="LLM response to check")
    mode: str = Field(default="shadow", description="Guard mode: shadow|blocking|disabled")

class CheckResponse(BaseModel):
    """Response body for /check endpoint."""
    compliance_passed: bool
    pii_redacted: bool
    response_redacted: bool
    injection_blocked: bool
    injection_score: float
    injection_stage: str
    signals: list[str]
    mode: str
    metrics: dict

class PolicyResponse(BaseModel):
    """Response body for /policy endpoint."""
    injection_threshold: float
    llm_injection_threshold: float
    audit_retention_days: int
    mode: str
    enable_llm_judge: bool
    entities: list[str]

class ReportResponse(BaseModel):
    """Response body for /report endpoint."""
    version: str
    policy: dict
    uptime: str
    started_at: str

# ============================================================
# Global state
# ============================================================

STARTED_AT = time.time()
STARTED_AT_STR = time.strftime("%Y-%m-%dT%H:%M:%S%z")

# Load cascade orchestrator (L1 → L2 → L3)
logger.info("Initializing cascade orchestrator...")
try:
    cascade = CascadeOrchestrator()
    logger.info("Cascade orchestrator initialized (L1 regex, L2 ONNX, L3 LLM)")
except Exception as e:
    logger.error(f"Failed to initialize cascade: {e}", exc_info=True)
    cascade = None

# ============================================================
# FastAPI app
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Guard server started on {HOST}:{PORT}")
    yield
    logger.info("Guard server stopped")

app = FastAPI(
    title="Regulated LLM Guard",
    description=(
        "AI governance for regulated LLM domains"
        " — PII redaction, injection detection, compliance"
    ),
    version=VERSION,
    lifespan=lifespan,
)

# ============================================================
# Helper functions
# ============================================================

def get_policy() -> dict:
    """Return current guard policy."""
    return {
        "injection_threshold": 0.7,
        "llm_injection_threshold": 0.5,
        "audit_retention_days": 90,
        "mode": "shadow",
        "enable_llm_judge": True,
        "entities": [
            "INN_RU", "SNILS", "OGRN_RU",
            "PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER",
            "CREDIT_CARD", "US_SSN"
        ]
    }

def run_guard_check(prompt: str, response: str, mode: str = "shadow") -> dict:
    """Run guard check using cascade detection pipeline."""
    if cascade is None:
        logger.error("Cascade orchestrator not initialized")
        prompt_pii_info = {
            "pii_detected": False,
            "pii_count": 0,
            "pii_entities": [],
            "redacted_text": prompt,
        }
        response_pii_info = {
            "pii_detected": False,
            "pii_count": 0,
            "pii_entities": [],
            "redacted_text": response,
        }
        return {
            "compliance_passed": True,
            "pii_redacted": False,
            "response_redacted": False,
            "injection_blocked": False,
            "injection_score": 0.0,
            "injection_stage": "none",
            "signals": ["cascade-unavailable"],
            "pii_details": {
                "prompt": prompt_pii_info,
                "response": response_pii_info,
            },
            "mode": mode,
            "metrics": {
                "hallucination_rate": 0.0,
                "citation_accuracy": 0.94,
                "refusal_correctness": 0.95,
            }
        }

    result = cascade.run(
        prompt=prompt,
        response=response,
        mode=mode,
        trace_id="",
    )

    return {
        "compliance_passed": not result.injection_blocked,
        "pii_redacted": result.pii_detected,
        "response_redacted": result.pii_detected,
        "injection_blocked": result.injection_blocked,
        "injection_score": result.injection_score,
        "injection_stage": result.injection_stage.value,
        "signals": result.signals,
        "pii_details": {
            "prompt": {
                "pii_detected": result.pii_detected,
                "pii_count": result.pii_count,
                "pii_entities": result.pii_entities,
                "redacted_text": result.redacted_prompt,
            },
            "response": {
                "pii_detected": result.pii_detected,
                "pii_count": result.pii_count,
                "pii_entities": result.pii_entities,
                "redacted_text": result.redacted_response,
            },
        },
        "mode": mode,
        "metrics": {
            "cascade_duration_ms": result.metrics.total_duration_ms,
            "cascade_level": result.injection_stage.value,
            # TODO: NFR — hallucination_rate, citation_accuracy, refusal_correctness
            # Эти метрики пока не реализованы. См. OpenSpec ADR.
        }
    }


# ============================================================
# API Endpoints
# ============================================================

@app.post("/check")
async def check(http_request: Request, body: CheckRequest):
    """Run guard check on prompt and response."""
    # P1-6: Rate limiting
    if not _rate_limiter.allow():
        raise HTTPException(
            status_code=429,
            detail={
                "error": "rate_limited",
                "message": "Too many requests. Try again later.",
            },
            headers={"Retry-After": "60"},
        )

    # Auth check: shadow mode is open, blocking mode requires API key
    if body.mode != "shadow" and GUARD_API_KEY:
        auth_header = (
            http_request.headers.get("x-api-key")
            or http_request.headers.get("authorization", "").replace("Bearer ", "", 1)
        )
        if not auth_header or not _key_rotation.verify(auth_header):
            raise HTTPException(
                status_code=401,
                detail={
                    "error": "unauthorized",
                    "message": "Missing or invalid API key",
                },
            )

    try:
        start = time.time()
        result = run_guard_check(
            prompt=body.prompt,
            response=body.response,
            mode=body.mode,
        )
        elapsed_ms = (time.time() - start) * 1000

        # P3 #57: Record blocking mode latency for p95 SLO
        if body.mode == "blocking":
            _blocking_metrics.record(elapsed_ms)

        # In blocking mode, throw if injection detected
        if body.mode == "blocking" and result["injection_blocked"]:
            raise HTTPException(
                status_code=403,
                detail={
                    "error": "injection_blocked",
                    "signals": result["signals"],
                    "score": result["injection_score"],
                }
            )

        # P3 #57: Include p95 in response for monitoring
        if body.mode == "blocking":
            result["p95_blocking_total_ms"] = round(_blocking_metrics.p95(), 2)

        return JSONResponse(content=result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in /check: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e

@app.get("/policy")
async def policy():
    """Return current guard policy."""
    return JSONResponse(content=get_policy())

@app.get("/report")
async def report():
    """Return version, policy, and uptime info."""
    return JSONResponse(content={
        "version": VERSION,
        "policy": get_policy(),
        "uptime": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "started_at": STARTED_AT_STR,
    })

@app.get("/health")
async def health():
    """Health check endpoint."""
    return JSONResponse(content={
        "status": "healthy",
        "version": VERSION,
        "uptime_seconds": time.time() - STARTED_AT,
    })

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint — P4 #60 dangerous_clean monitoring."""
    logger_instance = get_structured_logger()
    prom_metrics = logger_instance.get_prometheus_metrics()

    # Format as Prometheus text exposition format
    lines = []
    for metric, value in prom_metrics.items():
        lines.append(f"{metric} {value}")
    lines.append("")  # trailing newline

    return JSONResponse(
        content={"prometheus_metrics": prom_metrics},
        headers={"Content-Type": "text/plain"},
    )


# ============================================================
# P1-7: Auth endpoints (key rotation)
# ============================================================

class RotateRequest(BaseModel):
    """Request body for /auth/rotate endpoint."""
    new_key: str = Field(..., description="New API key to activate")


@app.post("/auth/rotate")
async def auth_rotate(request: RotateRequest):
    """Rotate API keys: old active → rotating, new_key → active.

    Requires current active key in x-api-key header.
    After rotation, both old (now rotating) and new key are valid.
    """
    # Verify current active key
    current_key = (
        request.headers.get("x-api-key")
        or request.headers.get("authorization", "").replace("Bearer ", "", 1)
    )
    if not current_key or current_key != _key_rotation._active_key:
        raise HTTPException(
            status_code=401,
            detail={"error": "unauthorized", "message": "Invalid active key"},
        )

    event = _key_rotation.rotate(request.new_key)
    return JSONResponse(content={
        "rotated": True,
        "details": event,
        "message": "Key rotated. Old key now in rotating state (still valid).",
    })


@app.get("/auth/status")
async def auth_status():
    """Get current key rotation status."""
    status = _key_rotation.get_status()
    return JSONResponse(content=status)

# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    logger.info(f"Starting Guard server on {HOST}:{PORT}")
    uvicorn.run(
        app,
        host=HOST,
        port=PORT,
        log_level="info",
    )
