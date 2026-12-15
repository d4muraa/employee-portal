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