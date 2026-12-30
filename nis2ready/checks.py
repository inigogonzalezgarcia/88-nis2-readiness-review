"""The review. Each incident of the year is read against the limits of the company and, when it passes one, it is played against
the three times of article 23: 24 hours, 72 hours and one month. The question is not whether it was sent, but when somebody could
have sent it. Then the hours of the next weeks in which nobody can, the ten measures, the suppliers and the management body."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta

from .model import TEN, Data, Incident, Sender, Settings, add_hours, add_months, hours_between, norm, parse_dt

AREAS = {"clock": "The clock", "people": "Who can send it", "measures": "The ten measures", "suppliers": "Suppliers", "board": "Management body"}
SEV = {"RED": 0, "AMBER": 1}
NOTIFY, COULD, TOGETHER, BELOW = "To notify", "It could have been", "Read together", "Below the limits"
OK, LATE, UNKNOWN = "In time", "Late", "Nobody wrote it"
FORCE, OLD, NOPROOF, STARTED, MISSING = "In force", "Old proof", "No proof", "Started", "Missing"


@dataclass
class Finding:
    code: str
    severity: str
    area: str
    subject: str
    text: str
    owner: str = ""
    due: datetime | None = None
    action: str = ""
    decision: str = ""
    rank: int = 9


@dataclass
class Review:
    scope: str = ""
    scope_why: str = ""
    findings: list[Finding] = field(default_factory=list)
    incidents: list[dict] = field(default_factory=list)
    measures: list[dict] = field(default_factory=list)
    gaps: list[dict] = field(default_factory=list)
    suppliers: list[dict] = field(default_factory=list)
    decisions: list[dict] = field(default_factory=list)
    status: str = "GREEN"


def pl(n: float, word: str, plural: str | None = None) -> str:
    return f"{n:,g} {word if n == 1 else plural or word + 's'}"


def _list(xs, n: int = 6) -> str:
    xs = list(xs)
    return ", ".join(xs[:n]) + (f" and {len(xs) - n} more" if len(xs) > n else "")


def span(hours: float) -> str:
    """22 h 50 min; from three days on, days."""
    m = round(abs(hours) * 60)
    if m >= 72 * 60:
        return pl(m // 1440, "day")
    return f"{m // 60} h" + (f" {m % 60:02d} min" if m % 60 else "")


# --- who can send it, and when

def _holidays(s: Settings) -> set:
    return {x.date() for x in map(parse_dt, s.holidays) if x}


def _windows(x: Sender, start: datetime, end: datetime, s: Settings) -> list[tuple]:
    """The stretches between two moments in which this person can send a notification."""
    if not x.access:
        return []
    a, b, off, out, day = parse_dt(f"2000-01-01 {s.office_start}").time(), parse_dt(f"2000-01-01 {s.office_end}").time(), _holidays(s), [], start.date()
    while day <= end.date():
        away = x.away and x.away[0] <= day <= x.away[1]
        if not away and (x.always or (day.weekday() < 5 and day not in off)):
            lo, hi = (datetime.combine(day, time()), datetime.combine(day + timedelta(days=1), time())) if x.always else (datetime.combine(day, a), datetime.combine(day, b))
            if hi > start and lo < end:
                out.append((max(lo, start), min(hi, end), x.role))
        day += timedelta(days=1)
    return out


def first_sender(d: Data, t: datetime, past: bool = False) -> tuple | None:
    """The first moment from `t` on when somebody can send it, and who. In the past the absences of today do not count."""
    s = d.settings
    people = [Sender(x.role, x.always, x.access, x.tested) for x in d.senders] if past else d.senders
    w = sorted((w for x in people for w in _windows(x, t, t + timedelta(days=31), s)), key=lambda w: w[0])
    return (w[0][0], w[0][2]) if w else None


def gaps(d: Data) -> list[dict]:
    """The stretches of the next weeks with nobody who can send it."""
    s = d.settings
    start, end = s.review, s.review + timedelta(days=s.look_ahead_days)
    out, at = [], start
    for lo, hi, _ in sorted((w for x in d.senders for w in _windows(x, start, end, s)), key=lambda w: w[:2]):
        if lo > at:
            out.append((at, lo))
        at = max(at, hi)
    if at < end:
        out.append((at, end))
    return [{"from": a, "to": b, "hours": round(hours_between(a, b, s), 1), "open": b == end} for a, b in out]


# --- the clock

def deadlines(sure: datetime, s: Settings, notified: datetime | None = None) -> dict:
    """The final report counts from the day the notification is sent; until then, from its last possible moment."""
    n = add_hours(sure, 72, s)
    return {"24h": add_hours(sure, 24, s), "72h": n, "month": add_months(notified if notified and notified <= n else n)}


def why_significant(x: Incident, s: Settings) -> list[str]:
    out = []
    if x.hours >= s.limit_hours:
        out.append(f"{x.hours:g} h without service")
    if x.people >= s.limit_people:
        out.append(f"{x.people:,.0f} people affected")
    if x.loss >= s.limit_loss:
        out.append(f"{x.loss:,.0f} {s.currency} lost")
    return out


def play(d: Data, x: Incident) -> dict:
    """When each of the three could have been sent. Early warning: decided, and somebody there to send it. Notification: also the
    impact in writing. Final report: the cause found."""
    s, r = d.settings, {"24h": (UNKNOWN, None), "72h": (UNKNOWN, None), "month": (UNKNOWN, None), "who": "", "ready": None}
    if not x.sure:
        return r
    due = deadlines(x.sure, s)
    ready = first_sender(d, x.decided, past=True) if x.decided else None
    if ready:
        r["ready"], r["who"] = ready
        margin = hours_between(ready[0], due["24h"], s)
        r["24h"] = (OK if margin >= 0 else LATE, margin)
    second = first_sender(d, max(x.assessed, x.decided), past=True) if x.decided and x.assessed else None
    if second:
        margin = hours_between(second[0], due["72h"], s)
        r["72h"] = (OK if margin >= 0 else LATE, margin)
    due = deadlines(x.sure, s, second and second[0])
    if x.cause_at:
        margin = hours_between(x.cause_at, due["month"], s)
        r["month"] = (OK if margin >= 0 else LATE, margin)
    elif due["month"] < s.review:
        r["month"] = (LATE, hours_between(s.review, due["month"], s))
    return r


def scope(s: Settings) -> tuple[str, str]:
    """Size from Recommendation 2003/361/EC; the essential or important word from article 3. The special cases are not here."""
    medium = s.employees >= 50 or (s.turnover_m > 10 and s.balance_m > 10)
    large = s.employees >= 250 or (s.turnover_m > 50 and s.balance_m > 43)
    size, annex = "large" if large else "medium" if medium else "small", str(s.annex).upper()
    why = f"{s.sector or 'the sector'}, " + (f"annex {annex}" if annex else "in neither annex") + f", and {size} by size ({pl(s.employees, 'employee')}, {s.turnover_m:g} M{s.currency} of turnover, {s.balance_m:g} M{s.currency} of balance)"
    if not annex or not medium:
        return "Probably out", why + ". Some cases count at any size, and a customer in scope can ask for the same by contract"
    return ("Essential entity" if annex == "I" and large else "Important entity"), why


def review(d: Data) -> Review:
    s, rv = d.settings, Review()
    now, off = s.review, _holidays(s)
    rv.scope, rv.scope_why = scope(s)

    def due(days: int) -> datetime:
        day = now.date()
        while days:
            day += timedelta(days=1)
            days -= day.weekday() < 5 and day not in off
        return datetime.combine(day, time(17))

    def add(code, sev, area, subject, text, owner, action, days=None, decision="", rank=9, at=None):
        rv.findings.append(Finding(code, sev, area, subject, text, s.owners.get(owner, owner), at or due(days or (5 if sev == "RED" else 20)), action, decision, rank))

    # --- the incidents of the year, one word each
    start = add_months(now, -s.months)
    year = [x for x in d.incidents if start <= x.alert <= now]
    word = {x.id: NOTIFY if why_significant(x, s) else COULD if x.could else BELOW for x in year}
    pairs = []
    for x in year:
        same = [y for y in year if x.cause and norm(y.cause) == norm(x.cause) and x.alert <= y.alert <= add_months(x.alert, s.repeat_months) and word[y.id] in {BELOW, COULD}]
        if len(same) > 1 and same[0] is x and sum(y.loss for y in same) >= s.limit_loss and not any(x in p for p in pairs):
            pairs.append(same)
            word.update({y.id: TOGETHER for y in same})
    for x in year:
        w, p = word[x.id], play(d, x) if word[x.id] in {NOTIFY, COULD} else None
        due_ = deadlines(x.sure, s) if x.sure else {}
        rv.incidents.append({"id": x.id, "title": x.title, "alert": x.alert, "sure": x.sure, "decided": x.decided, "word": w, "why": "; ".join(why_significant(x, s)) or ("it was stopped in time" if w == COULD else x.cause if w == TOGETHER else ""),
                             "attack": x.attack, "play": p, "limit": due_.get("24h"), "to_sure": hours_between(x.alert, x.sure, s) if x.sure else None,
                             "to_decided": hours_between(x.sure, x.decided, s) if x.sure and x.decided else None,
                             "to_sender": hours_between(x.decided, p["ready"], s) if p and p["ready"] else None})
    real = [x for x in rv.incidents if x["word"] == NOTIFY]
    for x in real:
        p, name = x["play"], f"{x['id']}, {x['title'][0].lower() + x['title'][1:]}"
        if p["24h"][0] == LATE:
            slow = "nobody decided until" if (x["to_decided"] or 0) >= (x["to_sender"] or 0) else "nobody could send it until"
            add("LATE-24H", "RED", "clock", x["id"], f"{name}: sure on {x['sure']:%a %d %b at %H:%M}, so the 24 hours ended on {x['limit']:%a %d %b at %H:%M}. {slow[0].upper() + slow[1:]} {p['ready']:%a %d at %H:%M}, {span(p['24h'][1])} late",
                "security", "Let the person on call decide, with the limits on one page", decision="Who may decide outside office hours", rank=1)
        elif p["24h"][0] == UNKNOWN:
            add("NO-TIME", "AMBER", "clock", x["id"], f"{name}: nobody wrote when it was sure, or who decided. There is no way to show that it was in time", "it", "Two new fields in the ticket of a major incident: sure at, and decided at")
        if p["72h"][0] == LATE:
            add("LATE-72H", "RED", "clock", x["id"], f"{name}: its impact was in writing {span(p['72h'][1])} after the 72 hours", "security", "A half-page template with the severity, the impact and what is still not known")
        elif p["72h"][0] == UNKNOWN and x["sure"]:
            add("NO-IMPACT", "AMBER", "clock", x["id"], f"{name}: its impact was never written down, so there was nothing to send at 72 hours", "security", "Write it now, while people remember, and use it as the example of the template")
        if p["month"][0] == LATE:
            add("LATE-MONTH", "AMBER", "clock", x["id"], f"{name}: the cause came {span(p['month'][1])} after the final report was due", "it", "Give each root cause a date: 25 days after the notification")
    slow = [x for x in rv.incidents if x["word"] in {NOTIFY, COULD} and (x["to_sure"] or 0) > s.assess_hours]
    if slow:
        add("SLOW-TO-BE-SURE", "AMBER", "clock", _list(x["id"] for x in slow), f"{pl(len(slow), 'incident')} took more than {s.assess_hours:g} hours from the first alert to being sure: " + _list(f"{x['id']} ({span(x['to_sure'])})" for x in slow)
            + ". The clock was not running, but the first assessment has to be prompt", "security", "A first assessment within 4 hours, at any time of the day")
    for x in (x for x in rv.incidents if x["word"] == COULD):
        add("COULD-HAVE", "AMBER", "clock", x["id"], f"{x['id']}, {x['title'][0].lower() + x['title'][1:]}: it was stopped in time, and the directive also counts the ones that could have done serious harm", "security", "Decide, and write one line with the reason", decision="Whether the ones stopped in time are notified", rank=4)
    for p in pairs:
        add("TOGETHER", "AMBER", "clock", _list(x.id for x in p), f"{_list(x.id for x in p)}: the same cause ({p[0].cause}) within {s.repeat_months} months, and {sum(x.loss for x in p):,.0f} {s.currency} between them. Each one is below the limit, and together they are not",
            "it", "Read each new incident next to the ones with the same cause", decision="", rank=5)

    # --- who can send it
    rv.gaps = gaps(d)
    can = [x for x in d.senders if x.access]
    long = [g for g in rv.gaps if g["hours"] >= 24]
    if not can:
        add("NOBODY", "RED", "people", "Everybody", "nobody has both the permission and the account to send a notification", "security", "Name two people and give them the account", decision="Who sends it", rank=0)
    elif long:
        g, first = max(long, key=lambda g: g["hours"]), long[0]
        add("NOBODY-THERE", "RED", "people", f"{g['from']:%a %d %b} to {g['to']:%a %d %b}", f"in the next {s.look_ahead_days} days there are {pl(len(long), 'stretch', 'stretches')} of 24 hours or more with nobody who can send it. The longest goes from {g['from']:%a %d %b at %H:%M} to {g['to']:%a %d %b at %H:%M}, "
            f"{g['hours']:g} hours", "it", "Give the account and the permission to the people on call", decision=f"Who sends it from {first['from']:%a %d %b at %H:%M}", rank=0, at=max(first["from"], now))
    if len(can) == 1:
        add("ONE-PERSON", "AMBER", "people", can[0].role, f"only one person can send it: {can[0].role}", "security", "Name a second one")
    untested = [x for x in can if not x.tested or (now - x.tested).days > s.test_days]
    if untested:
        add("NOT-TESTED", "AMBER", "people", _list(x.role for x in untested), "the account has not been tried in the last " + f"{s.test_days} days: " + _list(f"{x.role} ({f'{x.tested:%d %b %Y}' if x.tested else 'never'})" for x in untested), "security", "Sign in once a quarter, and write the date")
    blind = [x for x in d.senders if x.always and not x.access]
    if blind and can:
        add("ON-CALL-BLIND", "AMBER", "people", _list(x.role for x in blind), f"{_list(x.role for x in blind)}: on call at any time, and may not send it", "it", "Same answer as for the hours with nobody")

    # --- the ten measures
    by = {k: [m for m in d.measures if m["ref"] == k] for k in TEN}
    for k, title in TEN.items():
        rows = by[k] or [{"ref": k, "measure": title, "status": "", "owner": "", "proof": "", "date": None, "days": 365}]
        for m in rows:
            st = norm(m["status"])
            ends = m["date"] + timedelta(days=m["days"]) if m["date"] else None
            w = MISSING if not st or st in {"no", "none", "missing", "not started"} else STARTED if st in {"started", "partial", "in progress", "planned"} else NOPROOF if not m["proof"] or not ends else OLD if ends < now else FORCE
            rv.measures.append({"ref": k, "title": title, "measure": m["measure"], "word": w, "owner": m["owner"], "proof": m["proof"], "date": m["date"], "ends": ends})

    def named(w):
        return [m for m in rv.measures if m["word"] == w]
    for code, w, sev, text, action in (("MISSING", MISSING, "RED", "not there", "A date and an owner for each one, approved by the management body"), ("NO-PROOF", NOPROOF, "AMBER", "said to be in force, with nothing to show for it", "One proof each, with its date"),
                                       ("OLD-PROOF", OLD, "AMBER", "in force, with a proof that is out of date", "Repeat the test, starting with the oldest"), ("STARTED", STARTED, "AMBER", "started and not finished", "A date for each one")):
        ms = named(w)
        if ms:
            add(code, sev, "measures", _list(f"({m['ref']})" for m in ms), f"{pl(len(ms), 'measure')} {text}: " + _list((f"({m['ref']}) {m['measure'][0].lower() + m['measure'][1:]}" + (f", since {m['ends']:%d %b %Y}" if w == OLD else "")) for m in ms), "security", action,
                decision="What to do with the measures that are missing" if w == MISSING else "", rank=3)
    none = [m for m in rv.measures if not m["owner"] and m["word"] != MISSING]
    if none:
        add("NO-OWNER", "AMBER", "measures", _list(f"({m['ref']})" for m in none), f"{pl(len(none), 'measure')} with nobody's name: " + _list(f"({m['ref']}) {m['measure'][0].lower() + m['measure'][1:]}" for m in none), "it", "A name for each one")

    # --- suppliers
    for x in d.suppliers:
        w = "No clause" if x["notice"] is None else "Too long" if x["notice"] > s.supplier_hours else "Fine"
        told = [hours_between(y.supplier_knew, y.alert, s) for y in year if y.supplier_knew and norm(y.supplier) == norm(x["supplier"])]
        rv.suppliers.append(x | {"word": w, "told": max(told) if told else None})
    bad = [x for x in rv.suppliers if x["key"] and x["word"] == "No clause"]
    if bad:
        add("NO-CLAUSE", "RED", "suppliers", _list(x["supplier"] for x in bad), f"{pl(len(bad), 'key supplier')} with nothing in the contract about telling us of an incident: " + _list(f"{x['supplier']} ({x['service'].lower()})" for x in bad), "buying", "One paragraph: which incidents, in how many hours and to which phone", 10, "The clause to ask the key suppliers for", 2)
    slow_s = [x for x in rv.suppliers if x["key"] and x["word"] == "Too long"]
    if slow_s:
        add("LONG-CLAUSE", "AMBER", "suppliers", _list(x["supplier"] for x in slow_s), f"{pl(len(slow_s), 'key supplier')} may take more than {s.supplier_hours:g} hours to tell us: " + _list(f"{x['supplier']}, {x['notice']:g} h" for x in slow_s), "buying", "Ask for it at the renewal")
    for x in rv.suppliers:
        if x["told"] and x["told"] > s.supplier_hours:
            add("TOLD-LATE", "AMBER", "suppliers", x["supplier"], f"{x['supplier']} knew of its incident {span(x['told'])} before telling us. Our clock had not started, and our customers could have heard it first", "buying", "Bring that date to the next service review")

    # --- management body
    ok = parse_dt(s.approved_on)
    if not ok:
        add("NOT-APPROVED", "RED", "board", "The measures", "there is no date for the approval of the measures by the management body. Article 20 asks for it", "board", "Put them on the agenda of the next meeting, with this page", 15, "Approve the measures, with a date", 2)
    late = [x for x in d.board if not x["trained"] or (now - x["trained"]).days > s.training_days]
    if late:
        add("NOT-TRAINED", "AMBER", "board", _list(x["member"] for x in late), f"{len(late)} of {pl(len(d.board), 'member')} of the management body with no training in the last {s.training_days} days: " + _list(x["member"] for x in late), "board", "One hour, with two incidents of this year as the example")

    order = list(AREAS)
    rv.findings.sort(key=lambda f: (SEV[f.severity], order.index(f.area), f.due or now, f.subject))
    seen = {}
    for f in sorted((f for f in rv.findings if f.decision), key=lambda f: (f.rank, f.due or now)):
        if f.decision in seen:
            seen[f.decision]["detail"] += "; " + f.subject
            continue
        seen[f.decision] = {"decision": f.decision, "detail": f.subject if f.code == "LATE-24H" else f.text[0].upper() + f.text[1:], "owner": f.owner, "due": f.due}
    for x in seen.values():
        if x["decision"].startswith("Who may decide"):
            x["detail"] = "It is where the time went in " + x["detail"].replace(";", " and", 1) if x["detail"].count(";") == 1 else "It is where the time went in " + x["detail"]
    rv.decisions = list(seen.values())
    rv.status = "RED" if any(f.severity == "RED" for f in rv.findings) else "AMBER" if rv.findings else "GREEN"
    return rv


def summary(d: Data, rv: Review) -> dict:
    real = [x for x in rv.incidents if x["word"] == NOTIFY]
    long = [g for g in rv.gaps if g["hours"] >= 24]
    return {"status": rv.status, "scope": rv.scope, "incidents": len(rv.incidents), "notify": len(real), "in24": sum(x["play"]["24h"][0] == OK for x in real), "in72": sum(x["play"]["72h"][0] == OK for x in real),
            "inmonth": sum(x["play"]["month"][0] == OK for x in real), "all": sum(all(x["play"][k][0] == OK for k in ("24h", "72h", "month")) for x in real), "attacks": sum(x["attack"] for x in real),
            "could": sum(x["word"] == COULD for x in rv.incidents), "together": sum(x["word"] == TOGETHER for x in rv.incidents), "below": sum(x["word"] == BELOW for x in rv.incidents),
            "gaps": len(long), "longest": max((g["hours"] for g in rv.gaps), default=0), "next": long[0] if long else None, "force": sum(m["word"] == FORCE for m in rv.measures), "measures": len(rv.measures),
            "red": sum(f.severity == "RED" for f in rv.findings), "amber": sum(f.severity == "AMBER" for f in rv.findings), "decisions": len(rv.decisions)}
