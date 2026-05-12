import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from sse_starlette.sse import EventSourceResponse

from backend.analysis.scanner import run_scan
from backend.config import DEFAULT_TIMEFRAME, SCAN_INTERVALS, STOCK_UNIVERSE
from backend.models.schemas import ScanResult

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

# Global shared state
_scan_store: dict = {
    "result": None,
    "active_tf": DEFAULT_TIMEFRAME,
    "next_scan_at": 0.0,
}
_subscribers: list[asyncio.Queue] = []
_scan_lock = asyncio.Lock()


async def _broadcast(result: ScanResult) -> None:
    data = result.model_dump_json()
    dead = []
    for q in _subscribers:
        try:
            q.put_nowait(("scan_update", data))
        except asyncio.QueueFull:
            dead.append(q)
    for q in dead:
        _subscribers.remove(q)


async def continuous_scan_loop() -> None:
    """Background task: runs scans indefinitely, broadcasts via SSE."""
    while True:
        active_tf = _scan_store["active_tf"]
        interval = SCAN_INTERVALS.get(active_tf, 300)
        try:
            logger.info("Starting scan (tf=%s)...", active_tf)
            result = await run_scan(active_timeframe=active_tf)
            _scan_store["result"] = result
            _scan_store["next_scan_at"] = time.time() + interval
            logger.info(
                "Scan done: %d bullish, %d bearish, %.1fs",
                len(result.bullish),
                len(result.bearish),
                result.scan_duration_seconds,
            )
            await _broadcast(result)
        except Exception as e:
            logger.error("Scan loop error: %s", e)

        # Heartbeat loop while waiting for next scan
        next_at = _scan_store["next_scan_at"]
        while time.time() < next_at:
            remaining = max(0, int(next_at - time.time()))
            hb = json.dumps({"ts": datetime.now().isoformat(), "next_scan_in_sec": remaining})
            for q in list(_subscribers):
                try:
                    q.put_nowait(("heartbeat", hb))
                except asyncio.QueueFull:
                    pass
            await asyncio.sleep(10)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(continuous_scan_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(title="Power 4 Scanner", lifespan=lifespan)

# Mount static files
if (FRONTEND_DIR / "css").exists():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
if (FRONTEND_DIR / "js").exists():
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")


# ── API Routes ──────────────────────────────────────────────────────────────

@app.get("/")
async def serve_index():
    index = FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return HTMLResponse("<h1>Power 4 Scanner</h1><p>Frontend not found.</p>")


@app.get("/api/stream")
async def sse_stream(request):
    """Server-Sent Events endpoint. Streams scan updates and heartbeats."""
    queue: asyncio.Queue = asyncio.Queue(maxsize=10)
    _subscribers.append(queue)

    # Send current result immediately if available
    if _scan_store["result"] is not None:
        queue.put_nowait(("scan_update", _scan_store["result"].model_dump_json()))

    async def event_generator():
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event, data = await asyncio.wait_for(queue.get(), timeout=30)
                    yield {"event": event, "data": data}
                except asyncio.TimeoutError:
                    yield {"event": "ping", "data": "{}"}
        finally:
            if queue in _subscribers:
                _subscribers.remove(queue)

    return EventSourceResponse(event_generator())


@app.get("/api/scan", response_model=ScanResult)
async def get_scan(force_refresh: bool = Query(False)):
    async with _scan_lock:
        if force_refresh or _scan_store["result"] is None:
            result = await run_scan(active_timeframe=_scan_store["active_tf"], force=force_refresh)
            _scan_store["result"] = result
            _scan_store["next_scan_at"] = time.time() + SCAN_INTERVALS.get(_scan_store["active_tf"], 300)
            await _broadcast(result)
            return result
    return _scan_store["result"]


@app.get("/api/scan/{ticker}")
async def get_ticker_scan(ticker: str):
    result = await run_scan(tickers=[ticker.upper()], force=True)
    if result.bullish:
        return result.bullish[0]
    if result.bearish:
        return result.bearish[0]
    return {"error": f"No signal detected for {ticker.upper()}"}


@app.get("/api/status")
async def get_status():
    result = _scan_store["result"]
    next_at = _scan_store["next_scan_at"]
    return {
        "last_scan": result.scanned_at.isoformat() if result else None,
        "next_scan_in_seconds": max(0, int(next_at - time.time())),
        "active_timeframe": _scan_store["active_tf"],
        "universe_size": len(STOCK_UNIVERSE),
        "subscribers": len(_subscribers),
        "bullish_count": len(result.bullish) if result else 0,
        "bearish_count": len(result.bearish) if result else 0,
    }


@app.get("/api/universe")
async def get_universe():
    return {"tickers": STOCK_UNIVERSE, "count": len(STOCK_UNIVERSE)}


@app.post("/api/timeframe/{tf}")
async def set_timeframe(tf: str):
    valid = ("15m", "1h", "4h")
    if tf not in valid:
        return {"error": f"Invalid timeframe. Use one of {valid}"}
    _scan_store["active_tf"] = tf
    return {"active_timeframe": tf}
