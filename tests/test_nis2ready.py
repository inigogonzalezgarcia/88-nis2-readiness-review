from datetime import datetime, timedelta

import pytest

from nis2ready import simulate
from nis2ready.checks import (BELOW, COULD, FORCE, LATE, MISSING, NOPROOF, NOTIFY, OK, OLD, STARTED, TOGETHER, UNKNOWN, deadlines, first_sender, gaps, play, review, scope,
                              span, summary)
from nis2ready.cli import clock, main
from nis2ready.model import TEN, Data, Incident, Sender, Settings, add_hours, add_months, load, number, parse_dt

NOW = datetime(2026, 12, 30, 9)
T = parse_dt


def settings(**k):
    return Settings(**({"review": NOW, "employees": 400, "turnover_m": 90, "balance_m": 70, "sector": "machinery", "approved_on": "2026-02-01", "holidays": ["2027-01-01"]} | k))


def measures(**k):
    return [{"ref": r, "measure": t, "status": "In force", "owner": "IT manager", "proof": "Report", "date": datetime(2026, 12, 1), "days": 365} | k for r, t in TEN.items()]


def always():
    return [Sender("On call", True, True, datetime(2026, 12, 1)), Sender("IT manager", False, True, datetime(2026, 12, 1))]


def data(incidents=(), senders=None, **k):
    return Data(k.pop("measures", measures()), list(incidents), always() if senders is None else senders, k.pop("suppliers", []), k.pop("board", []), settings(**k))


def inc(id="I1", alert="2026-06-10 10:00", sure="2026-06-10 11:00", decided="2026-06-10 12:00", assessed="2026-06-10 15:00", cause_at="2026-06-12 09:00", **k):
    return Incident(id, "Something stopped", T(alert), T(sure), T(decided), T(assessed), T(cause_at), **({"hours": 10} | k))


def codes(d):
    return [f.code for f in review(d).findings]


def test_parsing():
    assert parse_dt("31/12/2026 22:15") == parse_dt("2026-12-31T22:15") == datetime(2026, 12, 31, 22, 15)
    assert [number(x) for x in ("118.000", "118,000", "1.234,50 €", "1,234.50", "12,5", "", "none")] == [118000, 118000, 1234.5, 1234.5, 12.5, 0, 0]
    assert [span(x) for x in (0.5, 22 + 5 / 6, 24, 71.9, 72, 200)] == ["0 h 30 min", "22 h 50 min", "24 h", "71 h 54 min", "3 days", "8 days"]


def test_a_company_with_nothing_to_do():
    rv = review(data([inc()]))
    assert rv.status == "GREEN" and not rv.findings and not rv.decisions
    assert [rv.incidents[0]["play"][k][0] for k in ("24h", "72h", "month")] == [OK] * 3


def test_real_hours_when_the_clocks_change():
    s = settings()
    assert add_hours(T("2026-10-24 12:00"), 24, s) == T("2026-10-25 11:00")       # 25-hour night
    assert add_hours(T("2026-03-28 12:00"), 24, s) == T("2026-03-29 13:00")       # 23-hour night
    assert add_hours(T("2026-10-24 12:00"), 24, settings(timezone="")) == T("2026-10-25 12:00")
    assert add_hours(T("2026-10-24 12:00"), 24, settings(timezone="Nowhere/Town")) == T("2026-10-25 12:00")


def test_one_month():
    assert add_months(T("2026-01-31 10:00")) == T("2026-02-28 10:00")
    assert add_months(T("2026-12-15")) == T("2027-01-15") and add_months(T("2026-03-31"), -12) == T("2025-03-31")
    assert add_months(T("2028-01-31")) == T("2028-02-29")


def test_the_month_counts_from_the_notification():
    s, sure = settings(), T("2026-06-10 11:00")
    assert deadlines(sure, s)["month"] == T("2026-07-13 11:00")
    assert deadlines(sure, s, T("2026-06-11 09:00"))["month"] == T("2026-07-11 09:00")
    assert deadlines(sure, s, T("2026-06-30 09:00"))["month"] == T("2026-07-13 11:00")    # sent late: no extra time


def test_24_hours_and_who_decides():
    edge = data([inc(sure="2026-06-10 11:00", decided="2026-06-11 11:00", assessed="2026-06-11 11:00")])
    assert play(edge, edge.incidents[0])["24h"] == (OK, 0) and codes(edge) == []
    late = data([inc(decided="2026-06-11 11:01", assessed="2026-06-11 12:00")])
    f = [f for f in review(late).findings if f.code == "LATE-24H"]
    assert len(f) == 1 and f[0].severity == "RED" and "Nobody decided until" in f[0].text


def test_decided_and_nobody_to_send_it():
    office = [Sender("IT manager", False, True, datetime(2026, 12, 1)), Sender("Security", False, True, datetime(2026, 12, 1))]
    d = data([inc(alert="2026-06-12 19:00", sure="2026-06-12 20:00", decided="2026-06-12 20:30", assessed="2026-06-12 22:00", cause_at="2026-06-20 09:00")], office)    # a Friday night
    p = play(d, d.incidents[0])
    assert p["24h"][0] == LATE and p["ready"] == T("2026-06-15 08:00") and p["72h"][0] == OK
    assert any("Nobody could send it until" in f.text for f in review(d).findings)


def test_what_nobody_wrote_is_not_in_time():
    d = data([inc("A", sure="", decided=""), inc("B", assessed="")])
    rv = review(d)
    assert rv.incidents[0]["play"]["24h"][0] == UNKNOWN and rv.incidents[1]["play"]["72h"][0] == UNKNOWN
    assert sorted(f.code for f in rv.findings) == ["NO-IMPACT", "NO-TIME"] and summary(d, rv)["all"] == 0


def test_no_cause_after_a_month_is_late_and_before_it_is_not():
    assert "LATE-MONTH" in codes(data([inc(cause_at="")]))
    assert codes(data([inc(alert="2026-12-28 10:00", sure="2026-12-28 11:00", decided="2026-12-28 12:00", assessed="2026-12-28 15:00", cause_at="")])) == []


def test_the_limits_are_the_company_s():
    xs = [inc("A", hours=7.9), inc("B", hours=8), inc("C", hours=0, people=500), inc("D", hours=0, loss=99999), inc("E", hours=0, could=True), inc("F", alert="2025-06-10 10:00")]
    rv = review(data(xs))
    assert {x["id"]: x["word"] for x in rv.incidents} == {"A": BELOW, "B": NOTIFY, "C": NOTIFY, "D": BELOW, "E": COULD}
    assert [f.code for f in rv.findings] == ["COULD-HAVE"]


def test_the_same_cause_twice():
    a, b = inc("A", hours=2, loss=60000, cause="Expired certificate"), inc("B", alert="2026-11-10 10:00", sure="", decided="", hours=2, loss=50000, cause="expired  Certificate")
    rv = review(data([a, b]))
    assert [x["word"] for x in rv.incidents] == [TOGETHER] * 2 and [f.code for f in rv.findings] == ["TOGETHER"]
    b.loss = 30000
    assert codes(data([a, b])) == []
    b.loss, b.alert = 50000, T("2026-12-20 10:00")                                # more than six months later
    assert codes(data([a, b])) == []


def test_the_hours_with_nobody():
    office = [Sender("IT manager", False, True, datetime(2026, 12, 1)), Sender("Security", False, True, datetime(2026, 12, 1), (datetime(2026, 12, 24).date(), datetime(2027, 1, 3).date()))]
    d = data(senders=office, look_ahead_days=7)
    long = [g for g in gaps(d) if g["hours"] >= 24]
    assert [(g["from"], g["to"], g["hours"]) for g in long] == [(T("2026-12-31 18:00"), T("2027-01-04 08:00"), 86)]
    f = next(f for f in review(d).findings if f.code == "NOBODY-THERE")
    assert f.severity == "RED" and f.due == T("2026-12-31 18:00")
    assert gaps(data()) == [] and "NOBODY" in codes(data(senders=[Sender("On call", True, False)]))


def test_accounts_that_nobody_has_tried():
    d = data(senders=[Sender("On call", True, True), Sender("Night shift", True, False)])
    assert sorted(codes(d)) == ["NOT-TESTED", "ON-CALL-BLIND", "ONE-PERSON"]


def test_one_word_for_each_measure():
    ms = measures()
    ms[0]["status"], ms[1]["proof"], ms[2]["date"], ms[3]["status"], ms[4]["owner"] = "", "", datetime(2025, 12, 1), "Partial", ""
    rv = review(data(measures=ms[:9]))
    assert [m["word"] for m in rv.measures] == [MISSING, NOPROOF, OLD, STARTED, FORCE, FORCE, FORCE, FORCE, FORCE, MISSING]      # the letter that is not in the file is missing too
    assert sorted(f.code for f in rv.findings) == ["MISSING", "NO-OWNER", "NO-PROOF", "OLD-PROOF", "STARTED"]


def test_suppliers():
    def sup(name, key, notice):
        return {"supplier": name, "service": "Hosting", "key": key, "notice": notice, "renews": None, "owner": ""}
    x = inc(hours=1, supplier="Slow", supplier_knew=T("2026-06-08 10:00"))
    d = data([x], suppliers=[sup("None", True, None), sup("Slow", True, 72), sup("Good", True, 24), sup("Printers", False, None)])
    assert codes(d) == ["NO-CLAUSE", "LONG-CLAUSE", "TOLD-LATE"]
    x.supplier_knew = x.alert - timedelta(hours=24)
    assert codes(d) == ["NO-CLAUSE", "LONG-CLAUSE"]


def test_management_body():
    d = data(board=[{"member": "General manager", "trained": datetime(2026, 1, 15)}, {"member": "Finance", "trained": None}], approved_on="")
    fs = review(d).findings
    assert [f.code for f in fs] == ["NOT-APPROVED", "NOT-TRAINED"] and "1 of 2 members" in fs[1].text


def test_scope():
    def w(**k):
        return scope(settings(**k))[0]
    assert w(annex="I") == "Essential entity" and w(annex="II") == "Important entity"
    assert w(annex="I", employees=60, turnover_m=8, balance_m=5) == "Important entity"
    assert w(annex="I", employees=30, turnover_m=60, balance_m=9) == "Probably out"      # one of the two figures is small
    assert w(annex="I", employees=30, turnover_m=60, balance_m=50) == "Essential entity"
    assert w(annex="") == "Probably out"


def test_the_clock_of_tonight(tmp_path, capsys):
    simulate.write(tmp_path)
    out = "\n".join(clock("2026-12-31 22:15", tmp_path))
    assert "before Fri 01 Jan 2027 22:15" in out and "before Sun 03 Jan 2027 22:15" in out and "from Mon 04 Jan 08:00   TOO LATE" in out
    assert "Who can send it" not in "\n".join(clock("2026-12-31 22:15", None))
    assert main(["clock", "2026-12-31"]) == 2 and "not a date and an hour" in capsys.readouterr().err
    assert first_sender(load(tmp_path), T("2026-12-30 10:00")) == (T("2026-12-30 10:00"), "IT manager")


def test_demo_end_to_end(tmp_path, capsys):
    out = tmp_path / "out"
    assert main(["demo", "--data", str(tmp_path / "d"), "--out", str(out)]) == 0
    d = load(tmp_path / "d")
    rv = review(d)
    sm = summary(d, rv)
    assert (sm["status"], sm["incidents"], sm["notify"], sm["in24"], sm["in72"], sm["inmonth"], sm["all"], sm["attacks"]) == ("RED", 14, 4, 2, 2, 3, 0, 3)
    assert (sm["gaps"], sm["longest"], sm["force"], sm["measures"], sm["red"], sm["amber"], sm["decisions"]) == (5, 86, 6, 11, 7, 14, 6)
    assert {p.name for p in out.iterdir()} == {"report.html", "nis2-pack.md", "incidents-review.csv", "nobody-there.csv", "measures-review.csv", "findings.csv", "actions.csv"}
    page = (out / "report.html").read_text(encoding="utf-8")
    assert "INC-0389" in page and "None" not in page and ">nan" not in page and "7 red and 14 amber" in capsys.readouterr().out


def test_files_and_errors(tmp_path, capsys):
    assert main(["review", str(tmp_path / "nothing")]) == 2
    assert main(["new", str(tmp_path / "n")]) == 0 and main(["review", str(tmp_path / "n"), "--out", str(tmp_path / "o")]) == 0      # the empty files already run
    (tmp_path / "n" / "senders.csv").write_text("keep me", encoding="utf-8")
    simulate.template(tmp_path / "n")
    assert (tmp_path / "n" / "senders.csv").read_text(encoding="utf-8") == "keep me"
    simulate.write(tmp_path / "e")
    p = tmp_path / "e" / "incidents.csv"
    good = p.read_text(encoding="utf-8")
    p.write_text(good.replace("2026-08-17 08:30", "2026-08-14 08:30"), encoding="utf-8")
    assert main(["review", str(tmp_path / "e")]) == 2 and "INC-0389" in capsys.readouterr().err
    p.write_bytes(("\ufeff" + good.replace(",", ";")).encode("utf-8"))              # Excel in Spanish
    assert len(load(tmp_path / "e").incidents) == 14
    (tmp_path / "e" / "measures.csv").write_text("Ref,Status\nz,In force\n", encoding="utf-8")
    assert main(["review", str(tmp_path / "e")]) == 2
