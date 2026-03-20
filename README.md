# Verifone IT Support Toolkit

A Python toolkit demonstrating IT Support Engineer capabilities for EMEA desktop support, IP Telephony, asset management, and procedural documentation. Built to showcase skills relevant to the **IT Support Engineer** role at **Verifone**.

---

## Tools

### `emea_deployment_engine.py` — EMEA Workstation Deployment Engine
Runs a standardised Windows/macOS workstation deployment checklist covering pre-deployment hardware checks, OS imaging (Windows 11 + BitLocker / macOS + Jamf/ABM/DEP/ADE), IP Telephony setup, Microsoft 365 configuration (Outlook, Teams, SharePoint, OneDrive), and per-department software rollout. Produces a deployment record with per-step status and asset register entry.

```bash
# Demo: deploy 3 workstations across EMEA sites
python emea_deployment_engine.py --demo

# Deploy a specific workstation
python emea_deployment_engine.py --deploy --asset VFN-LON-041 --user emma.taylor --dept Sales --os windows
python emea_deployment_engine.py --deploy --asset VFN-ASH-012 --user james.harris --dept Engineering --os macos

# JSON output
python emea_deployment_engine.py --deploy --asset VFN-PAR-007 --user claire.martin --dept Finance --json
```

---

### `it_asset_auditor.py` — IT Asset Register Auditor
Audits the Verifone EMEA asset register for accuracy and completeness. Detects stale audit records (unaudited > 90 days), missing asset labels, devices assigned to off-boarded users, expired/expiring warranties, and legacy OS installations (Windows 10). Generates a site-by-site EMEA health report with remediation actions.

```bash
# Full EMEA asset audit
python it_asset_auditor.py --demo

# Filter by site
python it_asset_auditor.py --site LON
python it_asset_auditor.py --site ASH

# List assets with missing labels
python it_asset_auditor.py --missing-labels

# JSON output
python it_asset_auditor.py --demo --json
```

---

### `support_kb_generator.py` — Support Knowledge Base Generator
Analyses resolved EMEA helpdesk tickets, identifies the most common issue categories, and generates structured KB article drafts (with symptoms, step-by-step resolution, and vendor escalation contacts) for each category. Produces a prioritised KB backlog.

**Categories covered:** IP Telephony, Microsoft 365, Networking/VPN, Hardware/Peripheral, Desktop/OS

```bash
# Generate KB backlog + all articles
python support_kb_generator.py --demo

# Prioritised backlog only
python support_kb_generator.py --backlog

# Generate article for a specific category
python support_kb_generator.py --generate "IP Telephony"
python support_kb_generator.py --generate "Microsoft 365"

# JSON output
python support_kb_generator.py --demo --json
```

---

## Skills Demonstrated

| Skill | Where Used |
|---|---|
| EMEA multi-site desktop support (Windows/macOS) | `emea_deployment_engine.py` OS build phases |
| IP Telephony configuration (SIP/PoE) | `emea_deployment_engine.py` telephony phase + `support_kb_generator.py` |
| macOS MDM via Jamf Pro + Apple ABM/DEP/ADE | `emea_deployment_engine.py` macOS build phase |
| Microsoft 365 setup (Outlook, Teams, SharePoint, OneDrive) | `emea_deployment_engine.py` M365 phase + `support_kb_generator.py` |
| Asset management and inventory auditing | `it_asset_auditor.py` |
| Procedural documentation and KB article creation | `support_kb_generator.py` |
| Vendor escalation management | `support_kb_generator.py` escalation contacts |
| TCP/IP networking and VPN troubleshooting | `support_kb_generator.py` Networking/VPN article |
| Hardware/peripheral fault diagnosis | `support_kb_generator.py` Hardware/Peripheral article |
| IT security awareness (BitLocker, TPM, Windows Defender) | `emea_deployment_engine.py` + `support_kb_generator.py` |
| Scripting and automation (Python) | All three modules |

---

## Requirements

```
Python 3.8+
No external dependencies — standard library only
```

---

*Portfolio project for Niveditha Cherukuri — IT Support Engineer application, Verifone 2026.*
