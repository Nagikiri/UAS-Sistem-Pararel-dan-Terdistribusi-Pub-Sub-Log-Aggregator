import json
import asyncio
import logging
from datetime import datetime
from typing import Any, Dict

import redis.asyncio as redis

from .db import Database
from .settings import STREAM_KEY

logger = logging.getLogger("logstream.worker")

_INSERT = """
INSERT INTO log_events (topic, event_id, occurred_at, source, data)
VALUES ($1, $2, $3, $4, $5::jsonb)
ON CONFLICT ON CONSTRAINT uq_log_event DO NOTHING
RETURNING id;
"""

_AUDIT = """
INSERT INTO audit_log (topic, event_id, occurred_at, source, status, note)
VALUES ($1, $2, $3, $4, $5, $6);
"""

_INC_RECV = "UPDATE stats SET received = received + 1 WHERE id = 1;"
_INC_ACCP = "UPDATE stats SET accepted = accepted + 1 WHERE id = 1;"
_INC_RJCT = "UPDATE stats SET rejected = rejected + 1 WHERE id = 1;"


async def handle_one(db: Database, raw: Dict[str, Any]) -> str:
    topic    = raw["topic"]
    event_id = raw["event_id"]
    source   = raw["source"]
    occurred = datetime.fromisoformat(raw["timestamp"].replace("Z", "+00:00"))
    data     = json.dumps(raw["payload"])

    async with db.pool.acquire() as conn:
        async with conn.transaction(isolation="read_committed"):
            await conn.execute(_INC_RECV)
            row = await conn.fetchrow(_INSERT, topic, event_id, occurred, source, data)

            if row:
                await conn.execute(_INC_ACCP)
                await conn.execute(_AUDIT, topic, event_id, occurred, source, "accepted", "new event")
                return "accepted"

            await conn.execute(_INC_RJCT)
            await conn.execute(_AUDIT, topic, event_id, occurred, source, "rejected", "duplicate")
            return "rejected"


async def worker_loop(name: str, r: redis.Redis, db: Database, stop: asyncio.Event):
    while not stop.is_set():
        item = await r.blpop(STREAM_KEY, timeout=1)
        if not item:
            continue
        _, raw = item
        try:
            data   = json.loads(raw.decode("utf-8"))
            status = await handle_one(db, data)
            logger.info("worker=%s topic=%s event_id=%s status=%s",
                        name, data["topic"], data["event_id"], status)
        except Exception:
            logger.exception("worker=%s error", name)