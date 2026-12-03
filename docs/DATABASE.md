# Database design notes

## SQL and NoSQL
| Data | Store | Why |
|---|---|---|
| Users, links, clicks, audit log | **PostgreSQL** (SQL) | Relationships, constraints (unique usernames/codes), transactions, ad-hoc analytics queries |
| Redirect cache, rate-limit counters | **Redis** (key-value, NoSQL) | Sub-millisecond reads, built-in expiry, atomic counters |
| Click queue, live updates | **Redis** Streams / Pub/Sub | Ordered, acknowledged delivery / fire-and-forget fan-out |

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
- Connection pooling (`pool_size=10`) with `pool_pre_ping`.

**Exercise: prove an index works.** In `psql` (`docker compose exec db psql -U shortener shortener`):
```sql
EXPLAIN ANALYZE SELECT * FROM urls WHERE short_code = '4c92';
-- expect: Index Scan using ix_urls_short_code
DROP INDEX ix_urls_short_code;  -- only in a scratch database!
EXPLAIN ANALYZE SELECT * FROM urls WHERE short_code = '4c92';
-- expect: Seq Scan: the cost grows with table size
```

## Transactions
- One request = one transaction, committed by the router (unit of work, [ADR 0008](adr/0008-unit-of-work.md)). A link and its audit entry commit together or not at all.
- Short-code generation is `INSERT` → read `id` → `UPDATE short_code` in one transaction.
- `click_count` uses an atomic SQL increment, not read-modify-write in Python, so concurrent clicks cannot lose counts.
- Idempotency: unique `clicks.event_id` plus a pre-check makes queue redelivery harmless.

## Replication
- PostgreSQL streaming replication copies the primary to one or more read-only replicas (asynchronous: replicas lag by milliseconds to seconds).
- The app is **already wired for it**: set `READ_DATABASE_URL` and analytics aggregate queries use the replica (`get_read_db`). Writes and ownership checks stay on the primary because a just-created link may not have reached the replica yet.
- In production use a managed service (RDS, Cloud SQL, Azure Database) that handles failover and replicas for you.

## Sharding and partitioning
Not implemented: one PostgreSQL primary comfortably handles this workload. The plan if it ever isn't:
1. **Partition `clicks` by month** (native PostgreSQL range partitioning on `clicked_at`): old data is dropped by detaching a partition, indexes stay small.
2. **Shard `urls` by `short_code`** (hash of the code → shard). Redirects look up by code, so each lookup hits exactly one shard. Cost: cross-shard queries ("all links of a user") need a user→shard mapping or scatter-gather, and the Base62-of-id scheme must move to per-shard id ranges or random codes ([ADR 0002](adr/0002-base62-codes.md)).
3. Keep users/audit on a single unsharded database.
