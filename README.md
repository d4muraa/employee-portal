# Employee Portal Security Lifecycle

A fictional HR application built to practise the software security lifecycle end to end, from secure development to detection engineering.

![Project progress](docs/progress.svg)

> **Current phase:** Phase 1 (Development) is complete in code; Phase 2 (AppSec) is next. All data is dummy data. Not for production use. The application UI is in Indonesian.

## Phase 1 Checklist

| Done |
|---|
| ✅ App factory, models, migrations |
| ✅ Login, logout, hashed passwords |
| ✅ Role-based access control |
| ✅ Payslip ownership check + HR list |
| ✅ Leave workflow (submit, approve, reject) |
| ✅ Employee profile |
| ✅ CSRF protection + security headers |
| ✅ Login rate limit (account + IP) |
| ✅ JSON audit log on a persistent volume |
| ✅ Docker Compose, healthchecks, DB role |
| ✅ pytest suite |
| ✅ [ADR-001](docs/adr/001-defer-p1-features.md), [ADR-002](docs/adr/002-tech-stack-flask-postgresql.md), [decisions log](docs/decisions.md) |
| ✅ [Initial threat model](docs/threat-model/initial-threat-model.md) |
| ✅ Minimal UI styling (CSP-compatible) |

"Done" means the item is present in the code. **Deferred to Phase 1b** (ADR-001): user administration, search, and uploads. **Next:** Phase 2, AppSec.

## Roadmap

1. **Development:** Flask, PostgreSQL, Docker *(complete in code)*
2. **AppSec:** manual testing and remediation *(next)*
3. **DevSecOps:** security pipeline and staging
4. **Detection:** Wazuh rules and response
5. **Peer test:** controlled external testing
6. **Portfolio:** metrics and reports

## Roles and Permissions

| Action | Employee | HR | Admin |
|---|:-:|:-:|:-:|
| View own payslips and profile | ✅ | ✅ | ✅ |
| List all employees' payslips | ❌ | ✅ | ❌ |
| Submit and view own leave requests | ✅ | ✅ | ✅ |
| List all leave requests | ❌ | ✅ | ✅ |
| Approve or reject leave (never their own) | ❌ | ✅ | ❌ |
| Open `/admin` | ❌ | ❌ | ✅ |

## Security Highlights

| Control | Implementation |
|---|---|
| Access control | Server-side role checks; ownership checks on payslips against IDOR |
| Leave decisions | HR only; nobody can decide their own request |
| Passwords | scrypt hashes; CLI enforces a minimum of 8 characters |
| Login | Per-account (5 per 10 min) and per-IP (20 per 10 min) rate limits; dummy hash check to reduce username enumeration by response timing |
| Forms and sessions | Global CSRF protection; `HttpOnly`, `SameSite=Lax` cookies; `Secure` flag via `SESSION_COOKIE_SECURE` |
| HTTP headers | `Content-Security-Policy`, `X-Content-Type-Options`, `Referrer-Policy`, HSTS over HTTPS |
| Audit trail | JSON Lines in UTC, including 401, 403, 429, and CSRF failures, stored on a Docker volume |
| Containers | App runs as non-root; the app connects with a non-superuser database role; the database is not published to the host |

## Quick Start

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

Open <http://127.0.0.1:8000>. Migrations run automatically when the `web` container starts.

## Tests

```bash
python -m venv .venv
source .venv/bin/activate      # PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest
```

Coverage areas: authentication, RBAC, payslip ownership (IDOR), leave workflow, profile, CSRF, rate limiting, app factory, and Compose security policy.

## Known Limitations

- The UI is minimal and the payslip detail page still returns plain text
- Rate limit counters are kept in memory and reset on restart
- Audit logs survive container recreation but are not yet shipped anywhere (Wazuh comes in Phase 4)
- `SESSION_COOKIE_SECURE` defaults to `false` for local development

## Ethics

Testing is performed only on environments I own or am authorized to test.