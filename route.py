#!/usr/bin/env python3
"""Eligibility check and routing for extracted, matched referrals.

Uses a synthetic payer table (data/payers.csv). No real eligibility APIs.
"""
from __future__ import annotations

import argparse, csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_payers(path: Path) -> dict[str, dict]:
    out = {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[row["payer"]] = row
    return out


def route_one(rec: dict, payers: dict[str, dict]) -> dict:
    payer_name = rec.get("payer") or ""
    plan = payers.get(payer_name)
    specialty = rec.get("specialty") or ""
    if not plan:
        eligibility = "unknown_payer"
        eligible = False
        pa = False
        reason = f"Payer '{payer_name}' is not in the synthetic directory."
    elif plan["status"] != "active" or plan["network"] != "in_network":
        eligibility = "ineligible"
        eligible = False
        pa = False
        reason = f"{payer_name} is {plan['status']} / {plan['network'].replace('_', ' ')}."
    else:
        pa_list = [s.strip() for s in (plan.get("prior_auth_specialties") or "").split(";") if s.strip()]
        pa = specialty in pa_list or "All" in pa_list
        eligibility = "eligible_prior_auth" if pa else "eligible"
        eligible = True
        reason = (
            f"{payer_name} is active and in network; prior auth required for {specialty}."
            if pa
            else f"{payer_name} is active and in network; no prior auth for {specialty}."
        )

    match = rec.get("match_status")
    if not eligible:
        queue = "eligibility_hold"
    elif pa:
        queue = "prior_auth_queue"
    elif rec.get("urgency") == "urgent" and match != "scheduled":
        queue = "urgent_queue"
    elif match == "leaked":
        queue = "leakage_followup"
    elif match == "scheduled":
        queue = "scheduled"
    else:
        queue = "watch"
    return {
        **rec,
        "eligibility_status": eligibility,
        "eligible": eligible,
        "prior_auth_required": pa,
        "eligibility_reason": reason,
        "route_queue": queue,
    }


def route_all(rows: list[dict], payers_path: Path = ROOT / "data" / "payers.csv") -> list[dict]:
    payers = load_payers(payers_path)
    return [route_one(r, payers) for r in rows]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", default=str(ROOT / "outputs" / "matched.json"))
    ap.add_argument("--out", default=str(ROOT / "outputs" / "routed.json"))
    args = ap.parse_args()
    rows = route_all(json.loads(Path(args.src).read_text()))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    # also a CSV queue
    csv_path = ROOT / "outputs" / "routing_queue.csv"
    fields = [
        "referral_id", "patient_name", "specialty", "urgency", "date_received", "age_days",
        "match_status", "payer", "eligibility_status", "prior_auth_required", "route_queue", "followup_task",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"routed {len(rows)} referrals -> {args.out}")
    from collections import Counter
    counts = Counter(r["route_queue"] for r in rows)
    for k, v in sorted(counts.items()):
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
