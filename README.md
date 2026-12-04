# Employee Portal Security Lifecycle

A fictional HR application built to practise the software security lifecycle end to end, from secure development to detection engineering.

![Project progress](docs/progress.svg)

> **Current phase:** 1, Development. All data is dummy data. Not for production use. The application UI is in Indonesian.

## Phase 1 Checklist

| Done | Remaining |
|---|---|
| ✅ App factory, models, migrations | ⬜ Employee profile |
| ✅ Login and logout | ⬜ ADRs and threat model |
| ✅ Role-based access control | ⬜ Verify from a clean clone |
| ✅ Payslip ownership check | ⬜ Minimal UI styling |
| ✅ Leave workflow | |
| ✅ CSRF and login rate limit | |
| ✅ JSON audit log | |
| ✅ Docker and Compose | |
| ✅ pytest test suite | |

"Done" means the item is present in the code. **Deferred to Phase 1b:** user administration, search, and uploads.

## Roadmap

1. **Development:** Flask, PostgreSQL, Docker *(in progress)*
2. **AppSec:** manual testing and remediation
3. **DevSecOps:** security pipeline and staging
4. **Detection:** Wazuh rules and response
5. **Peer test:** controlled external testing
6. **Portfolio:** metrics and reports

## Security Highlights

| Control | Implementation |
|---|---|
| Access control | Server-side role checks; payslip ownership check against IDOR |
| Leave decisions | HR only; nobody can decide their own request |
| Sessions and forms | Hashed passwords and global CSRF protection |
| Brute force | 5 login attempts per 10 minutes per IP |
| Audit trail | JSON Lines in UTC |
| Container | Non-root; database not published to the host |

## Quick Start

```bash
git clone https://github.com/d4muraa/employee-portal.git
cd employee-portal
cp .env.example .env          # PowerShell: Copy-Item .env.example .env
```

Set `SECRET_KEY` and `POSTGRES_PASSWORD` (letters and digits only) in `.env`, then:

```bash
docker compose up --build -d
docker compose exec web python create_user.py     # repeat for each account
docker compose exec web python seed_payslips.py   # needs users "Daffa" and "Budi"
```

Open <http://127.0.0.1:8000>.

## Tests

```bash
python -m venv .venv
source .venv/bin/activate      # PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest
```

## Known Limitations

- Minimal UI; some pages return plain text
- Rate limit counters reset on restart
- The audit log is lost when the container is recreated

## Ethics

Testing is performed only on environments I own or am authorized to test.