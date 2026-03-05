#!/usr/bin/env python3
"""
Generate Retell Agent Spec JSON from memo and prompt.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from config import ensure_dirs


def build_spec(memo: dict, prompt: str, version: str = "v1") -> dict:
    """Build Retell agent spec from memo and prompt."""
    account_id = memo.get("account_id", "unknown")
    company = memo.get("company_name") or "Company"

    variables = {
        "company_name": company,
        "business_hours": memo.get("business_hours") or "",
        "office_address": memo.get("office_address") or "",
        "emergency_definition": memo.get("emergency_definition") or "",
    }

    return {
        "agent_name": f"{company} AI Receptionist",
        "voice_style": {
            "tone": "professional",
            "pace": "moderate",
            "personality": "helpful, calm, efficient",
        },
        "system_prompt": prompt,
        "variables": variables,
        "call_transfer_protocol": "Attempt transfer to appropriate department. If unavailable, take message and assure callback.",
        "transfer_fail_protocol": "Apologize, confirm you have their information, and assure follow-up during business hours.",
        "version": version,
        "account_id": account_id,
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def main():
    """CLI: memo_path prompt_path [version] -> stdout"""
    ensure_dirs()
    if len(sys.argv) < 3:
        print("Usage: generate_agent_spec.py <memo_path> <prompt_path> [version]", file=sys.stderr)
        sys.exit(1)
    memo_path = sys.argv[1]
    prompt_path = sys.argv[2]
    version = sys.argv[3] if len(sys.argv) > 3 else "v1"

    with open(memo_path, "r", encoding="utf-8") as f:
        memo = json.load(f)
    with open(prompt_path, "r", encoding="utf-8") as f:
        prompt = f.read()

    spec = build_spec(memo, prompt, version)
    print(json.dumps(spec, indent=2))


if __name__ == "__main__":
    main()
