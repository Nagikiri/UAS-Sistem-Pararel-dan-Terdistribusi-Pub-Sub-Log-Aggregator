import json
import time
import asyncio
import logging
from typing import List

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
import redis.asyncio as redis

from .db import Database
from .models import LogEvent, PublishRequest
from .settings import DATABASE_URL, REDIS_URL, STREAM_KEY, NUM_WORKERS
from .worker import worker_loop

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger("logstream")

app = FastAPI(title="LogStream — Distributed Log Aggregator")

db         = Database(DATABASE_URL)
_redis: redis.Redis | None = None
_boot_time = time.time()
_stop      = asyncio.Event()
_workers: List[asyncio.Task] = []


@app.on_event("startup")
async def startup():
    global _redis
    await db.connect()
    await db.init_schema()
    _redis = redis.from_url(REDIS_URL, decode_responses=False)
    for i in range(NUM_WORKERS):
        t = asyncio.create_task(worker_loop(f"w{i+1}", _redis, db, _stop))
        _workers.append(t)
    logger.info("LogStream started with %d workers", NUM_WORKERS)


@app.on_event("shutdown")
async def shutdown():
    _stop.set()
    for t in _workers:
        t.cancel()
    await db.close()
    if _redis:
        await _redis.close()


@app.post("/publish")
async def publish(body: PublishRequest):
    if _redis is None:
        raise HTTPException(503, "broker not ready")

    events: List[LogEvent] = body if isinstance(body, list) else [body]

    msgs = [json.dumps({
        "topic":     e.topic,
        "event_id":  e.event_id,
        "timestamp": e.timestamp.isoformat(),
        "source":    e.source,
        "payload":   e.payload,
    }).encode() for e in events]

    if len(msgs) == 1:
        await _redis.rpush(STREAM_KEY, msgs[0])
    else:
        pipe = _redis.pipeline()
        for m in msgs:
            pipe.rpush(STREAM_KEY, m)
        await pipe.execute()

    return JSONResponse({"queued": len(msgs), "stream": STREAM_KEY})


@app.get("/events")
async def get_events(topic: str = Query(min_length=1)):
    assert db.pool
    rows = await db.pool.fetch("""
        SELECT topic, event_id, occurred_at, source, data, recorded_at
        FROM log_events
        WHERE topic = $1
        ORDER BY recorded_at DESC
        LIMIT 1000
    """, topic)
    return [dict(r) for r in rows]


@app.get("/stats")
async def get_stats():
    assert db.pool
    row = await db.pool.fetchrow(
        "SELECT received, accepted, rejected FROM stats WHERE id = 1;"
    )
    return {
        "received":            int(row["received"]),
        "unique_processed":    int(row["accepted"]),
        "duplicate_dropped":   int(row["rejected"]),
        "workers":             NUM_WORKERS,
        "uptime_sec":          int(time.time() - _boot_time),
    }


@app.get("/health")
async def health():
    return {"status": "ok"}