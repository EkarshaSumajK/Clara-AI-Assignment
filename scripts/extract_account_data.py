#!/usr/bin/env python3
"""
Extract structured account data from transcript text.
Uses pattern-based extraction (no paid APIs).
Output: Account Memo JSON
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add scripts to path
sys.path.insert(0, str(Path(__file__).parent))
from config import ensure_dirs


def normalize_transcript(text: str) -> str:
    """Normalize transcript: collapse whitespace, fix common artifacts."""
    if not text or not isinstance(text, str):
        return ""
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\[.*?\]", " ", text)  # Remove [inaudible] etc.
    text = text.strip()
    return text


def extract_field(text: str, patterns: list[tuple[str, str]]) -> str | None:
    """Try patterns in order; return first match or None."""
    for name, pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        if m:
            return m.group(1).strip() if m.lastindex else m.group(0).strip()
    return None


def extract_list(text: str, patterns: list[str]) -> list[str]:
    """Extract list items matching patterns."""
    items = []
    for p in patterns:
        for m in re.finditer(p, text, re.IGNORECASE):
            g = m.group(1) if m.lastindex else m.group(0)
            if g and g.strip() and g.strip() not in items:
                items.append(g.strip())
    return items


def extract_account_data(transcript: str, account_id: str, source: str = "demo_call") -> dict:
    """
    Extract structured memo from transcript.
    Does NOT hallucinate - unknown fields go to questions_or_unknowns.
    """
    text = normalize_transcript(transcript)
    unknowns = []

    # Company name
    company_name = extract_field(
        text,
        [
            ("company", r"we're\s+([A-Za-z0-9\s&'.-]+?)(?:\.|,|\s+We|\s+Our)"),
            ("company", r"(?:we are|this is)\s+([A-Za-z0-9\s&'.-]+?)(?:\.|,)"),
            ("company", r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:Plumbing|HVAC|Medical|Dental|Legal)"),
        ],
    )

    # Business hours (prefer confirmed/updated values like "So Mon-Fri 8am-6pm CST")
    business_hours = extract_field(
        text,
        [
            ("hours", r"(?:Got it\.\s+So\s+|So\s+)(Mon-?Fri\s+[\d\sampm\-–]+(?:CST|EST|PST|MST|Central|Eastern|Pacific|Mountain)?)"),
            ("hours", r"(?:So\s+)?(Mon-?Fri\s+[\d\sampm\-–]+(?:CST|EST|PST|MST|Central|Eastern|Pacific|Mountain)?)"),
            ("hours", r"(?:business\s*)?hours?\s+(?:are\s+)?([^.]{10,80})"),
            ("hours", r"(?:we're\s+actually\s+)?(\d{1,2}am\s+to\s+\d{1,2}pm[^.]{0,30})"),
            ("hours", r"(?:open|available)\s+([^.]{15,80})"),
            ("hours", r"(Mon(?:day)?[-–\s]*Fri(?:day)?[^.]{5,60})"),
        ],
    )

    # Office address
    office_address = extract_field(
        text,
        [
            ("address", r"Client:\s*(\d+\s+[A-Za-z0-9\s,.-]+?)(?:\.|That's|That is|\.\s+We're)"),
            ("address", r"(?:at|address|located at|office at|office is at)\s*[:\s]*(\d+\s+[A-Za-z0-9\s,.-]+(?:Street|St|Ave|Avenue|Blvd|Road|Rd|Plaza|Drive)[^.]{0,60})"),
            ("address", r"(\d+\s+[A-Za-z0-9\s,.-]+(?:Street|St|Ave|Avenue|Blvd|Road|Rd|Plaza|Drive)[^.]{0,60})"),
        ],
    )

    # Emergency definition
    emergency_definition = extract_field(
        text,
        [
            ("emergency", r"(?:for\s+)?emergencies?\s+(?:we\s+)?consider\s+([^.]{15,150})"),
            ("emergency", r"(?:emergency|urgent)\s+(?:means?|is|defined as)\s*[:\s]*([^.]{15,150})"),
            ("emergency", r"define\s+emergency\s+as\s+([^.]{15,120})"),
        ],
    )

    # Services
    services = extract_list(
        text,
        [
            r"(?:we (?:do|offer|provide)|services? include)\s*[:\s]*([^.]{5,200})",
            r"(plumbing|HVAC|electrical|medical|dental|legal|repair|maintenance)",
        ],
    )

    # Routing rules - extract phrases
    emergency_routing = extract_list(
        text,
        [
            r"(?:emergency.*?(?:transfer|route|send|connect)\s+to\s+[^.]{5,80})",
            r"(?:for emergencies?\s*[,\s]+[^.]{10,80})",
        ],
    )
    non_emergency_routing = extract_list(
        text,
        [
            r"(?:non-?emergency|routine).*?(?:transfer|route|schedule)[^.]{5,80}",
            r"(?:during business hours\s+[^.]{10,80})",
        ],
    )
    call_transfer_rules = extract_list(
        text,
        [
            r"(?:transfer|connect)\s+(?:caller|call)\s+(?:to|with)[^.]{5,80}",
            r"(?:if.*?transfer fails?[^.]{5,80})",
        ],
    )

    # Flow summaries
    after_hours = extract_field(
        text,
        [
            ("after", r"(?:after hours?|outside.*?hours?)[^.]{10,150}"),
            ("after", r"(?:when we're closed[^.]{10,100})"),
        ],
    )
    office_hours = extract_field(
        text,
        [
            ("office", r"(?:during (?:business|office) hours[^.]{10,120})"),
            ("office", r"(?:when we're open[^.]{10,100})"),
        ],
    )

    # Integration constraints
    integration_constraints = extract_list(
        text,
        [
            r"(?:cannot|can't|don't)\s+(?:integrate|connect)[^.]{5,80}",
            r"(?:no\s+)?(?:API|integration|CRM)[^.]{5,60}",
        ],
    )

    # Build memo - only include extracted values, else questions_or_unknowns
    memo = {
        "account_id": account_id,
        "version": "v1" if source == "demo_call" else "v2",
        "company_name": company_name,
        "business_hours": business_hours,
        "office_address": office_address,
        "services_supported": services if services else [],
        "emergency_definition": emergency_definition,
        "emergency_routing_rules": emergency_routing,
        "non_emergency_routing_rules": non_emergency_routing,
        "call_transfer_rules": call_transfer_rules,
        "integration_constraints": integration_constraints,
        "after_hours_flow_summary": after_hours,
        "office_hours_flow_summary": office_hours,
        "questions_or_unknowns": unknowns,
        "notes": [],
        "extracted_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source": source,
    }

    # Add unknowns for missing critical fields
    if not company_name:
        unknowns.append("company_name")
    if not business_hours:
        unknowns.append("business_hours")
    if not emergency_definition:
        unknowns.append("emergency_definition")
    memo["questions_or_unknowns"] = list(dict.fromkeys(unknowns))

    return memo


def main():
    """CLI: read transcript from stdin or file, output memo JSON to stdout."""
    ensure_dirs()
    if len(sys.argv) < 3:
        print("Usage: extract_account_data.py <account_id> <transcript_path|-> [source]", file=sys.stderr)
        sys.exit(1)
    account_id = sys.argv[1]
    path = sys.argv[2]
    source = sys.argv[3] if len(sys.argv) > 3 else "demo_call"

    if path == "-":
        text = sys.stdin.read()
    else:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()

    memo = extract_account_data(text, account_id, source)
    print(json.dumps(memo, indent=2))


if __name__ == "__main__":
    main()
