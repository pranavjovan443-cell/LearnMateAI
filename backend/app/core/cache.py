import json
import logging
import threading
import time
from collections import defaultdict, deque
from typing import Any, Deque, Dict, Optional, Tuple

from app.core.config import settings

logger = logging.getLogger("cache")


class CacheBackend:
    """Redis-backed cache & sliding-window rate limiter with transparent in-memory fallback."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._mem_cache: Dict[str, Tuple[float, str]] = {}
        self._rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)
        self._redis = None
        self._mode = "memory"

        if settings.REDIS_URL:
            try:
                import redis  # type: ignore

                client = redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1.5)
                client.ping()
                self._redis = client
                self._mode = "redis"
                logger.info("Connected to Redis cache/rate-limit backend.")
            except Exception as exc:
                logger.warning("Redis unavailable (%s); using in-memory fallback.", exc)

    @property
    def mode(self) -> str:
        return self._mode

    def get_json(self, key: str) -> Optional[Any]:
        if self._redis is not None:
            try:
                raw = self._redis.get(key)
                return json.loads(raw) if raw else None
            except Exception:
                pass
        with self._lock:
            entry = self._mem_cache.get(key)
            if not entry:
                return None
            exp, raw = entry
            if time.time() > exp:
                del self._mem_cache[key]
                return None
            return json.loads(raw)

    def set_json(self, key: str, value: Any, ttl_seconds: int = 120) -> None:
        raw = json.dumps(value, default=str)
        if self._redis is not None:
            try:
                self._redis.setex(key, ttl_seconds, raw)
                return
            except Exception:
                pass
        with self._lock:
            self._mem_cache[key] = (time.time() + ttl_seconds, raw)

    def delete(self, key: str) -> None:
        if self._redis is not None:
            try:
                self._redis.delete(key)
                return
            except Exception:
                pass
        with self._lock:
            self._mem_cache.pop(key, None)

    def check_rate_limit(self, bucket_key: str, limit: int, window_seconds: int = 60) -> Tuple[bool, int]:
        """Returns (allowed, remaining_requests) for a sliding time window."""
        now = time.time()
        if self._redis is not None:
            try:
                rkey = f"rl:{bucket_key}"
                pipe = self._redis.pipeline()
                pipe.zremrangebyscore(rkey, 0, now - window_seconds)
                pipe.zadd(rkey, {f"{now}:{time.monotonic_ns()}": now})
                pipe.zcard(rkey)
                pipe.expire(rkey, window_seconds)
                _, _, count, _ = pipe.execute()
                allowed = count <= limit
                return allowed, max(0, limit - int(count))
            except Exception:
                pass

        with self._lock:
            dq = self._rate_buckets[bucket_key]
            cutoff = now - window_seconds
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= limit:
                return False, 0
            dq.append(now)
            return True, max(0, limit - len(dq))


cache = CacheBackend()
