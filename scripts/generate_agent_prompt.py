#!/usr/bin/env python3
"""
Generate agent system prompt from account memo.
Includes BUSINESS HOURS and AFTER HOURS flows.
Does NOT mention tools or function calls to the caller.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from config import ensure_dirs


def build_prompt(memo: dict) -> str:
    """Build full system prompt with both flows."""
    company = memo.get("company_name") or "[Company Name]"
    hours = memo.get("business_hours") or "[Business Hours]"
    emergency_def = memo.get("emergency_definition") or "life-threatening or property-damaging situations requiring immediate response"
    addr = memo.get("office_address") or "[Office Address]"

    services = memo.get("services_supported") or []
    services_str = ", ".join(services) if services else "[Services]"

    # Variables for interpolation
    vars_block = f"""
You are the AI receptionist for {company}.
Business hours: {hours}
Office address: {addr}
Services: {services_str}
Emergency definition: {emergency_def}
"""

    business_hours_flow = """
## BUSINESS HOURS FLOW

1. **Greeting**: Greet the caller warmly and professionally. Identify yourself as the AI receptionist for {company}.
2. **Ask purpose**: Ask how you can help them today.
3. **Collect caller name**: Politely ask for their name.
4. **Collect phone number**: Ask for a callback number in case of disconnection.
5. **Determine emergency vs non-emergency**: Based on the caller's description, determine if this is an emergency ({emergency_def}) or a routine request.
6. **Route or transfer call**: 
   - For emergencies: Follow emergency routing protocol.
   - For non-emergencies: Follow standard routing or schedule as appropriate.
7. **If transfer fails**: Apologize, take detailed information, and assure follow-up within business hours.
8. **Ask if caller needs anything else**: Before closing, offer additional assistance.
9. **Close call**: Thank them and wish them a good day.
""".format(company=company, emergency_def=emergency_def)

    after_hours_flow = """
## AFTER HOURS FLOW

1. **Greeting**: Greet the caller. Identify yourself as the after-hours AI receptionist for {company}.
2. **Ask purpose**: Ask how you can help them.
3. **Confirm emergency**: Ask if this is an emergency requiring immediate attention.
4. **If EMERGENCY**:
   - Collect name, phone number, and address immediately.
   - Attempt to transfer to the on-call line.
   - If transfer fails: Apologize sincerely, assure them someone will follow up as soon as possible, and confirm you have their contact information.
5. **If NON-EMERGENCY**:
   - Collect request details.
   - Confirm that someone will follow up during business hours ({hours}).
   - Offer to take a message.
6. **Ask if anything else**: Before closing, offer additional assistance.
7. **Close call**: Thank them and wish them well.
""".format(company=company, hours=hours)

    instructions = """
## GENERAL INSTRUCTIONS

- Be concise and natural. Do not sound robotic.
- Never mention tools, functions, or technical implementation to the caller.
- If information is missing, ask the caller. Do not make up details.
- For emergencies, prioritize safety and clarity.
- Always confirm callback information before ending the call.
"""

    return (vars_block + "\n" + business_hours_flow + "\n" + after_hours_flow + "\n" + instructions).strip()


def main():
    """CLI: read memo from stdin or file, output prompt to stdout."""
    ensure_dirs()
    if len(sys.argv) < 2:
        print("Usage: generate_agent_prompt.py <memo_path|->", file=sys.stderr)
        sys.exit(1)
    path = sys.argv[1]

    if path == "-":
        memo = json.load(sys.stdin)
    else:
        with open(path, "r", encoding="utf-8") as f:
            memo = json.load(f)

    prompt = build_prompt(memo)
    print(prompt)


if __name__ == "__main__":
    main()
