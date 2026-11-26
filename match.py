#!/usr/bin/env python3
"""Join extracted referrals to the visit schedule and flag leakage.

A referral is leaked when, as of the demo date, it is older than N days
and has no scheduled visit. Default N=7, as-of date=2026-11-25.
"""
from __future__ import annotations

import argparse, csv, json
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_AS_OF = date(2026, 11, 25)
WINDOW_DAYS = 7


def parse_date(s: str | None) -> date | None:
    if not s:
        return None
    return datetime.strptime(s, "%Y-%m-%d").date()


def load_visits(path: Path) -> dict[str, dict]:
    out = {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[row["referral_id"]] = row
    return out


def classify(rec: dict, visit: dict | None, as_of: date, window: int) -> dict:
    received = parse_date(rec.get("date_received"))
    age = (as_of - received).days if received else None
    has_visit = bool(visit and visit.get("visit_date"))
    if has_visit:
        status = "scheduled"
    elif age is None:
        status = "unknown"
    elif age > window:
        status = "leaked"
    else:
        status = "pending"
    task = None
    if status == "leaked":
        task = (
            f"Follow up on {rec.get('referral_id')} ({rec.get('patient_name') or 'unknown'}): "
            f"{rec.get('specialty') or 'specialty unstated'} referral received {rec.get('date_received')} "
            f"({age} days ago) still has no scheduled visit. Call the referring office and offer the next open slot."
        )
    elif status == "pending":
        remaining = window - (age or 0)
        task = (
            f"Watch {rec.get('referral_id')}: no visit yet, {remaining} day(s) left before the 7-day leakage flag."
        )
    return {
        **rec,
        "visit_date": visit.get("visit_date") if visit else None,
        "visit_clinic": visit.get("clinic") if visit else None,
        "age_days": age,
        "match_status": status,
        "followup_task": task,
    }


def match_all(
    extractions: list[dict],
    visits_path: Path = ROOT / "data" / "visits.csv",
    as_of: date = DEFAULT_AS_OF,
    window: int = WINDOW_DAYS,
) -> list[dict]:
    visits = load_visits(visits_path)
    return [classify(r, visits.get(r.get("referral_id") or ""), as_of, window) for r in extractions]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", default=str(ROOT / "outputs" / "extractions.json"))
    ap.add_argument("--out", default=str(ROOT / "outputs" / "matched.json"))
    ap.add_argument("--as-of", default="2026-11-25")
    ap.add_argument("--window", type=int, default=7)
    args = ap.parse_args()
    rows = json.loads(Path(args.src).read_text())
    as_of = datetime.strptime(args.as_of, "%Y-%m-%d").date()
    out = match_all(rows, as_of=as_of, window=args.window)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    leaked = [r for r in out if r["match_status"] == "leaked"]
    print(f"matched {len(out)} referrals; leaked={len(leaked)} pending={sum(r['match_status']=='pending' for r in out)} scheduled={sum(r['match_status']=='scheduled' for r in out)}")
    for r in leaked:
        print(f"  LEAK {r['referral_id']} {r['patient_name']} {r['specialty']} {r['age_days']}d")
        print(f"       {r['followup_task']}")


if __name__ == "__main__":
    main()
