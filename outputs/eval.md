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
