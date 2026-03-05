#!/usr/bin/env python3
"""
Generate changelog (changes.json) comparing v1 memo to v2 memo.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def generate_diff(v1_memo: dict, v2_memo: dict, source: str = "onboarding_call") -> dict:
    """
    Compare v1 and v2 memos, return changes structure.
    """
    account_id = v2_memo.get("account_id") or v1_memo.get("account_id", "unknown")
    changes = []

    fields_to_compare = [
        "company_name",
        "business_hours",
        "office_address",
        "emergency_definition",
        "after_hours_flow_summary",
        "office_hours_flow_summary",
    ]

    for field in fields_to_compare:
        old = v1_memo.get(field)
        new = v2_memo.get(field)
        if old != new:
            changes.append(
                {
                    "field": field,
                    "old_value": old,
                    "new_value": new,
                    "source": source,
                }
            )

    # Array fields - compare if different
    for field in [
        "services_supported",
        "emergency_routing_rules",
        "non_emergency_routing_rules",
        "call_transfer_rules",
        "integration_constraints",
        "questions_or_unknowns",
    ]:
        old = v1_memo.get(field) or []
        new = v2_memo.get(field) or []
        if old != new:
            changes.append(
                {
                    "field": field,
                    "old_value": old,
                    "new_value": new,
                    "source": source,
                }
            )

    return {
        "account_id": account_id,
        "source": source,
        "processed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "changes": changes,
    }


def main():
    """CLI: v1_memo_path v2_memo_path|'-' [source] -> stdout. Use '-' to read v2 from stdin."""
    if len(sys.argv) < 3:
        print("Usage: generate_diff.py <v1_memo_path> <v2_memo_path|-> [source]", file=sys.stderr)
        sys.exit(1)
    v1_path = sys.argv[1]
    v2_path = sys.argv[2]
    source = sys.argv[3] if len(sys.argv) > 3 else "onboarding_call"

    with open(v1_path, "r", encoding="utf-8") as f:
        v1 = json.load(f)
    if v2_path == "-":
        v2 = json.load(sys.stdin)
    else:
        with open(v2_path, "r", encoding="utf-8") as f:
            v2 = json.load(f)

    diff = generate_diff(v1, v2, source)
    print(json.dumps(diff, indent=2))


if __name__ == "__main__":
    main()
