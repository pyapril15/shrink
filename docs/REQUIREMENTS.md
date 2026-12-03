# Requirements and constraints

## Purpose
Let people turn long URLs into short ones, follow them quickly, and see how their links are used.

## Users
- **Visitor**: opens short links. Needs no account.
- **Member**: signs up (password or GitHub), creates/deletes links, views analytics.
- **Admin**: moderates links and reads the audit log.

## Functional requirements
| ID | Requirement |
|---|---|
| F1 | A visitor can follow a short link and is redirected to the original URL |
| F2 | A person can register, log in (password or GitHub) and log out |
| F3 | A member can create a short link for a valid public http(s) URL |
| F4 | A member can list and delete their own links |
| F5 | A member sees clicks per day, top referrers, devices, browsers for their links |
| F6 | The analytics view updates live while it is open |
| F7 | An admin can disable/re-enable any link and sees users and the audit log |
| F8 | Security-relevant actions are recorded in an audit log |

## Non-functional requirements
| ID | Requirement | How it is met |
|---|---|---|
| N1 | Redirects are fast | Optional Upstash cache, work done after the response |
| N2 | Survives local component failure | Works without Upstash; queued events survive worker downtime; health checks |
| N3 | Secure by default | Argon2, short-lived JWT, rate limits, URL validation, RBAC |
| N4 | Observable locally | Request-id logs, Prometheus metrics, health endpoints |
| N5 | Maintainable | Layered code, migrations, automated tests, ADRs |

## Constraints
- Python backend managed with **uv**; React frontend; SQLite is used locally, Supabase PostgreSQL in production, and Upstash Redis REST is optional.
- Docker Compose selects local SQLite or production Supabase PostgreSQL with `APP_ENV`, and runs migrations, API, frontend, and worker. Railway runs separate production frontend, API, and worker services.
- Solo-developer scope: favour simple, explainable designs over fashionable ones.

## Assumptions
- Short links are public by design (the code is not a secret).
- Traffic is far more reads (redirects) than writes (link creation).
- A few seconds of delay before a click appears in analytics is acceptable.

## Out of scope
Custom aliases, link expiry, QR codes, teams/workspaces, paid plans, and scanning target pages for malware.
