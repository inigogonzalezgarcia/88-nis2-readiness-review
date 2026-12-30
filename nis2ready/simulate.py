"""The fictional data: VanArsdel, a maker of packaging machinery with plants in Zaragoza and Vitoria. The problems are placed on
purpose. The same data every time, with roles instead of names."""
from __future__ import annotations

import csv
import json
from pathlib import Path

HEAD = {
    "incidents.csv": ["Id", "Title", "Alert", "Sure", "Decided", "Assessed", "CauseFound", "Cause", "HoursDown", "People", "Loss", "CouldHave", "Attack", "Supplier", "SupplierKnew"],
    "measures.csv": ["Ref", "Measure", "Status", "Owner", "Proof", "ProofDate", "ValidDays"],
    "senders.csv": ["Role", "Hours", "Access", "Tested", "AwayFrom", "AwayTo"],
    "suppliers.csv": ["Supplier", "Service", "Key", "NoticeHours", "Renews", "Owner"],
    "board.csv": ["Member", "Trained"],
}
ROWS = {
    "incidents.csv": [
        ["INC-0112", "Mail delayed for a morning", "2026-01-21 08:40", "2026-01-21 09:10", "2026-01-21 09:30", "2026-01-21 13:00", "2026-01-22 10:00", "Full mail queue", 3, 390, 0, "", "", "", ""],
        ["INC-0148", "Laptop stolen on a train, encrypted", "2026-02-12 19:20", "2026-02-13 09:00", "2026-02-13 09:30", "2026-02-13 11:00", "2026-02-13 11:00", "Theft", 0, 1, 1400, "", "", "", ""],
        ["INC-0203", "Plant network down in Zaragoza after a switch update", "2026-03-10 06:05", "2026-03-10 07:00", "2026-03-10 10:00", "2026-03-12 11:00", "2026-05-05 12:00", "Firmware without a test", 11, 160, 87000, "", "", "", ""],
        ["INC-0251", "Password guessing against the VPN", "2026-04-08 23:15", "2026-04-09 08:30", "2026-04-09 08:45", "2026-04-09 12:00", "2026-04-09 12:00", "Password guessing", 0, 0, 0, "", "yes", "", ""],
        ["INC-0290", "Backups of Vitoria failed for four nights", "2026-05-18 07:50", "2026-05-18 09:00", "2026-05-18 09:20", "2026-05-18 12:00", "2026-05-20 09:00", "Full repository", 0, 0, 0, "", "", "", ""],
        ["INC-0317", "Way into the VPN used by an attacker, closed in time", "2026-06-23 16:10", "2026-06-24 11:20", "2026-06-24 12:00", "2026-06-24 17:00", "2026-06-25 13:00", "VPN one patch behind", 0, 0, 6000, "yes", "yes", "", ""],
        ["INC-0344", "Quality lab application down", "2026-07-07 10:05", "2026-07-07 10:30", "2026-07-07 10:40", "2026-07-07 15:00", "2026-07-09 09:00", "Full disk", 5, 22, 3000, "", "", "", ""],
        ["INC-0389", "Ransomware on the file servers of Vitoria", "2026-08-15 02:10", "2026-08-15 09:40", "2026-08-17 08:30", "2026-08-17 16:00", "2026-09-02 13:00", "Service account with an old password", 31, 210, 140000, "", "yes", "", ""],
        ["INC-0418", "Shipping labels stopped", "2026-09-09 07:30", "2026-09-09 08:10", "2026-09-09 08:30", "2026-09-09 13:00", "2026-09-10 10:00", "Expired certificate", 4, 35, 46000, "", "", "", ""],
        ["INC-0452", "Data of the spare parts shop copied at the supplier", "2026-10-14 16:20", "2026-10-14 18:30", "2026-10-15 09:00", "", "2026-10-30 12:00", "Supplier without MFA", 0, 2300, 0, "", "yes", "Proseware", "2026-10-08 10:00"],
        ["INC-0470", "Printers down in the Zaragoza warehouse", "2026-10-26 09:15", "2026-10-26 09:30", "2026-10-26 09:35", "2026-10-26 12:00", "2026-10-27 09:00", "Print server", 2, 18, 900, "", "", "", ""],
        ["INC-0503", "Orders to suppliers stopped", "2026-11-11 08:20", "2026-11-11 09:00", "2026-11-11 09:20", "2026-11-11 14:00", "2026-11-12 11:00", "Expired certificate", 5, 41, 61000, "", "", "", ""],
        ["INC-0519", "Mailbox of purchasing taken, and a false invoice paid", "2026-11-20 13:15", "2026-11-20 17:20", "2026-11-23 09:15", "2026-11-24 10:00", "2026-12-04 12:00", "No MFA on a shared mailbox", 0, 6, 118000, "", "yes", "", ""],
        ["INC-0548", "Wi-Fi down in the offices", "2026-12-16 11:00", "2026-12-16 11:20", "2026-12-16 11:25", "2026-12-16 14:00", "2026-12-17 10:00", "Controller licence", 1, 90, 0, "", "", "", ""],
    ],
    "measures.csv": [
        ["a", "Risk analysis and security policy", "In force", "Security manager", "Risk register", "2026-03-18", 365],
        ["b", "Incident handling", "In force", "Security manager", "Incident procedure and table exercise", "2025-06-12", 365],
        ["c", "Backups and restore test", "In force", "IT manager", "Restore test of the ERP", "2026-10-21", 180],
        ["c", "Crisis plan", "In force", "General manager", "", "", 365],
        ["d", "Security of key suppliers", "Started", "Purchasing", "", "", 365],
        ["e", "Patching and vulnerabilities", "In force", "IT manager", "Monthly patch report", "2026-12-15", 31],
        ["f", "Yearly check that the measures work", "", "", "", "", 365],
        ["g", "Awareness training", "In force", "People team", "Course records", "2026-05-29", 365],
        ["h", "Encryption of laptops and backups", "In force", "", "Intune compliance report", "2026-12-14", 90],
        ["i", "Access review", "In force", "IT manager", "Quarterly access review", "2026-07-03", 90],
        ["j", "MFA for remote access and administrators", "In force", "IT manager", "Conditional Access export", "2026-12-14", 90],
    ],
    "senders.csv": [
        ["Security manager", "Office", "yes", "2026-02-10", "2026-12-24", "2027-01-03"],
        ["IT manager", "Office", "yes", "", "", ""],
        ["On-call engineer", "Always", "no", "", "", ""],
        ["Legal counsel", "Office", "no", "", "", ""],
    ],
    "suppliers.csv": [
        ["Proseware", "Spare parts shop", "yes", "", "2027-03-31", "Purchasing"],
        ["Fabrikam Cloud", "ERP hosting", "yes", 24, "2027-09-30", "IT manager"],
        ["Litware", "Remote access to the machines of the customers", "yes", 72, "2027-02-28", "Purchasing"],
        ["Northwind Telecom", "Lines between plants", "yes", "", "2028-01-31", "IT manager"],
        ["Tailspin Print", "Printers", "no", "", "2027-06-30", "Purchasing"],
    ],
    "board.csv": [["General manager", "2026-04-22"], ["Finance manager", ""], ["Operations manager", "2025-02-06"], ["Sales manager", "2026-04-22"]],
}
SETTINGS = {
    "organisation": "VanArsdel", "review": "2026-12-30 09:00", "timezone": "Europe/Madrid", "annex": "II", "sector": "manufacture of machinery", "employees": 412, "turnover_m": 96, "balance_m": 71, "currency": "€",
    "limit_hours": 8, "limit_people": 500, "limit_loss": 100000, "approved_on": "",
    "holidays": ["2026-01-01", "2026-01-06", "2026-04-02", "2026-04-03", "2026-05-01", "2026-08-15", "2026-10-12", "2026-11-02", "2026-12-07", "2026-12-08", "2026-12-25", "2027-01-01", "2027-01-06"],
    "owners": {"it": "IT manager", "security": "Security manager", "board": "General manager", "buying": "Purchasing"},
}


def write(folder: Path) -> None:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in ROWS.items():
        with open(folder / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(HEAD[name])
            w.writerows(rows)
    (folder / "settings.json").write_text(json.dumps(SETTINGS, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def template(folder: Path) -> list[str]:
    """Empty files with the headings, the ten measures already written. It never writes over a file."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    from .model import TEN
    done = []
    for name, head in HEAD.items():
        if (folder / name).exists():
            continue
        with open(folder / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(head)
            if name == "measures.csv":
                w.writerows([k, v, "", "", "", "", 365] for k, v in TEN.items())
        done.append(name)
    if not (folder / "settings.json").exists():
        keep = {k: v for k, v in SETTINGS.items() if k not in {"review", "organisation", "sector", "holidays"}} | {"employees": 0, "turnover_m": 0, "balance_m": 0}
        (folder / "settings.json").write_text(json.dumps({"organisation": "", "sector": "", **keep, "holidays": []}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        done.append("settings.json")
    return done
