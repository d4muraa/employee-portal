# Wazuh SIEM Integration

- **Date:** 2026-12-15
- **Status:** Completed
- **Scope:** `employee-portal` staging deployment to Wazuh Manager
- **Agent:** `staging-employee-portal` (ID `003`, `192.168.56.104`)
- **Manager:** `192.168.56.105`

## 1. Objective

Ingest the `employee-portal` JSON Lines audit trail into Wazuh SIEM so authentication failures, authorization denials, rate limits, and sensitive data access generate structured alerts in Wazuh Dashboard.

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

### 3.2 Wazuh Manager (configured on `wazuh-server` VM)

File: `/var/ossec/etc/ossec.conf` — added inside the existing `<global>` block:

```xml
<jsonout_output>yes</jsonout_output>
<alerts_log>yes</alerts_log>
<logall>yes</logall>
<logall_json>yes</logall_json>
```

### 3.3 Custom Rules

Custom Wazuh rules for `employee-portal` (`100200`–`100207`, `100210`) are stored in:

- Repo: [`infra/wazuh/local_rules.xml`](../../infra/wazuh/local_rules.xml)
- Deployed on Wazuh Manager: `/var/ossec/etc/rules/local_rules.xml` (192.168.56.105)

Existing lab group `custom,recon` (`100100`) is kept.


## 4. Alert Matrix
 
| Rule ID | Level | Trigger / Field | Scenario | Purpose |
|---|---:|---|---|---|
| 100100¹ | 7 | `audit.type=SYSCALL` | Nmap / network scan | Recon detection |
| 100201 | 7 | `event_type=authentication`, `result=failure` | Wrong password / invalid credentials | Failed login audit |
| 100202 | 8 | `result=denied` | Unauthorized access (BOLA/IDOR) | Authorization failure |
| 100203 | 10 | `http_status=429` | Repeated requests / login spam | Rate limit triggered |
| 100204 | 8 | `http_status=403` | Forbidden endpoint access | RBAC enforcement |
| 100205 | 3 | `action=auth.login.success` | Valid login | Success audit trail |
| 100206 | 3 | `event_type=payslip` | View employee payslips | Sensitive data access |
| 100207 | 3 | `event_type=profile` | View/update profile | Profile activity audit |
| 100210 | 12 | 5x rule 100201 in 120s, same `src_ip` | Brute force login | Correlation / MITRE T1110 |
| 100211 | 10 | 5x rule 100206 in 120s, same `actor_id` | Payslip enumeration | Data exfiltration / T1213 |
| 100212 | 7 | `action=profile.update`, `result=success` | Profile/privilege modification | Account manipulation / T1098 |
 
 
## 5. Verification Scenarios
 
1. Login valid → `100205`
2. Login gagal → `100201`
3. Buka slip gaji (`/hr/payslips` atau `/payslips`) → `100206`
4. Buka/ubah profil (`/profile`) → `100207`
5. Akses endpoint HR / data milik orang lain sebagai employee → `100202` / `100204`
6. Login gagal berulang sampai rate limit → `100203`
7. 5x login gagal dalam <120 detik dari IP sama → `100210`
 
## 6. Verification Evidence
 
- Agent state: `status='connected'`
- `agent_control -l`: `003 staging-employee-portal Active`
- `wazuh-logtest`:
  - `auth.login.failure` → rule `100201` (level 7)
  - `auth.login.success` → rule `100205` (level 3)
- Dashboard shows:
  - `Employee Portal: successful login`
  - `Employee Portal: failed authentication`
 
## 7. Lessons Learned
 
1. Agent `pending` because no authentication key → enroll agent and verify `Active`.
2. Duplicate `<global>` block caused Manager restart timeout → keep one `<global>`, clear stale lock, start via `wazuh-control`.
3. `wazuh-indexer` down caused Dashboard `ECONNREFUSED 127.0.0.1:9200` → start indexer, verify port `9200`, restart dashboard.
4. Generic JSON rule lost to Suricata `86600` → use `<if_sid>86600</if_sid>` + `schema_version=1`.
5. `<field name="action">` rejected → use `<action>...</action>`.