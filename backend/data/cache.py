from datetime import datetime, timedelta
from typing import Any


class CacheManager:
    def __init__(self, ttl_minutes: int = 15):
        self._store: dict[str, dict] = {}
        self._ttl = timedelta(minutes=ttl_minutes)

    def set(self, key: str, value: Any) -> None:
        self._store[key] = {"data": value, "ts": datetime.now()}

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            return None
        return entry["data"]

    def is_stale(self, key: str) -> bool:
        entry = self._store.get(key)
        if entry is None:
            return True
        return datetime.now() - entry["ts"] > self._ttl

    def age_seconds(self, key: str) -> float:
        entry = self._store.get(key)
        if entry is None:
            return float("inf")
        return (datetime.now() - entry["ts"]).total_seconds()

    def clear(self) -> None:
        self._store.clear()


raw_data_cache = CacheManager(ttl_minutes=15)
scan_result_cache = CacheManager(ttl_minutes=15)
