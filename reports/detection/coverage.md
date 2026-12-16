# Detection Engineering & Coverage

- **Date:** 2026-12-16
- **Index Pattern:** `wazuh-alerts-*`
- **Base Filter:** `rule.groups: "employee-portal"`
- **Related Report:** [Wazuh SIEM Integration](../wazuh/integration.md)
- **Custom Rules:** [infra/wazuh/local_rules.xml](../../infra/wazuh/local_rules.xml)

## 1. Detection Use Cases

| Use Case ID | Name | Rule ID | KQL Query | Status |
|---|---|---|---|---|
| DET-001 | Burst login failure | 100201, 100210 | `rule.groups: "employee-portal" AND rule.id: (100201 or 100210)` | validated |
| DET-002 | Cross-owner access denied | 100202, 100204 | `rule.groups: "employee-portal" AND rule.id: (100202 or 100204)` | validated |
| DET-003 | Payslip enumeration | 100206, 100211 | `rule.groups: "employee-portal" AND rule.id: (100206 or 100211)` | validated |
| DET-004 | Profile / privilege change | 100207, 100212 | `rule.groups: "employee-portal" AND rule.id: (100207 or 100212)` | validated |

## 2. Metrics

- **MTTD (coarse / burst-to-correlation latency):** `46s` median per `src_ip` (`100201` -> `100210`), baseline before tuning.
- **Definition note:** measures time between first failed login and brute-force correlation alert, not full incident MTTD.

## 3. Dashboard Layout (3 separate views)

1. **Dashboard 1 — Overview (Daily Monitoring)**
   - Total alerts (`rule.groups: "employee-portal"`)
   - Bar chart: `Alert count per rule ID`
   - Donut/Pie: `Alert level distribution` (level 3 / 7–8 / 10–12)
2. **Dashboard 2 — Investigation (Threat Hunting)**
   - Saved searches DET-001 to DET-004
   - Data table: `@timestamp`, `rule.id`, `rule.description`, `data.src_ip`, `data.actor_id`, `data.actor_role`, `data.action`, `data.route`, `data.object_id`, `full_log`
3. **Dashboard 3 — Detection Metrics & Coverage**
   - MTTD / correlation latency (`46s`)
   - Use case coverage status (DET-001–DET-004)
   - Blind-spot / gap analysis

## 4. Detection Gaps & Blind Spots

- **Inbound network scan from internet** is not covered by rule `100100` (`auditd` only sees local host `connect` syscalls); public/VPS deployment requires Nginx/WAF/Suricata logs.
- **`src_ip` behind reverse proxy** requires `ProxyFix` (`X-Forwarded-For`) so `100201` / `100210` correlate real attacker IP, not proxy/Docker IP.
- **Payslip enumeration (`100211`)** uses `actor_id` with `frequency=5/120s`; if HR triggers `payslip.list_all` repeatedly, separate `payslip.read` vs `payslip.list_all`.
- **Dedicated role/privilege change event** (`role.change`) is not yet emitted by the app; DET-004 currently covers `profile.update` via rule `100212`. Add an explicit admin audit event + rule `100213` for full coverage.