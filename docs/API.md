# API design

## REST conventions
- Resources are nouns, versioned under `/api/v1`. JSON in, JSON out. Interactive docs: `/docs` (OpenAPI).
- Status codes carry meaning: 200/201/204 success, 401 not authenticated, 403 wrong role, 404 not found or not yours, 410 disabled link, 422 invalid input, 429 rate limited, 503 not ready.
- Lists are paginated with `limit` (max 100) and `offset`.
- Errors look like `{"detail": "..."}`; 422 uses a list of field errors; 500 adds a `request_id` to quote in bug reports.
- Every response has `X-Request-ID`; limited routes add `X-RateLimit-Limit/Remaining`; 429 adds `Retry-After`.

## Gemini assistant
`POST /api/v1/assistant/chat` requires authentication and is limited to 10 requests per minute per user. The request accepts a message (up to 2,000 characters) and up to eight recent turns. The response includes a natural-language message and up to three optional `create_link` or `delete_link` suggestions. Suggestions are never executed by the API; the user must confirm in the frontend, which then uses the existing link endpoints.

The backend sends the prompt, recent conversation, selected short codes, and aggregate click/link metrics to Google Gemini. It does not add stored destination URLs, credentials, or account names/IDs to this context; URLs typed into the conversation are sent as part of the prompt. The Gemini request uses `store=false`; do not include sensitive information in prompts. A Gemini API key is optional for the rest of the app and is read from `GEMINI_API_KEY`.

## Contract
The contract is the Pydantic models in `backend/app/api/schemas.py`, published automatically as OpenAPI at `/openapi.json`.
The frontend never builds URLs itself: all calls go through `frontend/src/api.js`.

## Versioning
Path-based (`/api/v1`). Rules: adding optional fields or new endpoints is **not** a breaking change; removing/renaming fields or changing meaning is, and ships as `/api/v2` while v1 keeps working for a deprecation period (announce with a `Deprecation` header). The short-link redirect path `/{code}` is a public promise and never versioned.

## WebSocket protocol
`WS /api/v1/ws/links/{code}`: all messages are JSON text.

| Direction | Message | Meaning |
|---|---|---|
| client → server | `{"token": "<JWT>"}` | first message, within 5 s (not in the URL: URLs are logged) |
| server → client | `{"type":"ready"}` | authenticated and ready |
| server → client | `{"type":"click","url_id":1,"ts":"...","referrer":"...","device":"...","browser":"..."}` | one per click |
| server → client | `{"type":"error","message":"..."}` | then the socket closes |

Close codes: `4401` not authenticated, `4404` not your link, `1011` server problem. The browser reconnects every 5 s on network drops but not after 4401/4404.
The WebSocket polls persisted SQLite click rows every 500 ms. Clicks queued through Upstash appear after the worker writes them to SQLite; direct-fallback clicks appear as soon as the API records them.

## Event schema (click events)
Published on Upstash Redis Stream `clicks:stream`; all fields are strings.

| Field | Example | Notes |
|---|---|---|
| `event_id` | `0b6c...` (UUID) | idempotency key |
| `url_id` | `42` | |
| `ts` | `2026-01-01T10:00:00+00:00` | when the click happened |
| `referrer`, `user_agent` | raw headers, ≤ 512 chars | parsed by the worker, not on the hot path |
| `request_id` | `a1b2c3d4e5f6a7b8` | correlates with the access log |

Evolving the schema: add fields only; consumers ignore unknown fields. Bad events are dead-lettered to `clicks:dead`.

## REST vs GraphQL
See [ADR 0010](adr/0010-rest-over-graphql.md). Short version: a handful of fixed resources, simple caching, and public redirects favour REST; GraphQL pays off when many different clients need many shapes of the same graph.

## Service-to-service communication
| From → to | Style | Why |
|---|---|---|
| API → worker | **Asynchronous**, via Upstash Redis Stream | The caller must not wait; the worker can be slow or down |
| API → WebSocket | SQLite polling | Upstash REST does not offer a Pub/Sub subscriber |
| API → GitHub | Synchronous HTTPS with a 10 s timeout | Needs the answer to continue; failures are handled and shown to the user |
| If services were split | gRPC or HTTP for queries that need an answer now; events for facts other services react to | Rule of thumb: *commands and questions → sync, facts → events* |
