#!/usr/bin/env python3
"""
Apply onboarding transcript/form data to existing v1 memo.
Creates v2 memo with merged data.
Conflict resolution: onboarding data overrides v1 when both exist.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from extract_account_data import extract_account_data, normalize_transcript
from config import OUTPUTS_DIR


def _is_valid_scalar(key: str, val: str | None) -> bool:
    """Reject clearly wrong extractions (e.g. captured Q&A dialogue)."""
    if not val or not isinstance(val, str) or len(val) > 200:
        return False
    # Company name shouldn't contain time/numbers
    if key == "company_name" and any(x in val.lower() for x in ["8am", "pm", "client:", "cs:"]):
        return False
    # Scalar fields shouldn't look like dialogue
    if "Client:" in val or "CS:" in val or val.count(" ") > 30:
        return False
    return True


def _is_valid_list_item(item: str) -> bool:
    """Reject list items that are clearly wrong."""
    if not item or len(item) > 150:
        return False
    if "Client:" in item or "CS:" in item:
        return False
    return True


def deep_merge(base: dict, patch: dict, path: str = "") -> dict:
    """
    Merge patch into base. Patch values override base when valid.
    Rejects noisy extractions (e.g. Q&A dialogue captured as field value).
    """
    result = base.copy()
    for key, pval in patch.items():
        if key in ("account_id", "version", "extracted_at", "source"):
            result[key] = pval
            continue
        if key not in result:
            result[key] = pval
        elif isinstance(pval, dict) and isinstance(result[key], dict):
            result[key] = deep_merge(result[key], pval, f"{path}.{key}")
        elif isinstance(pval, list):
            filtered = [x for x in pval if _is_valid_list_item(str(x))] if pval else []
            result[key] = filtered if filtered else result.get(key, [])
        elif pval is not None and pval != "" and _is_valid_scalar(key, str(pval)):
            result[key] = pval
    return result


def apply_onboarding_patch(
    v1_memo_path: str | Path,
    onboarding_transcript: str,
    account_id: str,
    source: str = "onboarding_call",
) -> dict:
    """
    Load v1 memo, extract from onboarding, merge, return v2 memo.
    """
    with open(v1_memo_path, "r", encoding="utf-8") as f:
        v1 = json.load(f)

    extracted = extract_account_data(onboarding_transcript, account_id, source)
    extracted["version"] = "v2"
    extracted["source"] = source
    extracted["extracted_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    # Merge: onboarding fills gaps and overrides where it has data
    v2 = deep_merge(v1, extracted)
    v2["version"] = "v2"
    v2["account_id"] = account_id
    v2["extracted_at"] = extracted["extracted_at"]
    v2["source"] = source

    # Combine questions_or_unknowns, dedupe
    v1_unknowns = set(v1.get("questions_or_unknowns") or [])
    v2_unknowns = set(extracted.get("questions_or_unknowns") or [])
    # Remove from unknowns if we now have data
    for k in ["company_name", "business_hours", "emergency_definition", "office_address"]:
        if v2.get(k):
            v2_unknowns.discard(k)
    v2["questions_or_unknowns"] = list(v1_unknowns | v2_unknowns)

    return v2


def main():
    """CLI: v1_memo_path onboarding_transcript_path account_id [source]"""
    if len(sys.argv) < 4:
        print(
            "Usage: apply_onboarding_patch.py <v1_memo_path> <onboarding_path> <account_id> [source]",
            file=sys.stderr,
        )
        sys.exit(1)
    v1_path = sys.argv[1]
    onboarding_path = sys.argv[2]
    account_id = sys.argv[3]
    source = sys.argv[4] if len(sys.argv) > 4 else "onboarding_call"

    with open(onboarding_path, "r", encoding="utf-8") as f:
        transcript = f.read()

    v2 = apply_onboarding_patch(v1_path, transcript, account_id, source)
    print(json.dumps(v2, indent=2))


if __name__ == "__main__":
    main()
