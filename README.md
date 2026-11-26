# Referral leakage tracker

At Precision Cardiology I built referral follow-up automation that cut missed follow-ups about 30%. This is what I'd build on your stack.

A small, runnable demo of referral intake: fax and portal documents are extracted into structured fields, matched against a visit schedule, flagged when no visit is booked within 7 days, checked for eligibility, and routed with a drafted follow-up task. Everything under `data/` is synthetic. There is no real patient data, no PHI, no IRB data, and no Garza research data.

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_demo.py
python -m unittest tests/test_pipeline.py
streamlit run app.py
```

`run_demo.py` writes JSON, CSV, an eval table, and PNG screenshots to `outputs/`. The extractor is rule-based by default so the demo does not need an API key. `python extract.py --llm` will try a model only if `OPENAI_API_KEY` is already in the environment.

Demo as-of date is fixed at 2026-11-25 so leakage results are reproducible.

## What it does

1. **Intake** — 5 fax-style PDFs and 5 portal text files in `data/referrals/`.
2. **Extraction** — `extract.py` fills patient name, DOB, referring provider, specialty, urgency, reason, date received, payer, and member ID.
3. **Match** — `match.py` joins referrals to `data/visits.csv` and flags anything older than 7 days with no visit.
4. **Eligibility and routing** — `route.py` uses `data/payers.csv` (synthetic) to hold ineligible plans, require prior auth where listed, and send the rest to urgent, leakage, watch, or scheduled queues.
5. **Eval** — `eval.py` scores extraction against `data/labels.json`.

## Extraction eval

The numbers below are produced by `python run_demo.py`. Two documents are intentionally messy (an OCR-like name typo and a missing DOB), so recall is not perfect.

Eval on 10 synthetic referrals (rule-based extractor).
Micro precision: 0.989  |  Micro recall: 0.978

| Field | Precision | Recall | TP | FP | FN |
|---|---:|---:|---:|---:|---:|
| patient_name | 0.900 | 0.900 | 9 | 1 | 1 |
| dob | 1.000 | 0.900 | 9 | 0 | 1 |
| referring_provider | 1.000 | 1.000 | 10 | 0 | 0 |
| specialty | 1.000 | 1.000 | 10 | 0 | 0 |
| urgency | 1.000 | 1.000 | 10 | 0 | 0 |
| reason | 1.000 | 1.000 | 10 | 0 | 0 |
| date_received | 1.000 | 1.000 | 10 | 0 | 0 |
| payer | 1.000 | 1.000 | 10 | 0 | 0 |
| member_id | 1.000 | 1.000 | 10 | 0 | 0 |

Known misses (intentional messy docs):
- REF-004 patient_name: gold='Alex Rivera' pred='Alex R1vera'
- REF-008 dob: gold='1973-08-21' pred=None

See `outputs/eval.md` and `outputs/screenshots/eval.png` after you run the pipeline.

## Screenshots

After `python run_demo.py`:

- `outputs/screenshots/queue.png` — leakage and eligibility queue
- `outputs/screenshots/tasks.png` — drafted follow-up tasks
- `outputs/screenshots/eval.png` — per-field precision and recall

A 90-second walkthrough is in [DEMO_SCRIPT.md](DEMO_SCRIPT.md).

## Data

All names, dates of birth, member IDs, clinics, and payers were invented for this demo. Files are marked `SYNTHETIC DEMO DATA`. Do not mix in real records.
