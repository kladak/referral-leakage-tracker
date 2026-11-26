#!/usr/bin/env python3
"""Per-field precision/recall of extraction against data/labels.json."""
from __future__ import annotations

import argparse, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIELDS = [
    "patient_name",
    "dob",
    "referring_provider",
    "specialty",
    "urgency",
    "reason",
    "date_received",
    "payer",
    "member_id",
]


def norm(field: str, value: str | None) -> str:
    if value is None:
        return ""
    s = str(value).strip().lower()
    s = re.sub(r"\s+", " ", s)
    if field == "urgency":
        s = s.replace("priority:", "").strip()
    if field in {"patient_name", "referring_provider", "payer", "reason", "specialty"}:
        s = s.replace(".", "").replace(",", "")
        s = re.sub(r"\s+", " ", s)
    return s


def pr(tp: int, fp: int, fn: int) -> tuple[float, float]:
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    return prec, rec


def evaluate(pred_rows: list[dict], labels: dict) -> dict:
    by_id = {r.get("referral_id"): r for r in pred_rows}
    field_stats = {f: {"tp": 0, "fp": 0, "fn": 0} for f in FIELDS}
    misses = []
    for rid, gold in labels.items():
        pred = by_id.get(rid) or {}
        for f in FIELDS:
            g = norm(f, gold.get(f))
            p = norm(f, pred.get(f))
            if not g and not p:
                continue
            if g and p and g == p:
                field_stats[f]["tp"] += 1
            elif p and p != g:
                field_stats[f]["fp"] += 1
                if g:
                    field_stats[f]["fn"] += 1
                misses.append({"referral_id": rid, "field": f, "gold": gold.get(f), "pred": pred.get(f)})
            elif g and not p:
                field_stats[f]["fn"] += 1
                misses.append({"referral_id": rid, "field": f, "gold": gold.get(f), "pred": pred.get(f)})
    rows = []
    ttp = tfp = tfn = 0
    for f, s in field_stats.items():
        prec, rec = pr(s["tp"], s["fp"], s["fn"])
        rows.append({"field": f, **s, "precision": round(prec, 3), "recall": round(rec, 3)})
        ttp += s["tp"]; tfp += s["fp"]; tfn += s["fn"]
    micro_p, micro_r = pr(ttp, tfp, tfn)
    return {
        "n_docs": len(labels),
        "micro_precision": round(micro_p, 3),
        "micro_recall": round(micro_r, 3),
        "per_field": rows,
        "misses": misses,
    }


def markdown_table(result: dict) -> str:
    lines = [
        f"Eval on {result['n_docs']} synthetic referrals (rule-based extractor).",
        f"Micro precision: {result['micro_precision']:.3f}  |  Micro recall: {result['micro_recall']:.3f}",
        "",
        "| Field | Precision | Recall | TP | FP | FN |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in result["per_field"]:
        lines.append(
            f"| {r['field']} | {r['precision']:.3f} | {r['recall']:.3f} | {r['tp']} | {r['fp']} | {r['fn']} |"
        )
    if result["misses"]:
        lines.append("")
        lines.append("Known misses (intentional messy docs):")
        for m in result["misses"]:
            lines.append(f"- {m['referral_id']} {m['field']}: gold={m['gold']!r} pred={m['pred']!r}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", default=str(ROOT / "outputs" / "extractions.json"))
    ap.add_argument("--labels", default=str(ROOT / "data" / "labels.json"))
    ap.add_argument("--out", default=str(ROOT / "outputs" / "eval.json"))
    ap.add_argument("--md", default=str(ROOT / "outputs" / "eval.md"))
    args = ap.parse_args()
    pred = json.loads(Path(args.src).read_text())
    labels = json.loads(Path(args.labels).read_text())
    result = evaluate(pred, labels)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    md = markdown_table(result)
    Path(args.md).write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
