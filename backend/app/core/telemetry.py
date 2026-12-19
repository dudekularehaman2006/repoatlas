"""Lightweight Prometheus-compatible observability metrics for RepoAtlas."""

from __future__ import annotations

import threading
import time


class TelemetryStore:
    """Thread-safe in-process counters and latency gauges exposed at /metrics."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.started_at = time.time()
        self.requests_total = 0
        self.analyses_total = 0
        self.cache_hits_total = 0
        self.cache_misses_total = 0
        self.pdf_renders_total = 0
        self.secrets_redacted_total = 0
        self.last_analysis_ms = 0.0

    def record_request(self) -> None:
        with self._lock:
            self.requests_total += 1

    def record_analysis(self, duration_ms: float, cache_hit: bool, redacted_secrets: int) -> None:
        with self._lock:
            self.analyses_total += 1
            self.last_analysis_ms = round(duration_ms, 2)
            if cache_hit:
                self.cache_hits_total += 1
            else:
                self.cache_misses_total += 1
                self.secrets_redacted_total += redacted_secrets

    def record_pdf_render(self) -> None:
        with self._lock:
            self.pdf_renders_total += 1

    def to_prometheus(self) -> str:
        with self._lock:
            uptime = round(time.time() - self.started_at, 1)
            lines = [
                "# HELP repoatlas_uptime_seconds Server uptime in seconds.",
                "# TYPE repoatlas_uptime_seconds gauge",
                f"repoatlas_uptime_seconds {uptime}",
                "# HELP repoatlas_requests_total Total HTTP requests handled.",
                "# TYPE repoatlas_requests_total counter",
                f"repoatlas_requests_total {self.requests_total}",
                "# HELP repoatlas_analyses_total Total repository blueprint analyses.",
                "# TYPE repoatlas_analyses_total counter",
                f"repoatlas_analyses_total {self.analyses_total}",
                "# HELP repoatlas_cache_hits_total Blueprint commit-SHA cache hits.",
                "# TYPE repoatlas_cache_hits_total counter",
                f"repoatlas_cache_hits_total {self.cache_hits_total}",
                "# HELP repoatlas_cache_misses_total Blueprint commit-SHA cache misses.",
                "# TYPE repoatlas_cache_misses_total counter",
                f"repoatlas_cache_misses_total {self.cache_misses_total}",
                "# HELP repoatlas_pdf_renders_total Total PDF dossiers compiled.",
                "# TYPE repoatlas_pdf_renders_total counter",
                f"repoatlas_pdf_renders_total {self.pdf_renders_total}",
                "# HELP repoatlas_secrets_redacted_total Total leaked secrets masked.",
                "# TYPE repoatlas_secrets_redacted_total counter",
                f"repoatlas_secrets_redacted_total {self.secrets_redacted_total}",
                "# HELP repoatlas_last_analysis_duration_ms Duration of last analysis in ms.",
                "# TYPE repoatlas_last_analysis_duration_ms gauge",
                f"repoatlas_last_analysis_duration_ms {self.last_analysis_ms}",
            ]
        return "\n".join(lines) + "\n"

    def to_dict(self) -> dict:
        with self._lock:
            return {
                "uptime_seconds": round(time.time() - self.started_at, 1),
                "requests_total": self.requests_total,
                "analyses_total": self.analyses_total,
                "cache_hits_total": self.cache_hits_total,
                "cache_misses_total": self.cache_misses_total,
                "pdf_renders_total": self.pdf_renders_total,
                "secrets_redacted_total": self.secrets_redacted_total,
                "last_analysis_ms": self.last_analysis_ms,
            }


telemetry = TelemetryStore()
