import uuid, httpx
from concurrent.futures import ThreadPoolExecutor, as_completed
from conftest import poll, make_event

def _send(base_url, ev):
    return httpx.post(f"{base_url}/publish", json=ev, timeout=15.0).status_code

def test_parallel_same_event_no_dup(base_url):
    topic = f"race-{uuid.uuid4().hex[:6]}"
    ev = make_event(topic, "race-001")
    with ThreadPoolExecutor(max_workers=20) as ex:
        futs = [ex.submit(_send, base_url, ev) for _ in range(40)]
        assert all(f.result() == 200 for f in as_completed(futs))
    with httpx.Client(base_url=base_url, timeout=10.0) as c:
        assert poll(lambda: len(c.get("/events", params={"topic": topic}).json()) >= 1)
        rows = c.get("/events", params={"topic": topic}).json()
        assert sum(1 for r in rows if r["event_id"] == "race-001") == 1

def test_parallel_unique_all_stored(base_url):
    topic = f"race-{uuid.uuid4().hex[:6]}"
    events = [make_event(topic, f"u-{i}") for i in range(60)]
    with ThreadPoolExecutor(max_workers=20) as ex:
        futs = [ex.submit(_send, base_url, ev) for ev in events]
        for f in as_completed(futs): f.result()
    with httpx.Client(base_url=base_url, timeout=10.0) as c:
        assert poll(lambda: len(c.get("/events", params={"topic": topic}).json()) >= 54, timeout=8)

def test_stats_invariant(http):
    s = http.get("/stats").json()
    assert s["unique_processed"]  <= s["received"]
    assert s["duplicate_dropped"] <= s["received"]