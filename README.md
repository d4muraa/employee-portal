<p align="center">
  <img src="docs/assets/banner.svg" alt="Employee Portal Security Lifecycle" width="100%">
</p>

A fictional HR application built to practise the software security lifecycle end to end: secure development, manual AppSec testing, DevSecOps, detection engineering, and controlled peer testing.

> **Status:** Phase 1 (Development) is complete and its evidence is in [`docs/evidence`](docs/evidence). Phase 2 (AppSec) is next.
> All data is dummy data. Not for production use. The application UI is in Indonesian.

<p align="center">
  <img src="docs/assets/roadmap.svg" alt="Roadmap: phase 1 complete, phase 2 next" width="100%">
</p>

## What is built

| Area | Present in the code |
|---|---|
| Application | Flask app factory, SQLAlchemy models, Alembic migrations |
| Authentication | Login, logout, hashed passwords, inactive-account check, session invalidation |
| Authorization | Role checks plus object ownership checks, enforced on the server |
| HR workflow | Profile, payslips (list and detail), leave requests with HR approve/reject and decision history |
| Hardening | CSRF, security headers, login rate limits, generic login errors |
| Telemetry | JSON Lines audit log on a persistent, rotated volume |
| Delivery | Docker Compose with healthchecks, a one-shot migration container, and a non-superuser database role |
| Tests | pytest suite covering auth, RBAC, IDOR, leave workflow, CSRF, rate limits, audit redaction, headers, and Compose policy |
| Docs | ADRs, threat model, decisions log, and sanitised evidence |

**Deferred to Phase 1b** ([ADR-001](docs/adr/001-defer-p1-features.md)): user administration, search, and uploads.

## Architecture

<p align="center">
  <img src="docs/assets/architecture.svg" alt="Architecture: browser, web, db, migrate, audit volume, Wazuh planned" width="100%">
</p>

- Only `127.0.0.1:8000` is published to the host. The database has no published port.
- The `migrate` container applies the schema as the database owner, then exits. The `web` container starts afterwards and connects with a DML-only role (`portal_app`).
- The browser is never trusted: every permission is re-checked on the server.

## Roles and permissions

| Action | Employee | HR | Admin |
|---|:-:|:-:|:-:|
| View own payslips and profile | ✅ | ✅ | ✅ |
| List all employees' payslips | ❌ | ✅ | ❌ |
| Submit and view own leave requests | ✅ | ✅ | ✅ |
| List all leave requests | ❌ | ✅ | ✅ |
| Approve or reject leave (never their own) | ❌ | ✅ | ❌ |
| Open `/admin` | ❌ | ❌ | ✅ |

## Security highlights

| Control | Implementation |
|---|---|
| Access control | Server-side role checks; ownership checks on payslips against IDOR |
| Leave decisions | HR only; nobody can decide their own request; atomic update prevents double decisions |
| Passwords | scrypt hashes; CLI enforces a minimum of 8 characters |
| Login | Per-account (5 per 10 min) and per-IP (20 per 10 min) rate limits; dummy hash check to reduce username enumeration by response timing |
| Forms and sessions | Global CSRF protection; `HttpOnly`, `SameSite=Lax` cookies; `Secure` flag via `SESSION_COOKIE_SECURE` |
| HTTP headers | `Content-Security-Policy`, `X-Content-Type-Options`, `Referrer-Policy`, HSTS over HTTPS |
| Audit trail | JSON Lines in UTC, including 401, 403, 429, and CSRF failures; no passwords or payslip amounts in logs |
| Containers | App runs as non-root; the app uses a non-superuser database role; the database is not published to the host |

## Quick start

```bash
git clone https://github.com/d4muraa/employee-portal.git
cd employee-portal
cp .env.example .env          # PowerShell: Copy-Item .env.example .env
```

Fill in every empty value in `.env` (`SECRET_KEY`, `POSTGRES_PASSWORD`, `APP_DB_USER`, `APP_DB_PASSWORD`); the comments in the file show how to generate each one. Keep `SESSION_COOKIE_SECURE=false` for local HTTP and set it to `true` behind HTTPS. Then:

```bash
docker compose up --build -d
docker compose exec web python create_user.py     # repeat for each account
docker compose exec web python seed_payslips.py   # needs users "Daffa" and "Budi"
```

Open <http://127.0.0.1:8000>. A one-shot `migrate` container applies the migrations before `web` starts.

## Tests

```bash
python -m venv .venv
source .venv/bin/activate      # PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest
```

Recorded run: 65 tests passed on 2026-12-08 ([output](docs/evidence/pytest-2026-12-08.txt)).

## Evidence

Collected from a clean clone with an empty database on 2026-12-08, following only this README.

| Evidence | File |
|---|---|
| Test run | [`pytest-2026-12-08.txt`](docs/evidence/pytest-2026-12-08.txt) |
| Container status (`db` and `web` healthy, no published database port) | [`compose-ps-2026-12-08.txt`](docs/evidence/compose-ps-2026-12-08.txt) |
| Migrations applied from an empty database | [`migrate-log-2026-12-08.txt`](docs/evidence/migrate-log-2026-12-08.txt) |

| Admin | HR | Employee |
|:-:|:-:|:-:|
| <img src="docs/evidence/login-admin-2026-12-08.png" alt="Admin dashboard" width="300"> | <img src="docs/evidence/login-hr-2026-12-08.png" alt="HR dashboard" width="300"> | <img src="docs/evidence/login-employee-2026-12-08.png" alt="Employee dashboard" width="300"> |

## Documentation

- [Architecture decisions (ADR-001, ADR-002)](docs/adr)
- [Decisions log](docs/decisions.md)
- [Initial threat model](docs/threat-model/initial-threat-model.md)
- [Security testing notes](docs/security-testing.md)

## Project layout

```text
app/                 Flask application (routes, models, templates, utilities)
migrations/          Alembic migrations
tests/               pytest suite
docs/                ADRs, threat model, decisions log, evidence, assets
infra/postgres/      Database initialisation
.github/workflows/   CI workflow (Phase 3 groundwork)
compose.yaml         App, database, and migration services
Dockerfile           Non-root application image
create_user.py       Create an account and profile from the CLI
reset_password.py    Reset a password and invalidate old sessions
seed_payslips.py     Load dummy payslips
```

## Known limitations

- The UI is minimal (plain HTML with basic styling).
- Admin can view the leave list (read-only). Whether that fits least privilege is still under review.
- Rate limit counters are kept in memory and reset on restart.
- Audit logs survive container recreation but are not yet shipped anywhere (Wazuh comes in Phase 4).
- `SESSION_COOKIE_SECURE` defaults to `false` for local development.
- A GitHub Actions workflow exists as Phase 3 groundwork. Its results are not part of the Phase 1 evidence.

## Ethics

Testing is performed only on environments I own or am authorized to test. All accounts and data are fictional.