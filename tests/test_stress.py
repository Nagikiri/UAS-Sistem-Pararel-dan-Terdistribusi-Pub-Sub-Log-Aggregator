import time, uuid
from conftest import make_event

def test_batch_100_accepted(http):
    topic = f"stress-{uuid.uuid4().hex[:6]}"
    batch = [make_event(topic, f"s-{i}") for i in range(100)]
    t0 = time.perf_counter()
    r = http.post("/publish", json=batch)
    elapsed = (time.perf_counter() - t0) * 1000
    assert r.status_code == 200
    assert r.json()["queued"] == 100
    assert elapsed < 5000

def test_throughput_500_events(http):
    topic = f"tp-{uuid.uuid4().hex[:6]}"
    events = [make_event(topic, f"t-{i}") for i in range(500)]
    t0 = time.perf_counter()
    for i in range(0, 500, 50):
        http.post("/publish", json=events[i:i+50]).raise_for_status()
    eps = 500 / (time.perf_counter() - t0)
    print(f"\nthroughput: {eps:.1f} events/s")
    assert eps > 200