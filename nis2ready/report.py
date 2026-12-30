"""Outputs: report.html, nis2-pack.md (one page for the meeting) and the CSVs."""
from __future__ import annotations

import csv
import html
from pathlib import Path

from .checks import AREAS, BELOW, COULD, FORCE, LATE, MISSING, NOPROOF, NOTIFY, OK, OLD, STARTED, TOGETHER, UNKNOWN, Review, pl, span, summary
from .model import FILES, TEN, Data

e = html.escape
STEPS = (("24h", "24 h"), ("72h", "72 h"), ("month", "1 month"))


def write_csv(path: Path, rows: list[dict], header: list[str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows([{k: ("" if r.get(k) is None else r.get(k)) for k in header} for r in rows])


def _iso(x) -> str:
    return f"{x:%Y-%m-%d %H:%M}" if x else ""


def _when(x) -> str:
    return "" if not x else f"{x:%a %d %b %H:%M}"


def _step(p: dict | None, k: str) -> str:
    """«Late by 22 h 50 min», «In time, 9 h 30 min left», or that nobody wrote it."""
    if not p:
        return "–"
    w, m = p[k]
    return w if m is None else f"{w} by {span(m)}" if w == LATE else f"{w}, {span(m)} left"


def write_all(d: Data, rv: Review, out: Path) -> None:
    write_csv(out / "incidents-review.csv", [x | {k: _iso(x[k]) for k in ("alert", "sure", "decided", "limit")} | {"early_warning": _step(x["play"], "24h"), "notification": _step(x["play"], "72h"), "final_report": _step(x["play"], "month")} for x in rv.incidents],
              ["id", "title", "word", "why", "alert", "sure", "decided", "limit", "early_warning", "notification", "final_report"])
    write_csv(out / "nobody-there.csv", [{"from": _iso(g["from"]), "to": _iso(g["to"]), "hours": g["hours"]} for g in rv.gaps], ["from", "to", "hours"])
    write_csv(out / "measures-review.csv", [m | {"date": _iso(m["date"])[:10], "ends": _iso(m["ends"])[:10]} for m in rv.measures], ["ref", "measure", "word", "owner", "proof", "date", "ends"])
    write_csv(out / "findings.csv", [{"severity": f.severity, "area": AREAS[f.area], "code": f.code, "subject": f.subject, "finding": f.text, "owner": f.owner, "due": _iso(f.due), "action": f.action} for f in rv.findings],
              ["severity", "area", "code", "subject", "finding", "owner", "due", "action"])
    write_csv(out / "actions.csv", [{"ref": f"A{n:03d}", "severity": f.severity, "action": f.action, "subject": f.subject, "owner": f.owner, "due": _iso(f.due), "done": ""} for n, f in enumerate(rv.findings, 1)],
              ["ref", "severity", "action", "subject", "owner", "due", "done"])


def _source(d: Data) -> list[str]:
    out = [f"{FILES[k]} ({k}): {pl(v, 'row')}" for k, v in d.files.items()]
    if d.lost:
        out.append(f"{pl(d.lost, 'incident')} with no date of the first alert, not counted")
    return out


def _head(d: Data, sm: dict) -> str:
    return f"{d.settings.review:%a %d %b %Y %H:%M} · {pl(sm['incidents'], 'incident')} in {d.settings.months} months · {sm['scope'].lower()}"


def _line(sm: dict) -> str:
    if not sm["notify"]:
        return "no incident of the year passed a limit"
    return f"of {pl(sm['notify'], 'incident')} to notify, {sm['in24']} would have made the 24 hours and {sm['all'] or 'none'} the three times"


def pack_md(d: Data, rv: Review, title: str) -> str:
    s, sm = d.settings, summary(d, rv)
    out = [f"# {title}", "", _head(d, sm), "", f"**Result: {rv.status}** · **{_line(sm)}**", "", f"{rv.scope}: {rv.scope_why}.", "", "## Decisions", ""]
    out += [f"{n}. **{x['decision']}** — {x['detail']} · {x['owner']} · by {_when(x['due'])}" for n, x in enumerate(rv.decisions, 1)] or ["None."]
    out += ["", "## The incidents of the year, against the clock", "", "| Incident | Sure | Decided | 24 hours | 72 hours | 1 month |", "|---|---|---|---|---|---|"]
    out += [f"| {x['id']}, {x['title']} | {_when(x['sure'])} | {_when(x['decided'])} | " + " | ".join(_step(x["play"], k) for k, _ in STEPS) + " |" for x in rv.incidents if x["word"] == NOTIFY] or ["| None | | | | | |"]
    rest = [x for x in rv.incidents if x["word"] in {COULD, TOGETHER}]
    if rest:
        out += ["", "To look at with somebody who may decide: " + "; ".join(f"{x['id']} ({x['word'].lower()}: {x['why']})" for x in rest) + "."]
    out += ["", f"## When nobody can send it, in the next {s.look_ahead_days} days", ""]
    out += [f"- {_when(g['from'])} to {_when(g['to'])}: {g['hours']:g} hours" for g in rv.gaps if g["hours"] >= 24] or ["There is always somebody within 24 hours."]
    out += ["", "## The ten measures", "", "| | Measure | It is | Proof | Owner |", "|---|---|---|---|---|"]
    out += [f"| {m['ref']} | {m['measure']} | {m['word']} | {m['proof'] or '–'}{', ' + format(m['date'], '%d %b %Y') if m['date'] else ''} | {m['owner'] or '–'} |" for m in rv.measures]
    for sev in ("RED", "AMBER"):
        out += ["", f"## {sev.capitalize()} findings", ""]
        out += [f"- **{f.code}** · {f.text}" + (f" → {f.action} · {f.owner} · by {_when(f.due)}" if sev == "RED" else "") for f in rv.findings if f.severity == sev] or ["None."]
    out += ["", "## Sources", ""] + [f"- {x}" for x in _source(d)]
    out += ["", "## Notes", "", "- «To notify» uses the limits of the company (settings.json). The directive gives no figures for most sectors.",
            "- It says when somebody could have sent it, not that there was a duty to send it. That depends on the law of each country.", "- It is a tool for a meeting, not legal advice.", ""]
    return "\n".join(out)


CSS = """
:root{--bg:#f2eee6;--card:#fbf8f3;--ink:#0e1a24;--muted:#5d6670;--line:#e2dccf;--ok:#1e7a4c;--warn:#a46200;--bad:#b42318;--track:#e8e2d6;--c1:#1f4e79}
@media (prefers-color-scheme:dark){:root{--bg:#0e1a24;--card:#142331;--ink:#f2eee6;--muted:#a9b3bb;--line:#24364a;--ok:#4cc38a;
--warn:#f0a83a;--bad:#f2685c;--track:#2b333b;--c1:#5b9bd5}}
*{box-sizing:border-box}body{border-top:4px solid #c4672b}h1{font-weight:800;letter-spacing:-.025em;text-transform:uppercase;line-height:1.05}h1::before{content:"IGG · IT Ops toolkit";display:block;font:600 11px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.14em;text-transform:uppercase;color:#c4672b;margin-bottom:10px}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1100px;margin:0 auto;padding:28px 18px 60px}h1{font-size:26px;margin:0 0 4px}h2{font-size:18px;margin:34px 0 12px}h3{font-size:14px;margin:18px 0 8px}
.muted{color:var(--muted)}.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin-top:20px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}.tile b{display:block;font-size:24px;white-space:nowrap}
.overall{display:inline-block;margin-top:14px;padding:6px 14px;border-radius:99px;font-weight:700;border:2px solid currentColor}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}tr:last-child td{border-bottom:0}.wrap{overflow-x:auto}
.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.pill{display:inline-block;white-space:nowrap;padding:1px 8px;border-radius:99px;font-size:12px;font-weight:600;border:1px solid currentColor}
.red{color:var(--bad)}.amber{color:var(--warn)}.green{color:var(--ok)}.grey{color:var(--muted)}td.fix{font-size:13px;color:var(--muted);min-width:200px;max-width:340px}
.bar{display:inline-block;width:90px;height:8px;border-radius:4px;background:var(--track);vertical-align:middle;margin-right:8px;overflow:hidden}
.code{white-space:nowrap;font-size:13px}.subj{min-width:110px;overflow-wrap:normal;white-space:nowrap}.bar i{display:block;height:100%}.brk{overflow-wrap:anywhere;word-break:break-word}footer{margin-top:40px;font-size:13px}.small{font-size:12px}.inc{min-width:230px}.wrap+.wrap{margin-top:14px}
.track{display:inline-block;position:relative;width:120px;height:8px;border-radius:4px;background:var(--track);margin-top:6px;overflow:hidden}.track i{display:block;height:100%}.track u{position:absolute;left:33.3%;top:0;width:2px;height:100%;background:var(--ink)}
"""


COLOUR = {"RED": "red", "AMBER": "amber", OK: "green", LATE: "red", UNKNOWN: "grey", NOTIFY: "red", COULD: "amber", TOGETHER: "amber", BELOW: "grey", FORCE: "green", OLD: "amber", NOPROOF: "amber", STARTED: "amber", MISSING: "red",
          "No clause": "red", "Too long": "amber", "Fine": "green"}


def _pill(x: str, label: str = "") -> str:
    return f"<span class='pill {COLOUR.get(x, 'grey')}'>{e(label or x)}</span>"


def _table(head: list[str], rows: list[str], empty: str = "Nothing to show.") -> str:
    if not rows:
        rows = [f"<tr><td colspan='{len(head)}'>{e(empty)}</td></tr>"]
    return "<div class='wrap'><table><tr>" + "".join(f"<th>{e(h)}</th>" for h in head) + "</tr>" + "".join(rows) + "</table></div>"


def _track(x: dict) -> str:
    """The first 72 hours after being sure: how long until somebody decided, and where the 24 hours end."""
    if x["to_decided"] is None:
        return ""
    wait = min((x["to_decided"] + (x["to_sender"] or 0)) / 72 * 100, 100)
    colour = "ok" if x["play"]["24h"][0] == OK else "bad"
    return f"<span class='track'><i style='width:{max(wait, 1):.1f}%;background:var(--{colour})'></i><u></u></span>"


def render_html(d: Data, rv: Review, title: str) -> str:
    s, sm = d.settings, summary(d, rv)
    h = ["<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
         f"<title>{e(title)}</title><style>{CSS}</style></head><body><main>",
         f"<h1>{e(title)}</h1><p class='muted'>{e(_head(d, sm))}</p>",
         f"<span class='overall {rv.status.lower()}'>{rv.status} · {e(_line(sm))}</span>", "<div class='tiles'>"]
    tiles = [("In time at 24 hours", f"{sm['in24']} of {sm['notify']}"), ("In time at 72 hours", f"{sm['in72']} of {sm['notify']}"), ("In time at one month", f"{sm['inmonth']} of {sm['notify']}"), ("Longest time with nobody", f"{sm['longest']:g} h"),
             ("Stretches of 24 h or more", sm["gaps"]), ("Measures in force", f"{sm['force']} of {sm['measures']}"), ("Decisions", sm["decisions"]), ("Red / amber", f"{sm['red']} / {sm['amber']}")]
    h += [f"<div class='tile'><span class='muted'>{e(k)}</span><b>{e(str(v))}</b></div>" for k, v in tiles] + ["</div>"]
    h.append(f"<p><b>{e(rv.scope)}</b>: {e(rv.scope_why)}.</p>")
    h.append("<h2>The incidents of the year, against the clock</h2><p class='muted'>The bar is the time from being sure to having somebody who could send it, over 72 hours. The mark is where the 24 hours end.</p>")
    show = [x for x in rv.incidents if x["word"] == NOTIFY]
    h.append(_table(["Incident", "Sure", "Decided"] + [n for _, n in STEPS], [f"<tr><td class='inc'><b>{e(x['id'])}</b> {e(x['title'])}<br><span class='muted small'>{e(x['why'])}{' · an attack' if x['attack'] else ' · not an attack'}</span></td><td class='num'>{e(_when(x['sure']))}</td>"
                    f"<td class='num'>{e(_when(x['decided']))}<br>{_track(x)}</td>" + "".join(f"<td>{_pill(x['play'][k][0])}<br><span class='muted small'>{'' if x['play'][k][1] is None else e(span(x['play'][k][1])) + (' over' if x['play'][k][0] == LATE else ' left')}</span></td>" for k, _ in STEPS) + "</tr>" for x in show], "No incident passed a limit."))
    rest = [x for x in rv.incidents if x["word"] in {COULD, TOGETHER}]
    if rest:
        h.append(_table(["Below the limits, and worth a look", "", "Why"], [f"<tr><td class='brk'><b>{e(x['id'])}</b> {e(x['title'])}</td><td>{_pill(x['word'])}</td><td class='brk'>{e(x['why'])}</td></tr>" for x in rest]))
    h.append(f"<p class='muted'>And {pl(sm['below'], 'incident')} below every limit, in incidents-review.csv.</p>")
    h.append(f"<h2>When nobody can send it, in the next {s.look_ahead_days} days</h2>")
    h.append(_table(["From", "To", "Hours"], [f"<tr><td>{e(_when(g['from']))}</td><td>{e(_when(g['to']))}</td><td class='num'><b class='{'red' if g['hours'] >= 24 else 'muted'}'>{g['hours']:g}</b></td></tr>" for g in rv.gaps if g["hours"] >= 24], "There is always somebody within 24 hours."))
    h.append("<h2>Decisions</h2>")
    h.append(_table(["Decision", "Detail", "Owner", "Before"], [f"<tr><td><b>{e(x['decision'])}</b></td><td class='brk'>{e(x['detail'])}</td><td>{e(x['owner'])}</td><td class='num'>{e(_when(x['due']))}</td></tr>" for x in rv.decisions]))
    h.append("<h2>The ten measures of article 21</h2>")
    h.append(_table(["", "Measure", "It is", "Proof", "Owner"], [f"<tr><td class='code'>{e(m['ref'])}</td><td><b>{e(m['measure'])}</b><br><span class='muted small'>{e(TEN[m['ref']])}</span></td><td>{_pill(m['word'])}</td><td class='brk'>{e(m['proof'] or '–')}<br><span class='muted small'>{'' if not m['date'] else format(m['date'], '%d %b %Y')}</span></td>"
                    f"<td>{e(m['owner'] or '–')}</td></tr>" for m in rv.measures]))
    if rv.suppliers:
        h.append("<h2>How long the suppliers may take to tell us</h2>")
        h.append(_table(["Supplier", "In the contract", "", "It took", "Renews"], [f"<tr><td><b>{e(x['supplier'])}</b><br><span class='muted small'>{e(x['service'])}{'' if x['key'] else ' · not key'}</span></td><td>{'nothing' if x['notice'] is None else format(x['notice'], 'g') + ' hours'}</td><td>{_pill(x['word'] if x['key'] or x['word'] == 'Fine' else '', x['word'])}</td>"
                        f"<td>{'–' if x['told'] is None else span(x['told'])}</td><td class='num'>{'–' if not x['renews'] else format(x['renews'], '%d %b %Y')}</td></tr>" for x in rv.suppliers]))
    for area, label in AREAS.items():
        fs = [f for f in rv.findings if f.area == area]
        h.append(f"<h2>{e(label)} <span class='muted'>({len(fs)})</span></h2>")
        h.append(_table(["", "Code", "Finding", "Action", "Owner", "Before"], [f"<tr><td>{_pill(f.severity)}</td><td class='code'>{e(f.code)}</td><td class='brk'>{e(f.text)}</td><td class='fix'>{e(f.action)}</td><td>{e(f.owner)}</td>"
                        f"<td class='num'>{e(_when(f.due))}</td></tr>" for f in fs], "Nothing to report."))
    h.append(f"<footer class='muted'>An incident is «to notify» from {s.limit_hours:g} hours without service, {s.limit_people:,.0f} people or {s.limit_loss:,.0f} {e(s.currency)}. These limits are the company's own (settings.json): the directive gives no figures for most sectors. Times in {e(s.timezone)}. Not legal advice.<br>"
             + e(" · ".join(_source(d))) + "</footer></main></body></html>")
    return "\n".join(h)
