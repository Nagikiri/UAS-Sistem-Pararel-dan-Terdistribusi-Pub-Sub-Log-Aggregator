import time, uuid, httpx
from conftest import poll, make_event

def test_duplicate_stored_once(http):
    topic = f"dup-{uuid.uuid4().hex[:6]}"
    ev = make_event(topic, "dup-001")
    http.post("/publish", json=ev).raise_for_status()
    http.post("/publish", json=ev).raise_for_status()
    assert poll(lambda: len(http.get("/events", params={"topic": topic}).json()) >= 1)
    rows = http.get("/events", params={"topic": topic}).json()
    assert sum(1 for r in rows if r["event_id"] == "dup-001") == 1

def test_batch_dup_stored_once(http):
    topic = f"dup-{uuid.uuid4().hex[:6]}"
    ev = make_event(topic, "dup-002")
    http.post("/publish", json=[ev, ev]).raise_for_status()
    assert poll(lambda: len(http.get("/events", params={"topic": topic}).json()) >= 1)
    rows = http.get("/events", params={"topic": topic}).json()
    assert sum(1 for r in rows if r["event_id"] == "dup-002") == 1

def test_different_ids_both_stored(http):
    topic = f"dup-{uuid.uuid4().hex[:6]}"
    http.post("/publish", json=[make_event(topic,"d1"), make_event(topic,"d2")]).raise_for_status()
    assert poll(lambda: len(http.get("/events", params={"topic": topic}).json()) >= 2)

def test_rejected_counter_increases(http):
    topic = f"dup-{uuid.uuid4().hex[:6]}"
    ev = make_event(topic, "dup-003")
    before = http.get("/stats").json()
    http.post("/publish", json=ev).raise_for_status()
    http.post("/publish", json=ev).raise_for_status()
    assert poll(lambda: http.get("/stats").json()["duplicate_dropped"] >= before["duplicate_dropped"] + 1)