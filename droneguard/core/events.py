"""Thread-safe event bus. Every event is also appended to the flight's event timeline (derived output)."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path


class EventBus:
    def __init__(self):
        self._subs, self._lock, self._file = [], threading.Lock(), None
        self.history: list[dict] = []

    def attach_timeline(self, path: Path | None):
        with self._lock:
            if self._file:
                self._file.close()
            self._file = None
            self.history = []
            if path:
                path.parent.mkdir(parents=True, exist_ok=True)
                self._file = open(path, "a", encoding="utf-8")

    def subscribe(self, callback):
        self._subs.append(callback)

    def emit(self, kind: str, data: dict | None = None, persist: bool = True) -> dict:
        event = {"t_utc_ms": time.time_ns() // 1_000_000, "kind": kind, "data": data or {}}
        with self._lock:
            if persist:
                self.history.append(event)
                if self._file:
                    self._file.write(json.dumps(event) + "\n")
                    self._file.flush()
        for callback in list(self._subs):
            try:
                callback(event)
            except Exception:  # a broken UI subscriber must never stop evidence collection
                pass
        return event
