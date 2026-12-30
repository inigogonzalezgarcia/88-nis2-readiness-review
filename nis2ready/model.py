"""Loading: the ten measures (measures.csv), the incidents of the year (incidents.csv), who can send a notification
(senders.csv), the suppliers (suppliers.csv), the management body (board.csv) and the settings (settings.json). Forgiving
column names. measures.csv, incidents.csv and senders.csv are required. Roles, not names of people."""
from __future__ import annotations

import csv
import json
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:                           # pragma: no cover
    ZoneInfo = None

MEASURE = {"ref": ["Ref", "Letter"], "measure": ["Measure", "Title"], "status": ["Status"], "owner": ["Owner"], "proof": ["Proof", "Evidence"], "date": ["ProofDate", "EvidenceDate"], "days": ["ValidDays", "Frequency"]}
INCIDENT = {"id": ["Id", "Ticket", "Number"], "title": ["Title", "Summary"], "alert": ["Alert", "Opened", "Detected"], "sure": ["Sure", "Confirmed", "Aware"], "decided": ["Decided", "Declared"],
            "assessed": ["Assessed", "ImpactWritten"], "cause_at": ["CauseFound", "RootCauseDate"], "cause": ["Cause", "RootCause"], "hours": ["HoursDown", "Downtime"], "people": ["People", "Affected"],
            "loss": ["Loss", "Cost"], "could": ["CouldHave", "Potential"], "attack": ["Attack", "Malicious"], "supplier": ["Supplier"], "supplier_knew": ["SupplierKnew"]}
SENDER = {"role": ["Role", "Who"], "hours": ["Hours", "Cover"], "access": ["Access", "Authorised"], "tested": ["Tested", "LastTest"], "away_from": ["AwayFrom"], "away_to": ["AwayTo"]}
SUPPLIER = {"supplier": ["Supplier", "Vendor"], "service": ["Service"], "key": ["Key", "Critical"], "notice": ["NoticeHours", "Notice"], "renews": ["Renews", "ContractEnd"], "owner": ["Owner"]}
BOARD = {"member": ["Member", "Role"], "trained": ["Trained", "TrainingDate"]}
FILES = {"measures.csv": "Measures", "incidents.csv": "Incidents", "senders.csv": "Who can send", "suppliers.csv": "Suppliers", "board.csv": "Management body"}
TEMPLATES = {"measures.csv": MEASURE, "incidents.csv": INCIDENT, "senders.csv": SENDER, "suppliers.csv": SUPPLIER, "board.csv": BOARD}
# Article 21(2) of Directive (EU) 2022/2555, in a few words each. Not the text of the directive.
TEN = {"a": "Risk analysis and security policies", "b": "Incident handling", "c": "Continuity, backups and crisis management", "d": "Supply chain security", "e": "Security in buying, developing and maintaining systems",
       "f": "Checking that the measures work", "g": "Basic hygiene and training", "h": "Cryptography and encryption", "i": "People, access control and assets", "j": "MFA and secured communications"}


def norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", s).strip()


def yes(v) -> bool:
    return norm(v) in {"yes", "y", "si", "true", "1", "x"}


def parse_dt(v) -> datetime | None:
    s = str(v or "").strip().replace("Z", "")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def number(v) -> float:
    """1234.5, 1234,5, 1,234.50 and 1.234,50 € are the same amount; 12.000 and 12,000 are twelve thousand."""
    s = re.sub(r"[^\d.,-]", "", str(v or ""))
    if "," in s and "." in s:
        s = s.replace("." if s.rfind(",") > s.rfind(".") else ",", "")
    elif re.fullmatch(r"-?\d{1,3}([.,]\d{3})+", s):
        s = re.sub(r"[.,]", "", s)
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return 0.0


@dataclass
class Sender:
    role: str
    always: bool = False                      # on call at any time, or only in office hours
    access: bool = False                      # may send it, and has the account to do it
    tested: datetime | None = None
    away: tuple | None = None                 # (first day, last day), both included


@dataclass
class Incident:
    id: str
    title: str
    alert: datetime
    sure: datetime | None = None              # reasonably certain that it was a significant incident: the clock starts here
    decided: datetime | None = None           # somebody who may decide said «this one is notified»
    assessed: datetime | None = None          # severity and impact were in writing
    cause_at: datetime | None = None
    cause: str = ""
    hours: float = 0
    people: float = 0
    loss: float = 0
    could: bool = False
    attack: bool = False
    supplier: str = ""
    supplier_knew: datetime | None = None


@dataclass
class Settings:
    organisation: str = "Our company"
    review: datetime = field(default_factory=lambda: datetime.now().replace(second=0, microsecond=0))
    timezone: str = "Europe/Madrid"
    annex: str = "II"                         # I, II or "" when the sector is in neither
    sector: str = ""
    employees: int = 0
    turnover_m: float = 0                     # millions, of the whole group when there is one
    balance_m: float = 0
    currency: str = "€"
    limit_hours: float = 8                    # these three are the company's own: the directive gives no figures
    limit_people: float = 500
    limit_loss: float = 100000
    months: int = 12
    repeat_months: int = 6
    assess_hours: float = 12                  # from the first alert to being sure
    office_start: str = "08:00"
    office_end: str = "18:00"
    look_ahead_days: int = 30
    test_days: int = 180                      # how long a test of the account counts
    training_days: int = 365
    supplier_hours: float = 24
    approved_on: str = ""                     # when the management body approved the measures
    holidays: list = field(default_factory=list)
    owners: dict = field(default_factory=lambda: {"it": "IT manager", "security": "Security manager", "board": "General manager", "buying": "Purchasing"})


@dataclass
class Data:
    measures: list[dict]
    incidents: list[Incident]
    senders: list[Sender]
    suppliers: list[dict] = field(default_factory=list)
    board: list[dict] = field(default_factory=list)
    settings: Settings = field(default_factory=Settings)
    files: dict = field(default_factory=dict)
    lost: int = 0                             # incidents with no date of the first alert


def _zone(s: Settings):
    try:
        return ZoneInfo(s.timezone) if ZoneInfo and s.timezone else None
    except Exception:                         # Windows without the tzdata package: plain hours
        return None


def add_hours(t: datetime, hours: float, s: Settings) -> datetime:
    """Real hours, so the night the clocks change does not give one more or one less."""
    z = _zone(s)
    if not z:
        return t + timedelta(hours=hours)
    return (t.replace(tzinfo=z).astimezone(timezone.utc) + timedelta(hours=hours)).astimezone(z).replace(tzinfo=None)


def hours_between(a: datetime, b: datetime, s: Settings) -> float:
    z = _zone(s)
    if z:
        a, b = a.replace(tzinfo=z).astimezone(timezone.utc), b.replace(tzinfo=z).astimezone(timezone.utc)
    return (b - a).total_seconds() / 3600


def add_months(t: datetime, n: int = 1) -> datetime:
    """The same day of another month, or its last day when there is no such day (31 January, 28 February)."""
    y, m = divmod(t.year * 12 + t.month - 1 + n, 12)
    last = (date(y + (m == 11), (m + 1) % 12 + 1, 1) - timedelta(days=1)).day
    return t.replace(year=y, month=m + 1, day=min(t.day, last))


def _rows(path: Path, aliases: dict) -> list[dict]:
    """The rows with our own column names; any other column is not read."""
    raw = path.read_bytes()
    text = raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode("utf-8-sig")
    head = text.split("\n", 1)[0]
    rows = list(csv.DictReader(text.splitlines(keepends=True), delimiter="," if head.count(",") >= head.count(";") else ";"))
    lower = {norm(f): f for f in (rows[0] if rows else {}) if f}
    pick = {k: next((lower[norm(n)] for n in names if norm(n) in lower), None) for k, names in aliases.items()}
    return [{k: str(r.get(col) or "").strip() if col else "" for k, col in pick.items()} for r in rows]


def load_settings(path: Path) -> Settings:
    s = Settings()
    if path.exists():
        for k, v in json.loads(path.read_text(encoding="utf-8")).items():
            if k == "review":
                s.review = parse_dt(v) or s.review
            elif k == "owners" and isinstance(v, dict):
                s.owners.update(v)
            elif hasattr(s, k):
                setattr(s, k, v)
    return s


def load_senders(path: Path) -> list[Sender]:
    out = []
    for r in _rows(path, SENDER):
        if not r["role"]:
            continue
        a, b = parse_dt(r["away_from"]), parse_dt(r["away_to"])
        out.append(Sender(r["role"], norm(r["hours"]) in {"always", "24x7", "24/7", "on call", "siempre"}, yes(r["access"]), parse_dt(r["tested"]), (a.date(), (b or a).date()) if a else None))
    return out


def load(folder: Path) -> Data:
    folder = Path(folder)
    for need in ("measures.csv", "incidents.csv", "senders.csv"):
        if not (folder / need).exists():
            raise FileNotFoundError(f"{folder / need} not found: see docs/data-format.md, or start with `python -m nis2ready new {folder}`")
    d = Data([], [], [], settings=load_settings(folder / "settings.json"))
    if str(d.settings.annex).upper() not in {"", "I", "II"}:
        raise ValueError(f"settings.json: annex is «{d.settings.annex}», and it can only be I, II or empty")

    def read(name, *need):
        if not (folder / name).exists():
            return []
        rows = [r for r in _rows(folder / name, TEMPLATES[name]) if all(r[k] for k in need)]
        d.files[name] = len(rows)
        return rows
    for r in read("measures.csv", "ref"):
        ref = norm(r["ref"]).strip("()")
        if ref not in TEN:
            raise ValueError(f"measures.csv: «{r['ref']}» is not one of the ten letters of article 21(2), a to j")
        d.measures.append(r | {"ref": ref, "measure": r["measure"] or TEN[ref], "date": parse_dt(r["date"]), "days": int(number(r["days"]) or 365)})
    for r in read("incidents.csv", "id"):
        t = {k: parse_dt(r[k]) for k in ("alert", "sure", "decided", "assessed", "cause_at", "supplier_knew")}
        if not t["alert"]:
            d.lost += 1
            continue
        for a, b in (("alert", "sure"), ("sure", "decided")):
            if t[a] and t[b] and t[b] < t[a]:
                raise ValueError(f"incidents.csv: {r['id']} has «{b}» before «{a}»")
        d.incidents.append(Incident(r["id"], r["title"], cause=r["cause"], hours=number(r["hours"]), people=number(r["people"]), loss=number(r["loss"]), could=yes(r["could"]), attack=yes(r["attack"]), supplier=r["supplier"], **t))
    d.senders = load_senders(folder / "senders.csv")
    d.files["senders.csv"] = len(d.senders)
    d.suppliers = [r | {"key": yes(r["key"]), "notice": number(r["notice"]) if r["notice"] else None, "renews": parse_dt(r["renews"])} for r in read("suppliers.csv", "supplier")]
    d.board = [r | {"trained": parse_dt(r["trained"])} for r in read("board.csv", "member")]
    d.incidents.sort(key=lambda x: x.alert)
    return d
