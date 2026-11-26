#!/usr/bin/env python3
"""One-command pipeline: extract -> match -> route -> eval -> screenshots."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from extract import extract_all
from match import match_all
from route import route_all
from eval import evaluate, markdown_table
import csv


def main():
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    print("== extract ==")
    extracted = extract_all(use_llm=False)
    (out / "extractions.json").write_text(json.dumps(extracted, indent=2) + "\n")
    print(f"extracted {len(extracted)} referrals")
    print("== match ==")
    matched = match_all(extracted)
    (out / "matched.json").write_text(json.dumps(matched, indent=2) + "\n")
    print(
        "leaked={0} pending={1} scheduled={2}".format(
            sum(r["match_status"] == "leaked" for r in matched),
            sum(r["match_status"] == "pending" for r in matched),
            sum(r["match_status"] == "scheduled" for r in matched),
        )
    )
    print("== route / eligibility ==")
    routed = route_all(matched)
    (out / "routed.json").write_text(json.dumps(routed, indent=2) + "\n")
    fields = [
        "referral_id", "patient_name", "specialty", "urgency", "date_received", "age_days",
        "match_status", "payer", "eligibility_status", "prior_auth_required", "route_queue", "followup_task",
    ]
    with (out / "routing_queue.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in routed:
            w.writerow(r)
    from collections import Counter
    for k, v in sorted(Counter(r["route_queue"] for r in routed).items()):
        print(f"  {k}: {v}")
    print("== eval ==")
    labels = json.loads((ROOT / "data" / "labels.json").read_text())
    result = evaluate(extracted, labels)
    (out / "eval.json").write_text(json.dumps(result, indent=2) + "\n")
    md = markdown_table(result)
    (out / "eval.md").write_text(md)
    print(md)
    print("== screenshots ==")
    import render_screenshots
    render_screenshots.render(routed, result, out / "screenshots")
    print("done. outputs in", out)


if __name__ == "__main__":
    main()
