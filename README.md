# Employee Portal Security Lifecycle

A fictional HR application (Flask, PostgreSQL, Docker) used to practise the software security lifecycle: build it, break it on purpose, fix it, and gate it in CI.

[![CI & Security Checks](https://github.com/d4muraa/employee-portal/actions/workflows/ci.yml/badge.svg)](https://github.com/d4muraa/employee-portal/actions/workflows/ci.yml) ![Tests](https://img.shields.io/badge/pytest-71%20passed-2e7d32) ![AppSec](https://img.shields.io/badge/AppSec-3%20findings%20closed-c0392b) ![Python](https://img.shields.io/badge/Python-3.13-0079d3)

**Contents:** [Architecture](#architecture) · [Results](#results) · [CI Pipeline](#ci-pipeline) · [Quick Start](#quick-start) · [Gaps](#gaps) · [Documentation](#documentation)

> All accounts and data are dummy data. Not for production use. The application UI is in Indonesian.

## Architecture

![Architecture](docs/assets/architecture.svg)

| Component | Role | Details |
|---|---|---|
| `web` | Application | Flask on Gunicorn, non-root, bound to `127.0.0.1:8000` |
| `db` | Data store | PostgreSQL 17, private network only |
| `migrate` | One-shot schema migration | Runs as the database owner, then exits |
| Audit volume | Security telemetry | JSON Lines, rotated at 10 MB with 5 backups |

The application connects with a DML-only role (`portal_app`), and every permission is re-checked on the server.

### Roles

| Action | Employee | HR | Admin |
|---|:-:|:-:|:-:|
| View own payslips and profile | ✅ | ✅ | ✅ |
| List all employees' payslips | ❌ | ✅ | ❌ |
| Submit and view own leave requests | ✅ | ✅ | ✅ |
| List all leave requests | ❌ | ✅ | ✅ |
| Approve or reject leave (never their own) | ❌ | ✅ | ❌ |
| Open `/admin` | ❌ | ❌ | ✅ |

## Results

![AppSec findings](docs/assets/appsec-results.svg)

Each vulnerability was introduced deliberately on a local, never-pushed `lab/vulnerable` branch to show that a test catches it.

| ID | Finding | CVSS v3.1 | Root cause | Status | Report |
|---|---|---|---|---|---|
| APPSEC-001 | Broken object level authorization on payslips | 6.5 Medium | Query did not filter by owner | Closed | [Report](reports/appsec/APPSEC-001.md) |
| APPSEC-002 | Vertical privilege escalation on leave approval | 6.5 Medium | Role list included `employee` | Closed | [Report](reports/appsec/APPSEC-002.md) |
| APPSEC-003 | Stored XSS (HTML injection) in leave reason | 5.4 Medium | Jinja `\|safe` on user input | Closed | [Report](reports/appsec/APPSEC-003.md) |

> **Limitation:** APPSEC-003 proves HTML injection only. Script execution, and whether the CSP would block it, was not tested.

| Vulnerable | Fixed |
|---|---|
| ![Alice reads Bob's payslip](reports/appsec/assets/APPSEC-001_01_vulnerable_alice-reads-bob.png) | ![Alice gets 404](reports/appsec/assets/APPSEC-001_02_fixed_alice-gets-404.png) |
| ![Markup rendered in HR view](reports/appsec/assets/APPSEC-003_01_vulnerable.png) | ![Markup shown as text](reports/appsec/assets/APPSEC-003_02_fixed.png) |

## CI Pipeline

![CI security pipeline](docs/assets/pipeline.svg)

What blocks a build and what is only ticketed is written down in the [quality gate policy](security/policies/quality-gate.md).

| Triage | Outcome |
|---|---|
| Debian CVEs in the image (76 High, 7 Critical) | Fixed by patching OS packages in the `Dockerfile` ([notes](docs/security-testing.md)) |
| 6 CVEs in packages vendored inside `pip` | Fixed by removing `pip` from the runtime image ([TRIAGE-001](reports/triage/exceptions.md)) |
| ZAP Baseline: 7 warnings | 5 after fixes; CSP, Permissions-Policy and caching resolved ([TRIAGE-002](reports/triage/exceptions.md)) |
| Accepted exceptions | EXC-001 (false positive) and EXC-002 (low risk), both expire 2027-03-12 |

## Security Controls

| Control | Implementation |
|---|---|
| Access control | Server-side role checks and object ownership checks |
| Leave decisions | HR only, no self-decision, atomic update against double decisions |
| Passwords | scrypt hashes, minimum 8 characters in the CLI |
| Login | Rate limits per account (5 per 10 min) and per IP (20 per 10 min), dummy hash against timing enumeration |
| Sessions and forms | CSRF protection, `HttpOnly` and `SameSite=Lax` cookies, server-side session invalidation |
| HTTP headers | CSP, Permissions-Policy, `nosniff`, Referrer-Policy, `no-store`, HSTS over HTTPS |
| Audit trail | UTC JSON Lines with request ID, covering logins, payslip reads, leave actions, 401, 403, 429 and CSRF failures |

## Quick Start

```bash
git clone https://github.com/d4muraa/employee-portal.git
cd employee-portal
cp .env.example .env          # PowerShell: Copy-Item .env.example .env
```

Fill in every empty value in `.env` (the comments show how to generate each one). Keep `SESSION_COOKIE_SECURE=false` for local HTTP. Then:

```bash
docker compose up --build -d
docker compose exec web python create_user.py     # repeat for each account
docker compose exec web python seed_payslips.py   # needs users "Daffa" and "Budi"
```

Open <http://127.0.0.1:8000>.

Run the tests:

```bash
python -m venv .venv
source .venv/bin/activate      # PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest
```

## Gaps

| Gap | Current state | Next step |
|---|---|---|
| Detection | Audit log is ingested into Wazuh (Phase 4) | Tune correlation rules and alerting |
| DAST coverage | Unauthenticated, HTTP only; HSTS and the `Secure` cookie flag are untested | Scan authenticated pages over HTTPS |
| Staging | Temporary stack on the CI runner; no deployment record | Closed VM in Phase 4 |
| Rate limiting | Counters are in memory and reset on restart | Persistent storage |
| Supply chain | `bandit` and `pip-audit` not pinned; no build provenance | Pin versions, consider SLSA |
| Least privilege | Admin can view the leave list | Under review |

Not yet measured: MTTD and MTTR.

## Roadmap

| Phase | Scope | Status |
|---|---|---|
| 1. Development | Application, auth, RBAC, audit log, Docker | Done ([evidence](docs/evidence)) |
| 2. AppSec | Manual testing, reports, regression tests | Done |
| 3. DevSecOps | Security pipeline, SBOM, triage | Done, except persistent staging ([decision](docs/decisions.md)) |
| 4. Purple Team | Attack simulation and Wazuh detection | Done ([report](reports/wazuh/integration.md)) |

User administration, search and uploads are deferred ([ADR-001](docs/adr/001-defer-p1-features.md)).

## Documentation

```
├── app/              # Flask application
├── tests/            # pytest suite
├── reports/          # AppSec, DAST and triage reports
├── security/         # Quality gate, Semgrep rule, ZAP config
├── docs/             # ADRs, threat model, decisions, evidence
├── migrations/       # Alembic migrations
├── infra/postgres/   # Database initialisation
└── .github/          # CI workflow
```

- [Threat model](docs/threat-model/initial-threat-model.md)
- [Decisions log](docs/decisions.md)
- [Security testing notes](docs/security-testing.md)
- [Wazuh SIEM Integration](reports/wazuh/integration.md)
- [Detection Coverage & Metrics](reports/detection/coverage.md)

## Lessons Learned

- Hiding a button is not access control; the server has to refuse the request.
- Login proves who the user is, not which object they may read.
- A test is only evidence once it has failed against the vulnerable code.
- A green pipeline means the defined checks passed, not that the application is free of bugs.
- Scanner findings need triage before they become fixes or exceptions.

## Tools

Flask, PostgreSQL, Docker Compose, GitHub Actions, pytest, Bandit, Semgrep, pip-audit, Gitleaks, Trivy, Syft, OWASP ZAP

## Ethics

All testing was run against a local application with dummy data. Test only systems you own or are authorized to test.

## Note on AI Assistance

This project was developed with AI assistance (Claude) for research, troubleshooting, and documentation structuring. All hands-on execution (running commands, interpreting results, debugging failures, and making operational decisions) was performed directly by the author.

## Author

Daffa Murtadha, D4 Rekayasa Keamanan Siber, Politeknik Negeri Batam.