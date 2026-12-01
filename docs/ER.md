# Data model

```mermaid
erDiagram
  USERS ||--o{ URLS : owns
  URLS ||--o{ CLICKS : receives
  USERS ||--o{ AUDIT_LOGS : performs

  USERS {
    int id PK
    string username UK
    string password_hash "null for GitHub-only users"
    string role "user or admin"
    string github_id UK "null if no GitHub link"
    datetime created_at
  }
  URLS {
    int id PK
    string short_code UK
    string original_url
    int click_count "denormalised total"
    bool is_active "admins can disable"
    datetime created_at
    int user_id FK
  }
  CLICKS {
    int id PK
    int url_id FK
    datetime clicked_at
    string referrer
    string device
    string browser
    string event_id UK "idempotency key"
  }
  AUDIT_LOGS {
    int id PK
    datetime created_at
    int actor_id FK "null = anonymous or system"
    string action
    string target
    string ip
    string detail
  }
```

## Relationships
- A user owns many links; a link has exactly one owner.
- A link receives many clicks; clicks are append-only.
- A user performs many audited actions; anonymous actions (failed logins) have no actor.

## Indexes
| Index | Serves |
|---|---|
| `users.username` unique | login lookup, uniqueness |
| `users.github_id` unique | OAuth login lookup, one account per GitHub user |
| `urls.short_code` unique | **hot path**: every cache-missed redirect |
| `urls.user_id` | "my links" |
| `clicks (url_id, clicked_at)` | every analytics query: one link, one time range |
| `clicks.event_id` unique | idempotent event processing |
| `audit_logs.created_at`, `.action` | newest-first listing, filtering by action |

More reasoning: [DATABASE](DATABASE.md).
