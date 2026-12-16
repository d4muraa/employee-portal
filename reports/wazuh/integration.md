# Wazuh SIEM Integration

- **Date:** 2026-12-15 (initial) / **Last Updated:** 2026-12-16
- **Status:** Completed & Verified
- **Scope:** `employee-portal` staging deployment to Wazuh Manager
- **Agent:** `staging-employee-portal` (ID `003`, `192.168.56.104`)
- **Manager:** `192.168.56.105` (Wazuh v4.14.9)

## 1. Objective

Ingest the `employee-portal` JSON Lines audit trail into Wazuh SIEM so authentication failures, authorization denials, CSRF failures, rate limits, and sensitive data access generate structured alerts in Wazuh Dashboard.

## 2. Log Source

- **Container path:** `/app/logs/audit.jsonl`
- **Docker volume:** `employee-portal_audit_logs`
- **Host path:** `/var/lib/docker/volumes/employee-portal_audit_logs/_data/audit.jsonl`
- **Format:** JSON Lines (UTC)

Fields: `timestamp`, `schema_version`, `event_id`, `request_id`, `event_type`, `action`, `result`, `actor_id`, `actor_role`, `object_type`, `object_id`, `reason_code`, `src_ip`, `http_method`, `route`, `http_status`.

## 3. Configuration

### 3.1 Wazuh Agent (`/var/ossec/etc/ossec.conf` on staging)

```xml
<localfile>
  <log_format>json</log_format>
  <location>/var/lib/docker/volumes/employee-portal_audit_logs/_data/audit.jsonl</location>
</localfile>

<wodle name="docker-listener">
  <interval>10m</interval>
  <attempts>5</attempts>
  <run_on_start>yes</run_on_start>
  <disabled>no</disabled>
</wodle>
```

### 3.2 Wazuh Manager (`/var/ossec/etc/ossec.conf` on `wazuh-server`)

Added inside `<global>`:

```xml
<jsonout_output>yes</jsonout_output>
<alerts_log>yes</alerts_log>
<logall>yes</logall>
<logall_json>yes</logall_json>
```

> `logall_json=yes` was enabled for troubleshooting/verification (2026-12-16). For production, set `no` to avoid unbounded growth of `archives.json`.

### 3.3 Custom Rules

Custom Wazuh rules for `employee-portal` (`100200`–`100207`, `100210`–`100214`) are stored in:

- **Repo:** `infra/wazuh/local_rules.xml`
- **Deployed on Wazuh Manager:** `/var/ossec/etc/rules/local_rules.xml` (`192.168.56.105`)

Existing lab group `custom,recon` (`100100`) is kept.

### 3.4 Application & Docker Adjustments (2026-12-16)

- `app/routes/employee.py` (`my_profile`): added `log_action("profile.view", "success", object_type="employee_profile", object_id=..., http_status=200)` for `GET /profile`.
- `compose.yaml` (`web.ports`): changed from loopback-only to `"8080:8000"` and `"8000:8000"` so the Kali lab host can reach the app.
- Wazuh server clock synchronized to UTC (2026-12-16 12:17 UTC); previously drifted +7 hours.
- Systemd drop-in for `wazuh-manager`: `TimeoutStartSec=300`, `TimeoutStopSec=300`.

## 4. Alert Matrix

| Rule ID | Level | Trigger / Field | Scenario | Purpose |
|---|---:|---|---|---|
| `100100`¹ | 7 | `audit.type=SYSCALL` | Nmap / network scan | Recon detection |
| `100200` | 0 | `schema_version=1`, parent `if_sid 86600` | Base employee-portal JSON event | Parent rule (not shown in Dashboard) |
| `100201` | 7 | `event_type=authentication`, `result=failure` | Wrong password / invalid credentials | Failed login audit |
| `100202` | 6 | `result=denied` | Unauthorized access / non-owner 404 (BOLA/IDOR) | Authorization failure catch-all |
| `100203` | 10 | `http_status=429` | Repeated requests / login spam | Rate limit triggered |
| `100204` | 9 | `http_status=403` | Forbidden endpoint access | RBAC enforcement |
| `100205` | 3 | `<action>auth.login.success</action>` | Valid login | Success audit trail |
| `100206` | 3 | `event_type=payslip` | View employee payslips | Sensitive data access |
| `100207` | 3 | `<action>profile.view</action>` | View profile (`GET /profile`) | Profile activity audit |
| `100210` | 12 | 5× rule `100201` in 120s, same `src_ip` | Brute force login | Correlation / MITRE T1110 |
| `100211` | 10 | 5× rule `100206` in 120s, same `actor_id` | Payslip enumeration | Data exfiltration / T1213 |
| `100212` | 7 | `<if_sid>100200</if_sid>`, `<action>profile.update</action>`, `result=success` | Profile/privilege modification | Account manipulation / T1098 |
| `100213` | 7 | `<action>security.csrf_failed</action>` | Missing/invalid CSRF token (400) | CSRF failure / misuse detection |
| `100214` | 7 | `<action>auth.unauthorized</action>` | Access without valid session (401) | Unauthorized access |

¹ Pre-existing rule from the `custom,recon` group, listed here for context only — not created as part of this integration.

## 5. Verification Scenarios

**Prerequisite:** before re-running tests, restart the `web` container on staging to clear the in-memory rate limit:

```bash
cd /home/daffa/employee-portal && sudo docker compose restart web
```

Lab dummy accounts: `stg_emp` (employee), `stg_hr` (HR). Use the CSRF token from `GET /login` (`csrf_token` hidden field) with `--data-urlencode`.

1. Login valid (`stg_emp`, `stg_hr`) → `100205`
2. Login gagal (5×, same IP within 120s) → `100201` ×5 + `100210`
3. Buka profil (`GET /profile`) → `100207`
4. Ubah profil (`POST /profile`) → `100212`
5. Buka slip gaji sebagai HR (`GET /hr/payslips`) → `100206`
6. Buka slip gaji 5× cepat sebagai HR → `100206` + `100211`
7. Akses `/hr/payslips` sebagai employee (403) → `100204`
8. Akses slip milik orang lain (`GET /payslip/999` sebagai employee, 404) → `100202`
9. Akses tanpa login (401) → `100214`
10. `POST /login` tanpa CSRF token (400) → `100213`
11. Spam login sampai 429 → `100203`

## 6. Verification Evidence (2026-12-16)

- Agent state: `status='connected'`; `agent_control -l`: `003 staging-employee-portal Active`
- After resetting `alerts.json` and deleting indexer `wazuh-alerts-*`, a full test run produced:
  - `alerts.json`: 29 lines total (including OS/PAM noise from staging)
  - Custom rule counts:

    | Rule ID | Count | Note |
    |---|---:|---|
    | `100201` | 4 | |
    | `100202` | 1 | down from 313 before level tuning/reset |
    | `100203` | 1 | |
    | `100204` | 1 | |
    | `100205` | 2 | |
    | `100206` | 5 | |
    | `100207` | 1 | verified in Dashboard at 21:26 WIB after adding `profile.view` audit log |
    | `100210` | 1 | |
    | `100211` | 1 | |
    | `100212` | 1 | |
    | `100213` | 1 | |
    | `100214` | 1 | |

  - `100200` is level 0 (parent) and therefore not present in `alerts.json`/Dashboard; visible in `archives.json` / `wazuh-logtest`.
- `wazuh-logtest` verified:
  - `auth.login.failure` → `100201` (level 7)
  - `auth.login.success` → `100205` (level 3)
- Dashboard shows structured Employee Portal alerts for rules `100201`–`100207` and `100210`–`100214`.

## 7. Lessons Learned & Troubleshooting (Updated 2026-12-16)

- Agent `pending` because no authentication key → enroll agent and verify `Active`.
- Duplicate `<global>` block caused Manager restart timeout → keep one `<global>`, clear stale lock, start via `wazuh-control`; added systemd drop-in `TimeoutStartSec=300` / `TimeoutStopSec=300`.
- `wazuh-indexer` down caused Dashboard `ECONNREFUSED 127.0.0.1:9200` → start indexer, verify port `9200`, restart dashboard.
- Generic JSON rule lost to Suricata `86600` → use `<if_sid>86600</if_sid>` + `schema_version=1`.
- `<field name="action">` rejected (`Field 'action' is static`) → static fields must use `<action>...</action>`, `<srcip>...</srcip>`, etc.
- `100202` catch-all (`result=denied`, level 8) swallowed 403/CSRF/401 → lowered `100202` to level 6, raised `100204` to 9, added `100213`/`100214` at level 7.
- `100212` initially had `<if_sid>100207</if_sid>`, which never matched `profile.update` → fixed to `<if_sid>100200</if_sid>`.
- Wazuh server clock drifted +7h (RTC/WIB vs UTC), causing Dashboard time-filter mismatch → synced to UTC; NTP unsupported on offline VirtualBox VM, set manually (`timedatectl set-timezone UTC` + `date -u -s`).
- Docker bound `127.0.0.1:8000:8000`, so Kali got `Connection refused` → changed `compose.yaml` to `"8080:8000"` and `"8000:8000"` (`0.0.0.0`).
- `alerts.json` is hardlinked to daily rotation (`2026/Dec/ossec-alerts-16.json`) → to reset logs, stop the manager and remove both the root and daily rotated files before `touch`-ing a new file.
- `curl` login/update requires a CSRF token (`csrf_token` hidden input + `--data-urlencode`); without it, requests return `400 security.csrf_failed` and flood `100202`/`100213`.