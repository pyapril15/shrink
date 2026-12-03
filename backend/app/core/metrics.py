"""
Prometheus metrics. Scraped from /metrics (blocked externally by nginx).
"""
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

HTTP_REQUESTS = Counter(
    "http_requests_total", "HTTP requests", ["method", "route", "status"]
)
HTTP_LATENCY = Histogram(
    "http_request_duration_seconds", "Request latency", ["method", "route"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)
# result: cache_hit | cache_miss | not_found | disabled
REDIRECTS = Counter("redirects_total", "Redirect outcomes", ["result"])
RATE_LIMITED = Counter("rate_limited_total", "Requests rejected 429", ["rule"])
# path: queued | direct (Redis down)
CLICK_EVENTS = Counter("click_events_total", "Click events by recording path", ["path"])
# outcome: processed | duplicate | retry | dead_lettered
WORKER_EVENTS = Counter("worker_events_total", "Worker event outcomes", ["outcome"])
STREAM_LENGTH = Gauge("click_stream_length", "Current entries in the click stream")


def observe_http(method: str, route: str, status: int, seconds: float) -> None:
    HTTP_REQUESTS.labels(method, route, str(status)).inc()
    HTTP_LATENCY.labels(method, route).observe(seconds)


def render() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
