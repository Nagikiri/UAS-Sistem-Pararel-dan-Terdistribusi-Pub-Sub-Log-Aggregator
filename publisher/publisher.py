import os
import time
import random
import uuid
from datetime import datetime, timezone
import httpx

TARGET   = os.environ.get("TARGET_URL", "http://aggregator:8080/publish")
SOURCE   = os.environ.get("SOURCE_NAME", "publisher-1")
TOTAL    = int(os.environ.get("TOTAL", "20000"))
DUP_RATE = float(os.environ.get("DUP_RATE", "0.35"))
BATCH    = int(os.environ.get("BATCH", "200"))
SLEEP_MS = int(os.environ.get("SLEEP_MS", "0"))

TOPICS = ["auth", "billing", "order", "inventory", "notification",
          "analytics", "audit", "alert", "session", "metrics"]

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def main():
    unique_n = int(TOTAL * (1 - DUP_RATE))
    base_ids = [str(uuid.uuid4()) for _ in range(unique_n)]
    all_ids  = base_ids + [random.choice(base_ids) for _ in range(TOTAL - unique_n)]
    random.shuffle(all_ids)

    client = httpx.Client(timeout=30.0)
    sent   = 0
    t0     = time.time()

    while sent < TOTAL:
        chunk  = all_ids[sent:sent + BATCH]
        events = [{
            "topic":     random.choice(TOPICS),
            "event_id":  eid,
            "timestamp": now_iso(),
            "source":    SOURCE,
            "payload":   {"value": random.randint(1, 9999), "seq": sent + i},
        } for i, eid in enumerate(chunk)]

        r = client.post(TARGET, json=events)
        r.raise_for_status()
        sent += len(chunk)

        if SLEEP_MS > 0:
            time.sleep(SLEEP_MS / 1000)

    dt = time.time() - t0
    print(f"Done: sent={TOTAL} time={dt:.2f}s throughput={TOTAL/dt:.1f} eps")

if __name__ == "__main__":
    main()