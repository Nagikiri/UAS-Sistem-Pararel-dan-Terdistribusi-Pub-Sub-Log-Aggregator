from collections import Counter, deque
from threading import Lock

from aggregator.app.worker import LogEvent, Metrics


class LogStore:
    def __init__(self, max_events: int = 10000) -> None:
        self.max_events = max_events
        self._events: deque[LogEvent] = deque(maxlen=max_events)
        self._seen_ids: set[str] = set()
        self._by_level: Counter[str] = Counter()
        self._by_service: Counter[str] = Counter()
        self._total_received = 0
        self._duplicates = 0
        self._lock = Lock()

    def add(self, event: LogEvent) -> bool:
        with self._lock:
            self._total_received += 1
            if event.id in self._seen_ids:
                self._duplicates += 1
                return False

            if len(self._events) == self.max_events and self._events:
                old_event = self._events[0]
                self._seen_ids.discard(old_event.id)
                self._by_level[old_event.level] -= 1
                self._by_service[old_event.service] -= 1

            self._events.append(event)
            self._seen_ids.add(event.id)
            self._by_level[event.level] += 1
            self._by_service[event.service] += 1
            return True

    def list_events(self) -> list[LogEvent]:
        with self._lock:
            return list(self._events)

    def metrics(self) -> Metrics:
        with self._lock:
            return Metrics(
                total_received=self._total_received,
                total_stored=len(self._events),
                duplicates=self._duplicates,
                by_level={key: value for key, value in self._by_level.items() if value > 0},
                by_service={key: value for key, value in self._by_service.items() if value > 0},
            )
