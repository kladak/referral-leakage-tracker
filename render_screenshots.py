#!/usr/bin/env python3
"""Render PNG screenshots from pipeline outputs (no browser required)."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.table import Table


def _table_fig(headers, rows, title, path, col_widths=None):
    n_cols = len(headers)
    n_rows = len(rows)
    fig_w = 13
    fig_h = 1.2 + 0.38 * (n_rows + 2)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.axis("off")
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=12, color="#1b365d")
    fig.text(0.01, 0.02, "SYNTHETIC DEMO DATA — invented names, not real patients", fontsize=8, color="#9b1c1c")
    table = ax.table(
        cellText=rows,
        colLabels=headers,
        loc="center",
        cellLoc="left",
        colWidths=col_widths or [1 / n_cols] * n_cols,
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1, 1.4)
    for (r, c), cell in table.get_celld().items():
        if r == 0:
            cell.set_facecolor("#1b365d")
            cell.set_text_props(color="white", fontweight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#f4f6f9")
        cell.set_edgecolor("#d0d5dd")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=140, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", path)


def render(routed, eval_result, outdir: Path):
    outdir = Path(outdir)
    headers = ["ID", "Patient", "Specialty", "Urgency", "Age", "Visit", "Eligibility", "Queue"]
    rows = []
    for r in routed:
        rows.append([
            r.get("referral_id") or "",
            r.get("patient_name") or "",
            r.get("specialty") or "",
            r.get("urgency") or "",
            str(r.get("age_days") if r.get("age_days") is not None else ""),
            r.get("visit_date") or "—",
            r.get("eligibility_status") or "",
            r.get("route_queue") or "",
        ])
    _table_fig(
        headers, rows,
        "Referral leakage and eligibility queue  (as of 2026-11-25, 7-day window)",
        outdir / "queue.png",
        col_widths=[0.08, 0.14, 0.16, 0.09, 0.06, 0.12, 0.16, 0.19],
    )
    task_rows = []
    for r in routed:
        if r.get("followup_task"):
            task = r["followup_task"]
            if len(task) > 110:
                task = task[:107] + "..."
            task_rows.append([r["referral_id"], r.get("route_queue") or "", task])
    _table_fig(
        ["ID", "Queue", "Drafted follow-up task"],
        task_rows,
        "Drafted follow-up tasks for unscheduled / at-risk referrals",
        outdir / "tasks.png",
        col_widths=[0.1, 0.2, 0.7],
    )
    ev_rows = [
        [r["field"], f"{r['precision']:.3f}", f"{r['recall']:.3f}", str(r["tp"]), str(r["fp"]), str(r["fn"])]
        for r in eval_result["per_field"]
    ]
    ev_rows.append([
        "MICRO",
        f"{eval_result['micro_precision']:.3f}",
        f"{eval_result['micro_recall']:.3f}",
        "", "", "",
    ])
    _table_fig(
        ["Field", "Precision", "Recall", "TP", "FP", "FN"],
        ev_rows,
        f"Extraction eval on {eval_result['n_docs']} synthetic referrals  "
        f"(micro P={eval_result['micro_precision']:.3f}, R={eval_result['micro_recall']:.3f})",
        outdir / "eval.png",
        col_widths=[0.28, 0.16, 0.16, 0.13, 0.13, 0.14],
    )


if __name__ == "__main__":
    import json
    root = Path(__file__).resolve().parent
    routed = json.loads((root / "outputs" / "routed.json").read_text())
    ev = json.loads((root / "outputs" / "eval.json").read_text())
    render(routed, ev, root / "outputs" / "screenshots")
