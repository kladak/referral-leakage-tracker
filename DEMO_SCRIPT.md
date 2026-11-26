# 90-second demo script

Spoken, not read word-for-word. All data on screen is synthetic.

**0:00–0:15 — The problem**
When a clinic sends a referral, a lot of them never get a visit on the books. People wait, then they drop off. I saw this at Precision Cardiology and built referral follow-up automation that cut missed follow-ups about 30%. This demo is the same workflow, written as a small, inspectable pipeline.

**0:15–0:35 — Intake and extraction**
(Show a fax PDF and a portal text file, then `outputs/extractions.json` or the Streamlit upload box.)
Referrals arrive as faxes and portal messages. The extractor pulls patient name, DOB, referring provider, specialty, urgency, reason, date received, and payer. It runs with no API key. Two of the ten docs are intentionally messy, so the eval is honest.

**0:35–0:60 — Leakage and eligibility**
(Show `outputs/screenshots/queue.png` or the Streamlit queue.)
Each referral is matched to a visit schedule. If it is more than seven days old with no visit, it is flagged as leaked and a follow-up task is drafted. Then a synthetic eligibility step checks whether the payer is active and in network, and whether the specialty needs prior auth. Cases land on scheduled, watch, leakage follow-up, urgent, prior-auth, or eligibility hold.

**1:00–1:20 — Eval**
(Show `outputs/screenshots/eval.png` or `outputs/eval.md`.)
Precision and recall are measured against labeled fields on all ten docs. The misses you see are the messy name and the missing DOB. I would use the same eval habit on a real Tennr deployment, just with a clinic's own QA set.

**1:20–1:30 — Close**
That is the loop I would run with your customers: intake, structure, eligibility and routing, then close the leaked ones. Happy to walk through the repo or adapt it to a live Tennr workflow.
