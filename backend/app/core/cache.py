"""Commit-SHA blueprint cache supporting Redis (when configured) with in-memory TTL fallback."""

from __future__ import annotations

import os
import threading
import time
from typing import Any


class BlueprintCache:
    """Caches analyzed BlueprintResponse payloads by immutable repository snapshot key."""

    def __init__(self, ttl_seconds: int = 900) -> None:
        self.ttl_seconds = ttl_seconds
        self._lock = threading.Lock()
        self._mem: dict[str, tuple[float, str]] = {}
        self._redis = self._init_redis()

    def _init_redis(self) -> Any:
        redis_url = os.getenv("REDIS_URL", "").strip()
        if not redis_url:
            return None
        try:
            import redis  # type: ignore

            client = redis.from_url(redis_url, decode_responses=True, socket_timeout=1.5)
            client.ping()
            return client
        except Exception:
            return None

    @property
    def backend_name(self) -> str:
        return "redis" if self._redis is not None else "in-memory-ttl"

    def get(self, key: str) -> str | None:
        if self._redis is not None:
            try:
                return self._redis.get(key)
            except Exception:
                pass
        with self._lock:
            item = self._mem.get(key)
            if not item:
                return None
            expires_at, payload = item
            if time.time() > expires_at:
                self._mem.pop(key, None)
                return None
            return payload

    def set(self, key: str, value: str) -> None:
        if self._redis is not None:
            try:
                self._redis.setex(key, self.ttl_seconds, value)
                return
            except Exception:
                pass
        with self._lock:
            if len(self._mem) > 64:
                oldest_key = min(self._mem, key=lambda k: self._mem[k][0])
                self._mem.pop(oldest_key, None)
            self._mem[key] = (time.time() + self.ttl_seconds, value)


blueprint_cache = BlueprintCache()
