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