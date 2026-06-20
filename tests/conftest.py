import os
import time
import pytest
import httpx

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080")

@pytest.fixture(scope="session")
def base_url():
    return BASE_URL

@pytest.fixture(scope="session")
def http():
    with httpx.Client(base_url=BASE_URL, timeout=20.0) as c:
        yield c

def poll(fn, timeout=6.0, interval=0.2):
    t = time.time()
    while time.time() - t < timeout:
        if fn(): return True
        time.sleep(interval)
    return False

def make_event(topic, event_id, source="test"):
    return {
        "topic": topic, "event_id": event_id,
        "timestamp": "2025-01-01T00:00:00Z",
        "source": source, "payload": {"x": 1},
    }