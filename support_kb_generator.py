"""
support_kb_generator.py — IT Support Knowledge Base Generator
Simulates Verifone's procedural documentation workflow:
- Analyses recurring support tickets across EMEA sites
- Identifies top issue categories and generates KB article drafts
- Produces vendor escalation contact sheets per category
- Outputs a prioritised documentation backlog

Categories: Microsoft 365, IP Telephony, Networking/VPN, Hardware/Peripheral, Desktop/OS

Usage:
  python support_kb_generator.py --demo
  python support_kb_generator.py --generate "IP Telephony"
  python support_kb_generator.py --generate "Microsoft 365"
  python support_kb_generator.py --backlog
  python support_kb_generator.py --demo --json
"""

import argparse
import json
from datetime import datetime
from collections import Counter

# ── Simulated resolved tickets from EMEA helpdesk ────────────────────────────
RESOLVED_TICKETS = [
    {"id": "VFN-201", "title": "IP phone no dial tone after desk move",         "category": "IP Telephony",        "resolution": "Re-provisioned SIP profile; confirmed PoE switch port active.", "count": 1},
    {"id": "VFN-202", "title": "Outlook not syncing on Windows laptop",          "category": "Microsoft 365",       "resolution": "Recreated Outlook profile; ran SaRA; verified Exchange connection.", "count": 1},
    {"id": "VFN-203", "title": "VPN disconnecting after 15 minutes",             "category": "Networking/VPN",      "resolution": "Updated VPN client; adjusted idle timeout; confirmed stable.", "count": 1},
    {"id": "VFN-204", "title": "New Jabra headset not detected in Teams",        "category": "Hardware/Peripheral",  "resolution": "Set Jabra as default audio device in Teams settings; tested call.", "count": 1},
    {"id": "VFN-205", "title": "IP phone extension shows as unavailable",        "category": "IP Telephony",        "resolution": "Reset SIP registration; confirmed registration to PBX.", "count": 1},
    {"id": "VFN-206", "title": "OneDrive sync stuck after laptop rebuild",       "category": "Microsoft 365",       "resolution": "Signed out and back in to OneDrive; cleared local sync cache.", "count": 1},
    {"id": "VFN-207", "title": "Cannot connect to Wi-Fi at Ashford office",      "category": "Networking/VPN",      "resolution": "Forgot saved network; reconnected with domain credentials; flushed DNS.", "count": 1},
    {"id": "VFN-208", "title": "IP phone transfer button not working",           "category": "IP Telephony",        "resolution": "Reset phone to factory defaults; re-provisioned firmware; tested transfer.", "count": 1},
    {"id": "VFN-209", "title": "External monitor not detected on docking station","category": "Hardware/Peripheral", "resolution": "Updated display driver; power-cycled dock; confirmed DisplayPort cable.", "count": 1},
    {"id": "VFN-210", "title": "Teams sign-in loop after password change",       "category": "Microsoft 365",       "resolution": "Cleared Teams credential cache (%AppData%\\Microsoft\\Teams); re-authenticated.", "count": 1},
    {"id": "VFN-211", "title": "Laptop slow after Windows Update",               "category": "Desktop/OS",          "resolution": "Cleared update cache; ran disk cleanup; defragmented HDD; confirmed resolved.", "count": 1},
    {"id": "VFN-212", "title": "Cannot print to shared network printer (Paris)", "category": "Hardware/Peripheral",  "resolution": "Removed stale driver; reinstalled via print server; confirmed test print.", "count": 1},
    {"id": "VFN-213", "title": "IP phone voicemail greeting not saving",         "category": "IP Telephony",        "resolution": "Cleared voicemail mailbox; re-recorded greeting; confirmed storage write.", "count": 1},
    {"id": "VFN-214", "title": "BitLocker key not accepted at pre-boot",         "category": "Desktop/OS",          "resolution": "Retrieved recovery key from AD; unlocked drive; checked TPM binding.", "count": 1},
    {"id": "VFN-215", "title": "SharePoint access denied after team move",       "category": "Microsoft 365",       "resolution": "Updated SharePoint site membership in M365 Admin; propagation waited 30 min.", "count": 1},
    {"id": "VFN-216", "title": "Cannot install approved software via SCCM",      "category": "Desktop/OS",          "resolution": "Re-enrolled device to SCCM; refreshed machine policy; redeployed package.", "count": 1},
]

# ── KB article templates ──────────────────────────────────────────────────────
KB_TEMPLATE = {
    "IP Telephony": {
        "title": "Troubleshooting IP Telephony Issues at Verifone EMEA Offices",
        "audience": "IT Support Engineer",
        "symptoms": [
            "IP phone shows no dial tone after desk move or VLAN change",
            "Extension showing as unavailable or unregistered on PBX",
            "Transfer/hold/conference button not responding",
            "Voicemail greeting not saving or mailbox inaccessible",
        ],
        "steps": [
            "Confirm PoE switch port is active: check switch port LED; test with known-good device",
            "Ping the IP phone IP address from network to confirm Layer 3 reachability",
            "Verify SIP profile on phone: Settings > SIP > confirm server address, extension, and registration status",
            "If unregistered: reboot phone (unplug PoE cable > wait 10 seconds > reconnect)",
            "If profile corrupted: factory reset phone and re-provision via TFTP/provisioning server",
            "For voicemail: access via admin portal — reset mailbox and test greeting save",
            "For call transfer issues: check firmware version — update if behind minimum supported version",
            "Document in helpdesk ticket: phone model, MAC, extension, fault, resolution steps, datetime",
        ],
        "vendor_escalation": "Escalate to telephony vendor (Cisco/Avaya/Polycom) if PBX registration consistently fails after re-provisioning or if firmware rollback required.",
        "related_jira_tickets": [],
    },
    "Microsoft 365": {
        "title": "Troubleshooting Microsoft 365 Issues (Outlook, Teams, OneDrive, SharePoint)",
        "audience": "IT Support Engineer",
        "symptoms": [
            "Outlook not syncing or showing stale/missing emails",
            "OneDrive sync stuck after rebuild or password change",
            "Teams sign-in loop or credential cache issue",
            "SharePoint site access denied after team/department move",
        ],
        "steps": [
            "Check M365 Service Health at admin.microsoft.com — rule out platform outage before troubleshooting",
            "For Outlook: File > Account Settings > remove Exchange account > re-add; run Microsoft SaRA tool",
            "For OneDrive: right-click tray icon > Pause sync > Resume; if stuck, sign out > sign back in",
            "For Teams: clear cache at %AppData%\\Microsoft\\Teams (delete contents, relaunch Teams)",
            "For SharePoint: verify site membership in M365 Admin Centre > SharePoint > Site Collections > Permissions",
            "Confirm M365 licence assignment in M365 Admin — ensure correct plan (E3/E5) is assigned",
            "Run Microsoft Support and Recovery Assistant (SaRA) for persistent Outlook/OneDrive issues",
            "Document resolution in ticket: which app, exact error, steps taken, resolution confirmed by user",
        ],
        "vendor_escalation": "Escalate to Microsoft support if issue persists after SaRA run, if multiple users affected simultaneously, or if service health shows no active incidents but issue persists.",
        "related_jira_tickets": [],
    },
    "Networking/VPN": {
        "title": "Troubleshooting Network Connectivity and VPN Issues at Verifone EMEA",
        "audience": "IT Support Engineer",
        "symptoms": [
            "VPN disconnecting after idle timeout or unexpectedly",
            "Cannot connect to EMEA office Wi-Fi",
            "Slow or intermittent network connectivity",
        ],
        "steps": [
            "Check VPN client version — ensure running the latest approved EMEA version",
            "Verify VPN server address in client profile: Settings > VPN > check gateway address",
            "Run: ping <vpn-gateway-ip> from cmd to confirm base connectivity",
            "For Wi-Fi: Settings > Network > Wi-Fi > Forget network > reconnect with domain credentials",
            "Flush DNS: ipconfig /flushdns (Windows) or sudo dscacheutil -flushcache (macOS)",
            "Check Windows Event Viewer > System log for Event IDs 4201, 4202 (network disconnect)",
            "Test on ethernet to rule out Wi-Fi adapter issue",
            "For persistent VPN drops: check Windows Firewall rules; test on alternate network (mobile hotspot)",
            "Document: device model, OS version, VPN client version, office location, steps tried",
        ],
        "vendor_escalation": "Escalate to Network Engineering if issue is office-wide, if VPN gateway connectivity fails from multiple devices, or if VLAN misconfiguration suspected.",
        "related_jira_tickets": [],
    },
    "Hardware/Peripheral": {
        "title": "Troubleshooting Hardware and Peripheral Issues (Monitor, Headset, Printer, Docking Station)",
        "audience": "IT Support Engineer",
        "symptoms": [
            "External monitor not detected via docking station",
            "Headset not detected or audio not working in Teams/calls",
            "Network printer not appearing in print dialog",
        ],
        "steps": [
            "For monitors: check cable seating (DisplayPort/HDMI/USB-C); try alternate port on dock; power-cycle monitor",
            "For monitors: update display driver via Device Manager > Display Adapters > Update Driver",
            "For docking stations: ensure dock firmware is current; reseat USB-C/Thunderbolt connection",
            "For headsets: open Teams Settings > Devices; select correct audio input/output; run speaker/mic test",
            "For printers: open Devices and Printers; remove stale printer entry; Add printer > Browse network > print server > test print",
            "Check Device Manager for yellow exclamation marks — update or reinstall driver",
            "If driver update required: download from manufacturer site or Verifone SCCM Software Centre",
            "Restart device and retest before escalating",
            "Document: device model, peripheral model, fault, resolution, any parts replaced or ordered",
        ],
        "vendor_escalation": "Escalate to Senior IT or log hardware replacement request if physical fault confirmed (dead screen, broken port, power failure). Log all warranty-eligible faults with vendor case number.",
        "related_jira_tickets": [],
    },
    "Desktop/OS": {
        "title": "Troubleshooting Windows Desktop and OS Issues at Verifone",
        "audience": "IT Support Engineer",
        "symptoms": [
            "Laptop slow or unresponsive after Windows Update",
            "BitLocker recovery key prompt at pre-boot",
            "Cannot install approved software via SCCM/Software Centre",
        ],
        "steps": [
            "For slow PC after update: clear Windows Update cache (C:\\Windows\\SoftwareDistribution\\Download); run Disk Cleanup",
            "Check Task Manager for high CPU/RAM processes after update; kill problematic update agent if needed",
            "For BitLocker: retrieve recovery key from Active Directory (ADUC > user's device object > BitLocker tab); unlock drive",
            "After BitLocker unlock: verify TPM is active; re-bind BitLocker to TPM if needed",
            "For SCCM software install: run: gpupdate /force and restart SMS Agent Host service",
            "Re-enrol device to SCCM if deployment fails: CCMSetup.exe /forceinstall",
            "Check SCCM client logs at C:\\Windows\\CCM\\Logs\\AppEnforce.log for error details",
            "Document: Windows build version, update KB number if applicable, resolution steps",
        ],
        "vendor_escalation": "Escalate to Senior IT for OS rebuild if corruption confirmed, or for SCCM/Group Policy infrastructure issues affecting multiple devices.",
        "related_jira_tickets": [],
    },
}


def generate_article(category, tickets=None, as_json=False):
    """Generate a KB article for a given category."""
    if category not in KB_TEMPLATE:
        print(f"No template for: '{category}'. Available: {', '.join(KB_TEMPLATE.keys())}")
        return None

    article = dict(KB_TEMPLATE[category])
    article["category"] = category
    article["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    article["status"] = "DRAFT — review by Senior IT Engineer before publishing"
    if tickets:
        article["related_jira_tickets"] = [t["id"] for t in tickets if t["category"] == category]

    if as_json:
        print(json.dumps(article, indent=2))
    else:
        print(f"\n{'='*66}")
        print(f"  KB ARTICLE: {article['title']}")
        print(f"  Category: {category}  |  Status: {article['status']}")
        print(f"  Generated: {article['generated_at']}")
        print(f"\n  Symptoms:")
        for s in article["symptoms"]:
            print(f"    - {s}")
        print(f"\n  Resolution Steps:")
        for i, s in enumerate(article["steps"], 1):
            print(f"    {i}. {s}")
        print(f"\n  Vendor Escalation: {article['vendor_escalation']}")
        if article["related_jira_tickets"]:
            print(f"\n  Related Tickets: {', '.join(article['related_jira_tickets'])}")
        print(f"{'='*66}")

    return article


def backlog(as_json=False):
    """Produce a prioritised KB article backlog from ticket analysis."""
    counts = Counter(t["category"] for t in RESOLVED_TICKETS)
    total = len(RESOLVED_TICKETS)

    items = []
    for category, count in counts.most_common():
        items.append({
            "category": category,
            "ticket_count": count,
            "pct_of_volume": round(count / total * 100, 1),
            "kb_article_exists": category in KB_TEMPLATE,
            "priority": "HIGH" if count >= 4 else "MEDIUM" if count >= 2 else "LOW",
            "action": "Update existing article" if category in KB_TEMPLATE else "Create new article",
        })

    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_tickets_analysed": total,
        "unique_categories": len(counts),
        "backlog": items,
        "summary": f"Analysed {total} EMEA tickets across {len(counts)} categories. Top priority: '{counts.most_common(1)[0][0]}' ({counts.most_common(1)[0][1]} tickets).",
    }

    if as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"\n{'='*66}")
        print(f"  KB Article Backlog — Verifone EMEA IT")
        print(f"  Generated: {report['generated_at']}")
        print(f"  Tickets analysed: {total}  |  Categories: {len(counts)}")
        print(f"\n  Prioritised Backlog:")
        for b in items:
            flag = "[HIGH]" if b["priority"] == "HIGH" else "[MED] " if b["priority"] == "MEDIUM" else "[LOW] "
            exists = "[EXISTS]" if b["kb_article_exists"] else "[MISSING]"
            print(f"    {flag} {b['category']:25s}  {b['ticket_count']:2d} tickets ({b['pct_of_volume']:4.1f}%)  {exists}  -> {b['action']}")
        print(f"\n  {report['summary']}")
        print(f"{'='*66}")

    return report


def main():
    parser = argparse.ArgumentParser(description="Verifone EMEA Support KB Generator")
    parser.add_argument("--demo", action="store_true", help="Generate backlog + all articles")
    parser.add_argument("--generate", metavar="CATEGORY", help="Generate KB article for specific category")
    parser.add_argument("--backlog", action="store_true", help="Show prioritised KB backlog")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output as JSON")
    args = parser.parse_args()

    if args.demo:
        backlog(as_json=args.as_json)
        for cat in KB_TEMPLATE:
            generate_article(cat, RESOLVED_TICKETS, as_json=args.as_json)
    elif args.generate:
        generate_article(args.generate, RESOLVED_TICKETS, as_json=args.as_json)
    elif args.backlog:
        backlog(as_json=args.as_json)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
