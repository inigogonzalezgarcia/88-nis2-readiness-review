"""Command line: `demo` writes the fictional VanArsdel data to sample_data/ and builds the outputs; `review` runs on your own
files; `clock` gives the three times of an incident that is happening now; `new` writes empty files to start with."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import report, simulate
from .checks import deadlines, first_sender, pl, review, summary
from .model import Data, load, load_senders, load_settings, parse_dt


def run(data: Path, out: Path, title: str | None = None) -> dict:
    d = load(data)
    rv = review(d)
    title = title or f"{d.settings.organisation} · NIS2 readiness"
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.html").write_text(report.render_html(d, rv, title), encoding="utf-8")
    (out / "nis2-pack.md").write_text(report.pack_md(d, rv, title), encoding="utf-8")
    report.write_all(d, rv, out)
    return summary(d, rv)


def clock(when: str, data: Path | None) -> list[str]:
    t = parse_dt(when)
    if not t or ":" not in when:
        raise ValueError(f"«{when}» is not a date and an hour: use \"2026-12-31 22:15\"")
    s = load_settings(data / "settings.json" if data else Path("no-settings"))
    x = deadlines(t, s)
    out = [f"Sure on             {t:%a %d %b %Y %H:%M} ({s.timezone})", f"Early warning       before {x['24h']:%a %d %b %Y %H:%M}   is it an attack? does it reach other countries?",
           f"Notification        before {x['72h']:%a %d %b %Y %H:%M}   severity, impact and signs of the attack", f"Final report        before {x['month']:%a %d %b %Y %H:%M}   cause and measures; sooner if the notification goes sooner"]
    if data and (data / "senders.csv").exists():
        who = first_sender(Data([], [], load_senders(data / "senders.csv"), settings=s), t)
        out.append("Who can send it     nobody in the next 31 days" if not who else f"Who can send it     {who[1]}, " + ("now" if who[0] == t else f"from {who[0]:%a %d %b %H:%M}") + ("" if who[0] <= x["24h"] else "   TOO LATE: find somebody now"))
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="nis2ready", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    dm = sub.add_parser("demo", help="write the fictional data to sample_data/ and build the outputs")
    dm.add_argument("--data", type=Path, default=Path("sample_data"))
    dm.add_argument("--out", type=Path, default=Path("output"))
    rv = sub.add_parser("review", help="build the outputs from your own files")
    rv.add_argument("data", type=Path, help="folder with measures.csv, incidents.csv and senders.csv, and optionally suppliers.csv, board.csv and settings.json")
    rv.add_argument("--out", type=Path, default=Path("output"))
    rv.add_argument("--title", help="title of the report and the pack")
    ck = sub.add_parser("clock", help="the three times of an incident, and who can send the first one")
    ck.add_argument("when", help="when you were sure, for example \"2026-12-31 22:15\"")
    ck.add_argument("--data", type=Path, help="folder with senders.csv and settings.json")
    nw = sub.add_parser("new", help="write empty files with the right columns")
    nw.add_argument("data", type=Path)
    a = p.parse_args(argv)
    try:
        if a.cmd == "clock":
            print("\n".join(clock(a.when, a.data)))
            return 0
        if a.cmd == "new":
            print(f"{a.data}/: " + (", ".join(simulate.template(a.data)) or "every file was there already"))
            return 0
        if a.cmd == "demo":
            simulate.write(a.data)
        sm = run(a.data, a.out, getattr(a, "title", None))
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"{sm['status']}: {pl(sm['incidents'], 'incident')}, {sm['notify']} to notify; in time at 24 hours {sm['in24']}, at 72 hours {sm['in72']}, at one month {sm['inmonth']}, all three {sm['all']}; "
          f"{pl(sm['gaps'], 'stretch', 'stretches')} of 24 hours or more with nobody who can send it, the longest of {sm['longest']:g} h; {sm['force']} of {pl(sm['measures'], 'measure')} in force; {sm['red']} red and {sm['amber']} amber findings, {pl(sm['decisions'], 'decision')}")
    print(f"outputs in {a.out}/: report.html, nis2-pack.md, incidents-review.csv, nobody-there.csv, measures-review.csv, findings.csv, actions.csv")
    return 0
