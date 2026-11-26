#!/usr/bin/env python3
"""Extract referral fields from synthetic fax PDFs and portal text.

Default path is a deterministic rule-based parser so the demo runs with no API key.
If OPENAI_API_KEY is set and --llm is passed, the script will try a model first
and fall back to rules on any failure. No keys are read from files.
"""
from __future__ import annotations

import argparse, json, os, re, sys
from pathlib import Path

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

ROOT = Path(__file__).resolve().parent
REF_DIR = ROOT / "data" / "referrals"


def pdf_text(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def load_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return pdf_text(path)
    return path.read_text(encoding="utf-8", errors="replace")


def _find(pattern: str, text: str, flags=re.I) -> str | None:
    m = re.search(pattern, text, flags)
    if not m:
        return None
    val = m.group(1).strip()
    val = re.sub(r"\s+", " ", val)
    return val or None


def rule_extract(text: str, source_file: str) -> dict:
    # Pull the referral id from the filename or the document body.
    rid = _find(r"(REF-\d{3})", Path(source_file).name) or _find(r"Referral ID:\s*(REF-\d{3})", text)
    name = _find(r"Patient Name:\s*(.+)", text)
    dob = _find(r"DOB:\s*(\d{4}-\d{2}-\d{2})", text)
    if not dob:
        # treat "[illegible]" / missing as not extracted
        dob = None
    provider = _find(r"Referring Provider:\s*(.+)", text)
    specialty = _find(r"Specialty requested:\s*(.+)", text)
    urgency = _find(r"Urgency:\s*([A-Za-z]+)", text)
    if urgency:
        urgency = urgency.lower()
    reason = _find(r"Reason for referral:\s*(.+)", text)
    received = _find(r"Date received:\s*(\d{4}-\d{2}-\d{2})", text)
    payer = _find(r"Payer:\s*(.+)", text)
    member = _find(r"Member ID:\s*([A-Z]{2}-\d+)", text)
    return {
        "referral_id": rid,
        "source_file": str(source_file),
        "patient_name": name,
        "dob": dob,
        "referring_provider": provider,
        "specialty": specialty,
        "urgency": urgency,
        "reason": reason,
        "date_received": received,
        "payer": payer,
        "member_id": member,
        "extractor": "rules",
    }


def llm_extract(text: str, source_file: str) -> dict | None:
    """Optional path. Returns None if no key, no SDK, or the call fails."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        import urllib.request

        payload = {
            "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Extract referral fields from this SYNTHETIC document. "
                        "Return JSON with keys: referral_id, patient_name, dob, referring_provider, "
                        "specialty, urgency, reason, date_received, payer, member_id. "
                        "Use YYYY-MM-DD for dates. urgency should be 'urgent' or 'routine'. "
                        "If a field is missing, use null. This is synthetic demo data, not real PHI."
                    ),
                },
                {"role": "user", "content": text[:6000]},
            ],
        }
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode())
        content = body["choices"][0]["message"]["content"]
        data = json.loads(content)
        out = rule_extract(text, source_file)
        for k in FIELDS + ["referral_id"]:
            if data.get(k):
                out[k] = data[k]
        out["extractor"] = "llm+rules"
        return out
    except Exception as exc:
        print(f"LLM extract failed, using rules: {type(exc).__name__}", file=sys.stderr)
        return None


def extract_file(path: Path, use_llm: bool = False) -> dict:
    text = load_text(path)
    if use_llm:
        got = llm_extract(text, str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path))
        if got:
            return got
    rel = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)
    return rule_extract(text, rel)


def extract_all(use_llm: bool = False) -> list[dict]:
    files = sorted(REF_DIR.glob("fax_*.pdf")) + sorted(REF_DIR.glob("text_*.txt"))
    rows = [extract_file(p, use_llm=use_llm) for p in files]
    rows.sort(key=lambda r: r.get("referral_id") or "")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", action="store_true", help="try LLM extraction if OPENAI_API_KEY is set")
    ap.add_argument("--out", default=str(ROOT / "outputs" / "extractions.json"))
    args = ap.parse_args()
    rows = extract_all(use_llm=args.llm)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    print(f"extracted {len(rows)} referrals -> {args.out}")
    for r in rows:
        print(f"  {r.get('referral_id')}: {r.get('patient_name')} / {r.get('specialty')} / {r.get('urgency')} [{r.get('extractor')}]")


if __name__ == "__main__":
    main()
