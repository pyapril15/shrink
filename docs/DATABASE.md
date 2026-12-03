# Database design notes

## SQL and NoSQL
| Data | Store | Why |
|---|---|---|
| Users, links, clicks, audit log | **SQLite locally; Supabase PostgreSQL in production** | Relational storage, constraints (unique usernames/codes), transactions, ad-hoc analytics queries |
| Redirect cache, rate-limit counters | **Upstash Redis REST** (key-value, NoSQL) | Built-in expiry and atomic counters, accessed over HTTPS |
| Click queue | **Upstash Redis Streams** | Ordered, acknowledged delivery |
| Live updates | SQLite polling over WebSocket | Uses persisted clicks; no Redis Pub/Sub subscription required |

*Would MongoDB or DynamoDB fit?* Links are a pure key-value lookup, so a key-value store is a legitimate choice for that one
table at huge scale. Users/ownership/audit are relational, so we keep one relational source of truth and add the cache next to it.

## Normalization
- Users, links, clicks and audit entries are separate tables (3NF): no repeated owner details, no repeated user names in links.
- **Deliberate denormalization:** `urls.click_count` duplicates `COUNT(clicks)` so the links list needs no aggregate over a huge table.
  It is updated atomically (`SET n = n + k`) in the same transaction that inserts the click rows, and `click_count` equals the number of click rows for links created after the event pipeline existed.
- `clicks.referrer/device/browser` store short normalized labels instead of raw headers: smaller rows, cheap `GROUP BY`.

## Indexes and query optimization
See the index table in [ER](ER.md). Habits used throughout:
- Every list endpoint is **paginated** (`limit` ≤ 100) and ordered by an indexed column.
- Analytics filter by `(url_id, clicked_at)` and aggregate in SQL, never in Python.
- The local app opens the SQLite file from the working directory; Docker shares its database volume with the API, worker, and migration service.

SQLite allows one writer at a time, so this configuration is intended for local development and testing rather than production traffic.

**Inspect an index** in a local SQLite client (for example, open `backend/shrink.db`):
```sql
EXPLAIN QUERY PLAN SELECT * FROM urls WHERE short_code = '4c92';
```
The result should show an index search for `short_code`.

## Transactions
- One request = one transaction, committed by the router (unit of work, [ADR 0008](adr/0008-unit-of-work.md)). A link and its audit entry commit together or not at all.
- Short-code generation is `INSERT` → read `id` → `UPDATE short_code` in one transaction.
- `click_count` uses an atomic SQL increment, not read-modify-write in Python, so concurrent clicks cannot lose counts.
- Idempotency: unique `clicks.event_id` plus a pre-check makes queue redelivery harmless.
