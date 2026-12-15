# Phase 4 — Wazuh SIEM Integration

- **Date:** 2026-12-15
- **Status:** Completed
- **Agent:** `staging-employee-portal` (ID `003`, `192.168.56.104`)
- **Manager:** `192.168.56.105`

## Objective

Ship the `employee-portal` JSON Lines audit trail to Wazuh SIEM so authentication failures, authorization denials, rate limits, and sensitive actions generate structured alerts in the Wazuh Dashboard.

## Log Source

- Container path: `/app/logs/audit.jsonl`
- Docker volume: `employee-portal_audit_logs`
- Host path: `/var/lib/docker/volumes/employee-portal_audit_logs/_data/audit.jsonl`
- Format: JSON Lines (UTC)

Fields include:
`timestamp`, `schema_version`, `event_id`, `request_id`, `event_type`, `action`, `result`, `actor_id`, `actor_role`, `object_type`, `object_id`, `reason_code`, `src_ip`, `http_method`, `route`, `http_status`.

## Wazuh Agent Configuration

Added to `/var/ossec/etc/ossec.conf`:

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

## Alert Matrix

| Rule ID | Level | Trigger / Field | Scenario | Purpose |
|---|---:|---|---|---|
| 100100 | 7 | `audit.type=SYSCALL` | Nmap / network scan | Recon detection |
| 100201 | 7 | `event_type=authentication`, `result=failure` | Wrong password / invalid credentials | Failed login audit |
| 100202 | 8 | `result=denied` | Unauthorized access (BOLA/IDOR) | Authorization failure |
| 100203 | 10 | `http_status=429` | Repeated requests / login spam | Rate limit triggered |
| 100204 | 8 | `http_status=403` | Forbidden endpoint access | RBAC enforcement |
| 100205 | 3 | `action=auth.login.success` | Valid login | Success audit trail |
| 100206 | 3 | `event_type=payslip` | View employee payslips | Sensitive data access |
| 100207 | 3 | `event_type=profile` | View/update profile | Profile activity audit |
| 100210 | 12 | 5× rule 100201 in 120s, same `src_ip` | Brute force login | Correlation / MITRE T1110 |

## Verification Scenarios

1. Login valid → `100205`
2. Login gagal → `100201`
3. Buka slip gaji (`/hr/payslips` atau `/payslips`) → `100206`
4. Buka/ubah profil (`/profile`) → `100207`
5. Akses endpoint HR / data milik orang lain sebagai employee → `100202` / `100204`
6. Login gagal berulang sampai rate limit → `100203`
7. 5× login gagal dalam <120 detik dari IP sama → `100210`