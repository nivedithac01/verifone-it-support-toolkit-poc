"""
it_asset_auditor.py — IT Asset Register Auditor
Simulates Verifone's asset management and inventory auditing workflow:
- Validates IT asset register for accuracy and completeness
- Detects missing asset labels, unregistered devices, and licence discrepancies
- Generates procurement requests for replacements and new equipment
- Produces EMEA asset health report with site-by-site breakdown

Usage:
  python it_asset_auditor.py --demo
  python it_asset_auditor.py --site LON
  python it_asset_auditor.py --missing-labels
  python it_asset_auditor.py --demo --json
"""

import argparse
import json
from datetime import datetime, timedelta
from collections import defaultdict

# ── Simulated asset register ──────────────────────────────────────────────────
ASSET_REGISTER = [
    # London (LON) — healthy
    {"asset_id": "VFN-LON-031", "site": "LON", "type": "Laptop", "os": "Windows 11", "assigned_to": "alice.johnson",  "dept": "Sales",    "label_affixed": True,  "last_audit": datetime.now() - timedelta(days=30), "hr_active": True,  "warranty_expires": datetime.now() + timedelta(days=400)},
    {"asset_id": "VFN-LON-032", "site": "LON", "type": "Laptop", "os": "macOS",      "assigned_to": "bob.chen",       "dept": "Engineering","label_affixed": True,  "last_audit": datetime.now() - timedelta(days=15), "hr_active": True,  "warranty_expires": datetime.now() + timedelta(days=200)},
    {"asset_id": "VFN-LON-033", "site": "LON", "type": "Desktop","os": "Windows 11", "assigned_to": "carol.smith",    "dept": "Finance",  "label_affixed": True,  "last_audit": datetime.now() - timedelta(days=5),  "hr_active": True,  "warranty_expires": datetime.now() + timedelta(days=600)},
    # London — issues
    {"asset_id": "VFN-LON-034", "site": "LON", "type": "Laptop", "os": "Windows 10", "assigned_to": "david.lee",      "dept": "HR",       "label_affixed": False, "last_audit": datetime.now() - timedelta(days=200), "hr_active": True,  "warranty_expires": datetime.now() - timedelta(days=30)},
    {"asset_id": "VFN-LON-035", "site": "LON", "type": "Laptop", "os": "Windows 11", "assigned_to": "eva.patel",      "dept": "Sales",    "label_affixed": True,  "last_audit": datetime.now() - timedelta(days=90),  "hr_active": False, "warranty_expires": datetime.now() + timedelta(days=150)},
    {"asset_id": "VFN-LON-036", "site": "LON", "type": "Monitor","os": None,         "assigned_to": None,              "dept": None,       "label_affixed": False, "last_audit": datetime.now() - timedelta(days=400), "hr_active": None,  "warranty_expires": None},
    # Ashford (ASH)
    {"asset_id": "VFN-ASH-011", "site": "ASH", "type": "Laptop", "os": "macOS",      "assigned_to": "frank.wilson",   "dept": "Engineering","label_affixed": True,  "last_audit": datetime.now() - timedelta(days=20), "hr_active": True,  "warranty_expires": datetime.now() + timedelta(days=300)},
    {"asset_id": "VFN-ASH-012", "site": "ASH", "type": "Laptop", "os": "macOS",      "assigned_to": "grace.taylor",   "dept": "Sales",    "label_affixed": True,  "last_audit": datetime.now() - timedelta(days=60),  "hr_active": False, "warranty_expires": datetime.now() + timedelta(days=50)},
    # Unregistered (shadow IT)
    {"asset_id": "UNKNOWN-001", "site": "LON", "type": "Laptop", "os": "Windows 11", "assigned_to": "unknown",         "dept": "Unknown",  "label_affixed": False, "last_audit": None,                                  "hr_active": None,  "warranty_expires": None},
]

AUDIT_THRESHOLD_DAYS = 90   # devices not audited in 90+ days flagged
WARRANTY_WARN_DAYS = 60     # devices with warranty expiring in 60 days flagged


def audit_assets(site_filter=None, as_json=False):
    """Run full asset register audit and generate EMEA health report."""
    now = datetime.now()
    findings = []

    assets = ASSET_REGISTER
    if site_filter:
        assets = [a for a in ASSET_REGISTER if a["site"] == site_filter.upper()]

    site_summary = defaultdict(lambda: {"total": 0, "issues": 0})

    for asset in assets:
        issues = []
        risk = "LOW"

        # Stale audit
        if asset["last_audit"] is None:
            issues.append("UNREGISTERED: no prior audit record — possible shadow IT device")
            risk = "CRITICAL"
        elif (now - asset["last_audit"]).days >= AUDIT_THRESHOLD_DAYS:
            days_since = (now - asset["last_audit"]).days
            issues.append(f"STALE AUDIT: not audited in {days_since} days (threshold: {AUDIT_THRESHOLD_DAYS}d)")
            risk = max(risk, "HIGH", key=lambda r: ["LOW", "MEDIUM", "HIGH", "CRITICAL"].index(r))

        # Missing label
        if not asset["label_affixed"]:
            issues.append("MISSING LABEL: asset tag not affixed — tracking gap")
            risk = max(risk, "MEDIUM", key=lambda r: ["LOW", "MEDIUM", "HIGH", "CRITICAL"].index(r))

        # Assigned to off-boarded user
        if asset["hr_active"] is False:
            issues.append(f"OFF-BOARDED USER: device still assigned to {asset['assigned_to']} — reclaim required")
            risk = max(risk, "HIGH", key=lambda r: ["LOW", "MEDIUM", "HIGH", "CRITICAL"].index(r))

        # Warranty
        if asset["warranty_expires"]:
            if asset["warranty_expires"] < now:
                days_expired = (now - asset["warranty_expires"]).days
                issues.append(f"WARRANTY EXPIRED: {days_expired}d ago — maintenance risk")
                risk = max(risk, "MEDIUM", key=lambda r: ["LOW", "MEDIUM", "HIGH", "CRITICAL"].index(r))
            elif (asset["warranty_expires"] - now).days <= WARRANTY_WARN_DAYS:
                days_left = (asset["warranty_expires"] - now).days
                issues.append(f"WARRANTY EXPIRING: in {days_left} days — raise renewal request")

        # Old OS
        if asset.get("os") == "Windows 10":
            issues.append("LEGACY OS: Windows 10 (end of support Oct 2025) — upgrade required")
            risk = max(risk, "MEDIUM", key=lambda r: ["LOW", "MEDIUM", "HIGH", "CRITICAL"].index(r))

        site_summary[asset["site"]]["total"] += 1
        if issues:
            site_summary[asset["site"]]["issues"] += 1
            findings.append({
                "asset_id": asset["asset_id"],
                "site": asset["site"],
                "type": asset["type"],
                "os": asset["os"],
                "assigned_to": asset["assigned_to"],
                "dept": asset["dept"],
                "risk": risk,
                "issues": issues,
                "actions": _recommend_actions(issues, asset),
            })

    report = {
        "audit_date": now.strftime("%Y-%m-%d %H:%M:%S"),
        "site_filter": site_filter or "ALL",
        "total_assets_audited": len(assets),
        "total_findings": len(findings),
        "critical_count": sum(1 for f in findings if f["risk"] == "CRITICAL"),
        "high_count": sum(1 for f in findings if f["risk"] == "HIGH"),
        "medium_count": sum(1 for f in findings if f["risk"] == "MEDIUM"),
        "site_summary": {s: dict(v) for s, v in site_summary.items()},
        "findings": findings,
        "summary": (
            f"Asset audit complete ({site_filter or 'EMEA-wide'}): {len(assets)} assets reviewed, "
            f"{len(findings)} findings — {sum(1 for f in findings if f['risk']=='CRITICAL')} critical, "
            f"{sum(1 for f in findings if f['risk']=='HIGH')} high, "
            f"{sum(1 for f in findings if f['risk']=='MEDIUM')} medium."
        ),
    }

    if as_json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print(f"\n{'='*66}")
        print(f"  Verifone IT Asset Audit — {report['site_filter']}")
        print(f"  Date: {report['audit_date']}")
        print(f"  Assets reviewed: {len(assets)}  |  Findings: {len(findings)}")
        print(f"  Critical: {report['critical_count']}  High: {report['high_count']}  Medium: {report['medium_count']}")
        print(f"\n  Site Summary:")
        for site, stats in report["site_summary"].items():
            pct = round(stats["issues"] / max(stats["total"], 1) * 100)
            print(f"    {site}: {stats['total']} assets, {stats['issues']} with issues ({pct}%)")
        print(f"\n  Findings:")
        for f in findings:
            flag = "[CRIT]" if f["risk"] == "CRITICAL" else "[HIGH]" if f["risk"] == "HIGH" else "[MED] "
            print(f"\n  {flag} {f['asset_id']} ({f['type']}) — {f['assigned_to'] or 'Unassigned'} — {f['site']}")
            for issue in f["issues"]:
                print(f"         Issue: {issue}")
            for action in f["actions"]:
                print(f"        Action: {action}")
        print(f"\n  {report['summary']}")
        print(f"{'='*66}")

    return report


def _recommend_actions(issues, asset):
    actions = []
    for issue in issues:
        if "UNREGISTERED" in issue:
            actions.append("Identify device owner; register in asset system or quarantine for investigation")
        if "STALE AUDIT" in issue:
            actions.append("Schedule physical audit within 5 business days; update audit date in register")
        if "MISSING LABEL" in issue:
            actions.append(f"Print and affix Verifone asset label to {asset['asset_id']} (bottom of device)")
        if "OFF-BOARDED" in issue:
            actions.append(f"Reclaim device from {asset['assigned_to']}; wipe and re-register for next assignment")
        if "WARRANTY EXPIRED" in issue:
            actions.append("Raise hardware refresh ticket; check for out-of-warranty support contract")
        if "WARRANTY EXPIRING" in issue:
            actions.append("Raise warranty renewal request with vendor; get quote from procurement")
        if "LEGACY OS" in issue:
            actions.append("Schedule Windows 11 upgrade; check hardware compatibility (TPM 2.0, RAM >= 4GB)")
    return list(dict.fromkeys(actions))


def show_missing_labels(as_json=False):
    """List all assets missing asset tag labels — quick procurement aid."""
    missing = [a for a in ASSET_REGISTER if not a["label_affixed"]]
    if as_json:
        print(json.dumps({"missing_label_count": len(missing), "assets": [a["asset_id"] for a in missing]}, indent=2))
    else:
        print(f"\n  Assets missing label ({len(missing)}):")
        for a in missing:
            print(f"    {a['asset_id']}  |  {a['site']}  |  {a['type']}  |  {a.get('assigned_to','Unassigned')}")


def main():
    parser = argparse.ArgumentParser(description="Verifone IT Asset Auditor")
    parser.add_argument("--demo", action="store_true", help="Full EMEA asset audit")
    parser.add_argument("--site", help="Filter by EMEA site (LON/ASH/PAR/FRA)")
    parser.add_argument("--missing-labels", action="store_true", help="List assets with missing labels")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output as JSON")
    args = parser.parse_args()

    if args.demo:
        audit_assets(as_json=args.as_json)
    elif args.site:
        audit_assets(site_filter=args.site, as_json=args.as_json)
    elif args.missing_labels:
        show_missing_labels(as_json=args.as_json)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
