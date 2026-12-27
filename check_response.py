"""Reproduce the JOOCHEAN lead response example. Python 3.9+, no network or dependencies."""
from pathlib import Path
from datetime import datetime, timedelta
from statistics import median
import csv
import sqlite3

BASE = Path(__file__).resolve().parent
def read(name):
    with (BASE / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def check(cond, message):
    if not cond:
        raise ValueError(message)

def stamp(s):
    return datetime.fromisoformat(s) if s else None

def interval(a, b):
    # The sample is staffed daily 09:00–18:00 in Minsk, without holidays.
    d = a.replace(hour=0, minute=0)
    staffed = timedelta()
    while d <= b:
        first = max(a, d + timedelta(hours=9))
        last = min(b, d + timedelta(hours=18))
        staffed += max(last - first, timedelta())
        d += timedelta(days=1)
    return int((b - a).total_seconds() // 60), int(staffed.total_seconds() // 60)

def main():
    rows, queue = read("lead-response.csv"), read("open-queue.csv")
    check(len(rows) == 200 and len(queue) == 8, "Unexpected file size")
    check(len({x["lead_id"] for x in rows + queue}) == 208, "Duplicate request ID")
    now = stamp("2026-12-14 10:30")
    for x in rows + queue:
        t, crm = stamp(x["submitted_at"]), stamp(x["crm_at"])
        historical = "first_attempt_at" in x
        end = stamp(x["first_attempt_at"] if historical else x["as_of"])
        k = "wait_min" if historical else "elapsed_min"
        check(t <= crm <= end and x["source"] in ("Y", "G"), x["lead_id"])
        check(interval(t, end) == (int(x[k]), int(x["staffed_min"])), "Incorrect clocks")
        check(x["intake"] == ("in" if 9 <= t.hour < 18 else "out"), "Wrong shift")
        if historical:
            p, c = stamp(x["first_payment_at"]), stamp(x["contact_at"])
            check(t + timedelta(days=14) <= now, "Incomplete follow-up")
            check(c is None or end <= c <= now, "Contact chronology")
            check(not p or (c and c <= p <= t + timedelta(days=14)), "Payment chronology")
            check(int(x["paid_14d"]) == int(bool(p)), "Payment flag")
        else:
            check(end == now, "Unexpected queue time")
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE leads (lead_id TEXT PRIMARY KEY, source TEXT, submitted_at TEXT, first_attempt_at TEXT, first_payment_at TEXT)")
    con.executemany("INSERT INTO leads VALUES (:lead_id,:source,:submitted_at,:first_attempt_at,:first_payment_at)", rows)
    cursor = con.execute((BASE / "lead-response.sql").read_text(encoding="utf-8"))
    results = cursor.fetchall()
    print(" | ".join(x[0] for x in cursor.description))
    for row in results:
        print(" | ".join(map(str, row)))
    check(results == [("Y",100,18,0,40,12,60,6,18,30,10,22),
                      ("G",100,21,0,80,20,20,1,21,25,5,17)], "Unexpected comparison")
    waits = sorted(int(r["wait_min"]) for r in rows)
    check(median(waits)==13 and waits[179]==766, "Median / P90")
    check(sum(int(r["staffed_min"])<=15 for r in rows)==149, "Staffed SLA")
    check(sum(bool(r["contact_at"]) for r in rows)==136, "Contact count")
    check(sum(int(r["elapsed_min"])>15 for r in queue)==5, "Queue count")
    for c, expected in (("Y",(64,15)), ("G",(96,21))):
        group = [r for r in rows if r["intake"]=="in" and r["source"]==c]
        check((len(group),sum(int(r["paid_14d"]) for r in group))==expected, "In-shift results")
    lunch = [r for r in rows if 11 <= stamp(r["submitted_at"]).hour < 13]
    check((len(lunch),sum(int(r["wait_min"])>15 for r in lunch))==(51,19), "11–13 count")
    check(sum(int(r["wait_min"])>15 and r["intake"]=="in" for r in rows)==40, "In-shift delays")
    for m,expected in (("A",(61,23,30,47)),("B",(65,10,44,52)),("C",(74,7,46,50))):
        team = [r for r in rows if r["agent"]==m]
        check((len(team),sum(r["intake"]=="out" for r in team),
               sum(int(r["wait_min"])<=15 for r in team),
               sum(int(r["staffed_min"])<=15 for r in team))==expected, "Team results")
    # Edge cases. No attempt is absent from both timing groups but remains in the overall denominator.
    sql = (BASE / "lead-response.sql").read_text(encoding="utf-8")
    con.execute("UPDATE leads SET first_attempt_at=NULL WHERE lead_id=(SELECT lead_id FROM leads WHERE source='Y' LIMIT 1)")
    result = con.execute(sql).fetchone()
    check(result[1:4]==(100,18,1) and result[4]+result[6]==99, "Lost uncalled lead")
    con.execute("UPDATE leads SET first_attempt_at=NULL WHERE source='Y'")
    check(all(r[-1] is None for r in con.execute(sql)), "Missing stratum should suppress comparison")
    con.close()
    print("OK: 200 leads, 39 payers, 136 contacts, 8 open, 5 overdue. Sample data only.")

if __name__ == "__main__":
    main()
