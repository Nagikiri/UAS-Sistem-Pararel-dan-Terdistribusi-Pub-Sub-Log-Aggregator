import asyncpg
from typing import Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS log_events (
    id           BIGSERIAL PRIMARY KEY,
    topic        TEXT        NOT NULL,
    event_id     TEXT        NOT NULL,
    occurred_at  TIMESTAMPTZ NOT NULL,
    source       TEXT        NOT NULL,
    data         JSONB       NOT NULL,
    recorded_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_log_event UNIQUE (topic, event_id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    id          BIGSERIAL   PRIMARY KEY,
    topic       TEXT        NOT NULL,
    event_id    TEXT        NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL,
    source      TEXT        NOT NULL,
    status      TEXT        NOT NULL,
    note        TEXT,
    logged_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS stats (
    id        SMALLINT PRIMARY KEY DEFAULT 1,
    received  BIGINT NOT NULL DEFAULT 0,
    accepted  BIGINT NOT NULL DEFAULT 0,
    rejected  BIGINT NOT NULL DEFAULT 0
);

INSERT INTO stats (id) VALUES (1) ON CONFLICT (id) DO NOTHING;
"""

class Database:
    def __init__(self, dsn: str):
        self._dsn = dsn
        self.pool: Optional[asyncpg.Pool] = None

    async def connect(self):
        self.pool = await asyncpg.create_pool(dsn=self._dsn, min_size=2, max_size=10)

    async def close(self):
        if self.pool:
            await self.pool.close()

    async def init_schema(self):
        assert self.pool
        async with self.pool.acquire() as conn:
            await conn.execute(SCHEMA)