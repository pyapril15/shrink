"""Bounded-timeout Upstash REST client with a simple circuit breaker."""
import json
import logging
import time
from typing import Any

import httpx

from app.core import config

log = logging.getLogger("redis")


class UpstashRedisError(Exception):
    """Upstash REST returned an error or could not be reached."""


class UpstashRedisClient:
    def __init__(self, url: str, token: str):
        self._url = url
        self._http = httpx.Client(
            timeout=httpx.Timeout(config.UPSTASH_REDIS_TIMEOUT_SECONDS),
            headers={"Authorization": f"Bearer {token}"},
        )

    def _execute(self, *command: str | int) -> Any:
        try:
            response = self._http.post(self._url, json=list(command))
            response.raise_for_status()
            payload = response.json()
        except httpx.TimeoutException as exc:
            raise UpstashRedisError("Upstash Redis request timed out") from exc
        except httpx.HTTPStatusError as exc:
            raise UpstashRedisError(
                f"Upstash Redis returned HTTP {exc.response.status_code}"
            ) from exc
        except httpx.HTTPError as exc:
            raise UpstashRedisError("Could not reach Upstash Redis") from exc
        except json.JSONDecodeError as exc:
            raise UpstashRedisError("Upstash Redis returned invalid JSON") from exc

        if not isinstance(payload, dict):
            raise UpstashRedisError("Upstash Redis returned an invalid response")
        if "error" in payload:
            raise UpstashRedisError(str(payload["error"]))
        if "result" not in payload:
            raise UpstashRedisError("Upstash Redis response is missing its result")
        return payload["result"]

    @staticmethod
    def _stream_fields(values: Any) -> dict[str, str]:
        if isinstance(values, dict):
            return {str(key): str(value) for key, value in values.items()}
        if not isinstance(values, list) or len(values) % 2:
            raise UpstashRedisError("Upstash Redis returned malformed stream fields")
        return {
            str(values[index]): str(values[index + 1])
            for index in range(0, len(values), 2)
        }

    @classmethod
    def _stream_entries(cls, values: Any) -> list[tuple[str, dict[str, str]]]:
        if not isinstance(values, list):
            raise UpstashRedisError("Upstash Redis returned malformed stream entries")
        entries = []
        for item in values:
            if not isinstance(item, list) or len(item) != 2:
                raise UpstashRedisError("Upstash Redis returned malformed stream entry")
            message_id, fields = item
            entries.append((str(message_id), cls._stream_fields(fields)))
        return entries

    def ping(self) -> str:
        return self._execute("PING")

    def get(self, key: str) -> str | None:
        return self._execute("GET", key)

    def set(self, key: str, value: str, ex: int | None = None) -> str:
        command: list[str | int] = ["SET", key, value]
        if ex is not None:
            command.extend(["EX", ex])
        return self._execute(*command)

    def delete(self, key: str) -> int:
        return self._execute("DEL", key)

    def incr(self, key: str) -> int:
        return self._execute("INCR", key)

    def ttl(self, key: str) -> int:
        return self._execute("TTL", key)

    def expire(self, key: str, seconds: int) -> int:
        return self._execute("EXPIRE", key, seconds)

    def xadd(
        self,
        key: str,
        fields: dict[str, str],
        maxlen: int | None = None,
        approximate: bool = True,
    ) -> str:
        command: list[str | int] = ["XADD", key]
        if maxlen is not None:
            command.extend(["MAXLEN", "~" if approximate else "=", maxlen])
        command.append("*")
        for field, value in fields.items():
            command.extend([field, value])
        return self._execute(*command)

    def xlen(self, key: str) -> int:
        return self._execute("XLEN", key)

    def xgroup_create(self, key: str, group: str, id: str, mkstream: bool) -> str:
        command: list[str | int] = ["XGROUP", "CREATE", key, group, id]
        if mkstream:
            command.append("MKSTREAM")
        return self._execute(*command)

    def xautoclaim(
        self,
        key: str,
        group: str,
        consumer: str,
        min_idle_time: int,
        start_id: str,
        count: int,
    ) -> list[Any]:
        result = self._execute(
            "XAUTOCLAIM", key, group, consumer, min_idle_time, start_id, "COUNT", count
        )
        if not isinstance(result, list) or len(result) < 2:
            raise UpstashRedisError("Upstash Redis returned malformed XAUTOCLAIM data")
        return [result[0], self._stream_entries(result[1]), *result[2:]]

    def xreadgroup(
        self,
        group: str,
        consumer: str,
        streams: dict[str, str],
        count: int,
    ) -> list[tuple[str, list[tuple[str, dict[str, str]]]]]:
        command: list[str | int] = ["XREADGROUP", "GROUP", group, consumer, "COUNT", count]
        command.extend(["STREAMS", *streams.keys(), *streams.values()])
        result = self._execute(*command)
        if result is None:
            return []
        if not isinstance(result, list):
            raise UpstashRedisError("Upstash Redis returned malformed XREADGROUP data")
        normalized = []
        for item in result:
            if not isinstance(item, list) or len(item) != 2:
                raise UpstashRedisError("Upstash Redis returned malformed XREADGROUP entry")
            stream, entries = item
            normalized.append((str(stream), self._stream_entries(entries)))
        return normalized

    def xpending(
        self,
        key: str,
        group: str,
        start: str,
        end: str,
        count: int,
    ) -> list[list[Any]]:
        result = self._execute("XPENDING", key, group, start, end, count)
        if not isinstance(result, list):
            raise UpstashRedisError("Upstash Redis returned malformed XPENDING data")
        if any(not isinstance(item, list) or len(item) < 4 for item in result):
            raise UpstashRedisError("Upstash Redis returned malformed XPENDING entry")
        return result

    def xack(self, key: str, group: str, *message_ids: str) -> int:
        return self._execute("XACK", key, group, *message_ids)


_client = (
    UpstashRedisClient(config.UPSTASH_REDIS_REST_URL, config.UPSTASH_REDIS_REST_TOKEN)
    if config.UPSTASH_REDIS_REST_URL
    else None
)
_down_until = 0.0


def get_client() -> UpstashRedisClient | None:
    return None if _client is None or time.monotonic() < _down_until else _client


def mark_down(exc: Exception) -> None:
    global _down_until
    _down_until = time.monotonic() + config.REDIS_RETRY_AFTER_SECONDS
    log.warning("Redis unavailable (%s). Skipping for %ss.", exc.__class__.__name__, config.REDIS_RETRY_AFTER_SECONDS)


def reset() -> None:
    """Reset circuit state (used in tests)."""
    global _down_until
    _down_until = 0.0


def is_up() -> bool:
    client = get_client()
    if client is None:
        return False
    try:
        return bool(client.ping())
    except UpstashRedisError as exc:
        mark_down(exc)
        return False
