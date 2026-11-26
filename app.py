#!/usr/bin/env python3
"""Streamlit UI for the referral leakage tracker (synthetic data only)."""
from pathlib import Path
import json
import tempfile

import streamlit as st

from extract import extract_file
from match import match_all
from route import route_all

ROOT = Path(__file__).resolve().parent
AS_OF = "2026-11-25"

st.set_page_config(page_title="Referral leakage tracker (synthetic)", layout="wide")
st.title("Referral leakage tracker")
st.caption("SYNTHETIC DEMO DATA — invented names, not real patients. As-of date: 2026-11-25. Leakage window: 7 days.")
st.info(
    "At Precision Cardiology I built referral follow-up automation that cut missed follow-ups about 30%. "
    "This is what I'd build on your stack."
)

routed_path = ROOT / "outputs" / "routed.json"
if not routed_path.exists():
    st.warning("Run `python run_demo.py` once to build the queue, or extract a single file below.")
    rows = []
else:
    rows = json.loads(routed_path.read_text())

st.subheader("Upload a referral (optional)")
uploaded = st.file_uploader("Synthetic PDF or text only", type=["pdf", "txt"])
if uploaded is not None:
    suffix = Path(uploaded.name).suffix or ".txt"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded.getbuffer())
        tmp_path = Path(tmp.name)
    extracted = extract_file(tmp_path, use_llm=False)
    one = route_all(match_all([extracted]))[0]
    st.write("Extracted fields")
    st.json({k: one.get(k) for k in [
        "referral_id", "patient_name", "dob", "referring_provider", "specialty",
        "urgency", "reason", "date_received", "payer", "member_id",
        "match_status", "eligibility_status", "route_queue", "followup_task",
    ]})

st.subheader("Leakage and routing queue")
if rows:
    view = [
        {
            "id": r["referral_id"],
            "patient": r.get("patient_name"),
            "specialty": r.get("specialty"),
            "urgency": r.get("urgency"),
            "received": r.get("date_received"),
            "age_days": r.get("age_days"),
            "visit": r.get("visit_date") or "—",
            "eligibility": r.get("eligibility_status"),
            "queue": r.get("route_queue"),
        }
        for r in rows
    ]
    st.dataframe(view, width="stretch")
    leaks = [r for r in rows if r.get("route_queue") in {"leakage_followup", "urgent_queue", "eligibility_hold", "prior_auth_queue"}]
    st.subheader("Drafted follow-up tasks")
    for r in rows:
        if r.get("followup_task"):
            st.markdown(f"**{r['referral_id']}** → `{r['route_queue']}`  \n{r['followup_task']}  \n_{r.get('eligibility_reason','')}_")

eval_md = ROOT / "outputs" / "eval.md"
if eval_md.exists():
    st.subheader("Extraction eval")
    st.markdown(eval_md.read_text())
