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
| N1 | Redirects are fast | Redis cache, work done after the response |
| N2 | Read-heavy traffic scales | Stateless API replicas behind a gateway |
| N3 | Survives component failure | Works without Redis; queue survives worker downtime; health checks |
| N4 | Secure by default | Argon2, short-lived JWT, rate limits, URL validation, RBAC, TLS, non-root containers |
| N5 | Observable | JSON logs with request ids, Prometheus metrics, alerts |
| N6 | Recoverable | Daily backups, tested restore |
| N7 | Maintainable | Layered code, migrations, 57 automated tests, CI, ADRs |
| N8 | Cheap to run | One small VPS runs everything |

## Constraints
- Python backend managed with **uv**; React frontend; PostgreSQL; Redis.
- Must run on one small Linux server with Docker.
- Solo-developer scope: favour simple, explainable designs over fashionable ones.

## Assumptions
- Short links are public by design (the code is not a secret).
- Traffic is far more reads (redirects) than writes (link creation).
- A few seconds of delay before a click appears in analytics is acceptable.

## Out of scope
Custom aliases, link expiry, QR codes, teams/workspaces, paid plans, scanning target pages for malware,
multi-region deployment. See [HLD limitations](HLD.md#known-limitations).
