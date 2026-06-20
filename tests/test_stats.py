import time, uuid
from conftest import poll, make_event

def test_stats_fields_exist(http):
    data = http.get("/stats").json()
    for f in ("received", "unique_processed", "duplicate_dropped", "workers", "uptime_sec"):
        assert f in data

def test_stats_types(http):
    data = http.get("/stats").json()
    for f in ("received", "unique_processed", "duplicate_dropped", "workers", "uptime_sec"):
        assert isinstance(data[f], int)

def test_received_increases(http):
    before = http.get("/stats").json()
    http.post("/publish", json=make_event(f"s-{uuid.uuid4().hex[:6]}", "s1")).raise_for_status()
    assert poll(lambda: http.get("/stats").json()["received"] >= before["received"] + 1)

def test_accepted_increases_new_event(http):
    before = http.get("/stats").json()
    http.post("/publish", json=make_event(f"s-{uuid.uuid4().hex[:6]}", "s2")).raise_for_status()
    assert poll(lambda: http.get("/stats").json()["unique_processed"] >= before["unique_processed"] + 1)

def test_uptime_increases(http):
    u1 = http.get("/stats").json()["uptime_sec"]
    time.sleep(1.1)
    u2 = http.get("/stats").json()["uptime_sec"]
    assert u2 >= u1

def test_health_ok(http):
    assert http.get("/health").json()["status"] == "ok"