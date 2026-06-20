def test_single_event_accepted(http):
    e = {"topic":"t","event_id":"v1","timestamp":"2025-01-01T00:00:00Z","source":"s","payload":{}}
    r = http.post("/publish", json=e)
    assert r.status_code == 200
    assert r.json()["queued"] == 1

def test_batch_accepted(http):
    batch = [
        {"topic":"t","event_id":"v2","timestamp":"2025-01-01T00:00:00Z","source":"s","payload":{}},
        {"topic":"t","event_id":"v3","timestamp":"2025-01-01T00:00:00Z","source":"s","payload":{}},
    ]
    r = http.post("/publish", json=batch)
    assert r.status_code == 200
    assert r.json()["queued"] == 2

def test_missing_source_rejected(http):
    bad = {"topic":"t","event_id":"v4","timestamp":"2025-01-01T00:00:00Z","payload":{}}
    assert http.post("/publish", json=bad).status_code == 422

def test_empty_topic_rejected(http):
    bad = {"topic":"","event_id":"v5","timestamp":"2025-01-01T00:00:00Z","source":"s","payload":{}}
    assert http.post("/publish", json=bad).status_code == 422

def test_events_without_topic_rejected(http):
    assert http.get("/events").status_code in (400, 422)