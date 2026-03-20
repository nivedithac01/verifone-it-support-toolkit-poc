"""
emea_deployment_engine.py — EMEA Workstation Deployment Engine
Simulates Verifone's standardised Windows/macOS workstation provisioning workflow:
- Multi-site pre-deployment hardware checks
- OS imaging and application rollout
- IP Telephony configuration
- Microsoft 365 setup (Outlook, Teams, SharePoint, OneDrive)
- Asset register update and handover

Usage:
  python emea_deployment_engine.py --demo
  python emea_deployment_engine.py --deploy --asset VFN-LON-041 --user emma.taylor --dept Sales --os windows
  python emea_deployment_engine.py --deploy --asset VFN-ASH-012 --user james.harris --dept Engineering --os macos
  python emea_deployment_engine.py --demo --json
"""

import argparse
import json
from datetime import datetime

# ── Department software lists ─────────────────────────────────────────────────
DEPT_SOFTWARE = {
    "Sales":       ["Microsoft 365 Apps", "Teams", "Outlook", "OneDrive", "SharePoint Desktop", "Chrome", "Salesforce", "DocuSign"],
    "Engineering": ["Microsoft 365 Apps", "Teams", "Outlook", "OneDrive", "VS Code", "Git", "Chrome", "Postman"],
    "Finance":     ["Microsoft 365 Apps", "Teams", "Outlook", "OneDrive", "Excel (E5)", "SharePoint Desktop", "Chrome", "SAP"],
    "Operations":  ["Microsoft 365 Apps", "Teams", "Outlook", "OneDrive", "Chrome", "SharePoint Desktop"],
    "HR":          ["Microsoft 365 Apps", "Teams", "Outlook", "OneDrive", "Chrome", "Workday Desktop", "DocuSign"],
    "DEFAULT":     ["Microsoft 365 Apps", "Teams", "Outlook", "OneDrive", "Chrome"],
}

# ── EMEA office sites ──────────────────────────────────────────────────────────
EMEA_SITES = {
    "LON": {"name": "London (HQ)", "dc": "10.1.0.10", "telephony_prefix": "+44"},
    "ASH": {"name": "Ashford Office", "dc": "10.2.0.10", "telephony_prefix": "+44"},
    "PAR": {"name": "Paris Office", "dc": "10.3.0.10", "telephony_prefix": "+33"},
    "FRA": {"name": "Frankfurt Office", "dc": "10.4.0.10", "telephony_prefix": "+49"},
}

# ── Deployment phase checklists ───────────────────────────────────────────────
PRE_CHECKS = [
    "Verify device serial number matches purchase order",
    "Confirm hardware spec: RAM >= 16GB, SSD >= 256GB",
    "Inspect for physical damage — document if present",
    "Power on — verify BIOS settings (Secure Boot: ON, TPM 2.0: ON for Windows)",
    "Apply BIOS admin password per EMEA standard",
    "Confirm ethernet connectivity before deployment begins",
    "Log asset in pre-deployment register: {asset_id}, site {site_name}",
]

WINDOWS_BUILD = [
    "PXE boot or USB WinPE — apply Windows 11 Enterprise gold image",
    "Set computer name: {asset_id}",
    "Configure timezone for site {site_name}",
    "Run Windows Update — apply all pending patches",
    "Enable BitLocker (TPM + PIN) — escrow recovery key to AD",
    "Join domain: verifone.com (DNS: {dc_ip})",
    "Apply Group Policy: Verifone-Default-Workstation, Verifone-Security-Baseline",
    "Run gpupdate /force — confirm policy applied",
]

MACOS_BUILD = [
    "Enrol device via Apple Business Manager (ABM) and DEP/ADE",
    "Apply Verifone macOS baseline configuration via Jamf Pro",
    "Set hostname: {asset_id}",
    "Configure timezone for site {site_name}",
    "Run macOS Software Update — apply all pending patches",
    "Enable FileVault encryption — escrow recovery key to Jamf",
    "Apply Jamf policy: Verifone-macOS-Security-Baseline",
    "Install Jamf agent — confirm check-in in Jamf Pro console",
]

TELEPHONY_SETUP = [
    "Identify and label IP Telephony device for {user}@verifone.com (ext: {telephony_ext})",
    "Connect IP phone to PoE switch port at workstation",
    "Configure SIP profile on IP phone: extension {telephony_ext}, DID {telephony_prefix}{telephony_ext}",
    "Verify dial tone and test internal extension dialling",
    "Test PSTN outbound call to confirm PSTN breakout working",
    "Configure voicemail: record greeting, set PIN, test retrieval",
    "Document IP phone MAC address and extension in telephony register",
]

M365_SETUP = [
    "Install Microsoft 365 Apps via deployment package",
    "Activate M365 with {user}@verifone.com licence",
    "Configure Outlook profile for {user}@verifone.com — verify Exchange connection",
    "Verify OneDrive sync configured and connected to {user}'s SharePoint",
    "Sign into Microsoft Teams — verify audio/video functional",
    "Confirm SharePoint site access for {dept} team",
    "Verify M365 licence assignment in Microsoft 365 Admin Centre",
]

HANDOVER = [
    "Install department-specific software for {dept} team (see list above)",
    "Log device in asset management system: {asset_id}, site {site_name}, user {user}, dept {dept}",
    "Affix Verifone asset tag label to device",
    "Create IT handover record: asset ID, build date, OS, user, dept, software, telephony ext",
    "Deliver to user — obtain signed equipment acceptance form",
    "Send user the EMEA IT Quick Start Guide and helpdesk contact",
]


def _apply_ctx(steps, ctx):
    result = []
    for s in steps:
        for k, v in ctx.items():
            s = s.replace("{" + k + "}", str(v))
        result.append(s)
    return result


def _get_site(asset_id):
    """Derive EMEA site from asset ID prefix (e.g., VFN-LON-041 → LON)."""
    parts = asset_id.upper().split("-")
    if len(parts) >= 2 and parts[1] in EMEA_SITES:
        return parts[1], EMEA_SITES[parts[1]]
    return "LON", EMEA_SITES["LON"]


def deploy(asset_id, username, department, os_type="windows", as_json=False):
    """Execute full EMEA workstation deployment for a user."""
    dept_clean = department.strip()
    software = DEPT_SOFTWARE.get(dept_clean, DEPT_SOFTWARE["DEFAULT"])
    site_code, site_info = _get_site(asset_id)
    telephony_ext = str(3000 + abs(hash(username)) % 7000)

    ctx = {
        "asset_id": asset_id,
        "user": username,
        "dept": dept_clean,
        "site_name": site_info["name"],
        "dc_ip": site_info["dc"],
        "telephony_prefix": site_info["telephony_prefix"],
        "telephony_ext": telephony_ext,
    }

    os_phase = ("Windows Build & Config", _apply_ctx(WINDOWS_BUILD, ctx)) if os_type.lower() == "windows" \
               else ("macOS Build & Config (Jamf/ABM/DEP/ADE)", _apply_ctx(MACOS_BUILD, ctx))

    phases = [
        ("Pre-Deployment Checks",   _apply_ctx(PRE_CHECKS, ctx)),
        os_phase,
        ("IP Telephony Setup",      _apply_ctx(TELEPHONY_SETUP, ctx)),
        ("Microsoft 365 Setup",     _apply_ctx(M365_SETUP, ctx)),
        ("Software & Handover",     _apply_ctx(HANDOVER, ctx) + [f"Install: {s}" for s in software]),
    ]

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    result = {
        "workflow": "EMEA_DEPLOYMENT",
        "asset_id": asset_id,
        "user": username,
        "department": dept_clean,
        "site": site_info["name"],
        "os_type": os_type,
        "telephony_ext": telephony_ext,
        "started_at": timestamp,
        "phases": [
            {
                "phase_name": name,
                "steps": [{"step": i + 1, "action": s, "status": "COMPLETE"} for i, s in enumerate(steps)],
            }
            for name, steps in phases
        ],
        "software_installed": software,
        "total_steps": sum(len(s) for _, s in phases) + len(software),
        "outcome": "SUCCESS",
        "summary": (
            f"Deployment complete: {asset_id} ({os_type.upper()}) deployed at {site_info['name']}, "
            f"M365 active for {username}, IP Telephony ext {telephony_ext} configured, "
            f"{len(software)} applications installed. Device handed to {dept_clean} team."
        ),
    }

    if as_json:
        print(json.dumps(result, indent=2))
    else:
        print(f"\n{'='*66}")
        print(f"  EMEA Deployment: {asset_id}  |  {username}  |  {dept_clean}  |  {site_info['name']}")
        print(f"  OS: {os_type.upper()}  |  Telephony ext: {telephony_ext}  |  Started: {timestamp}")
        for phase in result["phases"]:
            print(f"\n  [{phase['phase_name']}]")
            for s in phase["steps"]:
                print(f"    [{s['step']:02d}] [OK] {s['action']}")
        print(f"\n  Software ({len(software)} packages):")
        for sw in software:
            print(f"    [OK] {sw}")
        print(f"\n  {result['summary']}")
        print(f"{'='*66}")

    return result


def run_demo(as_json=False):
    """Demo: deploy 3 workstations across different EMEA sites and departments."""
    results = []
    results.append(deploy("VFN-LON-041", "emma.taylor", "Sales", "windows", as_json=as_json))
    results.append(deploy("VFN-ASH-012", "james.harris", "Engineering", "macos", as_json=as_json))
    results.append(deploy("VFN-PAR-007", "claire.martin", "Finance", "windows", as_json=as_json))
    return results


def main():
    parser = argparse.ArgumentParser(description="Verifone EMEA Workstation Deployment Engine")
    parser.add_argument("--demo", action="store_true", help="Deploy 3 workstations across EMEA sites")
    parser.add_argument("--deploy", action="store_true", help="Deploy a specific workstation")
    parser.add_argument("--asset", help="Asset ID (e.g. VFN-LON-041)")
    parser.add_argument("--user", help="Username (e.g. emma.taylor)")
    parser.add_argument("--dept", default="DEFAULT", help="Department")
    parser.add_argument("--os", default="windows", dest="os_type", help="OS type: windows or macos")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output as JSON")
    args = parser.parse_args()

    if args.demo:
        run_demo(as_json=args.as_json)
    elif args.deploy:
        if not all([args.asset, args.user]):
            parser.error("--deploy requires --asset and --user")
        deploy(args.asset, args.user, args.dept, args.os_type, as_json=args.as_json)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
