#!/usr/bin/env python3
"""
Batch processor: runs Pipeline A and B on the full dataset.
Can run without n8n for testing and reproducibility.
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from config import (
    DEMO_CALLS_DIR,
    ONBOARDING_CALLS_DIR,
    OUTPUTS_DIR,
    TASK_TRACKER_PATH,
    ensure_dirs,
)


def get_account_id(filename: str, prefix: str) -> str:
    """Extract account_id from filename: demo_foo.txt -> foo, onboarding_foo.txt -> foo."""
    name = filename.replace(prefix, "").replace(".txt", "").replace(".", "_")
    return name or "account_1"


def run_pipeline_a():
    """Process all demo transcripts -> v1."""
    ensure_dirs()
    if not DEMO_CALLS_DIR.exists():
        print(f"Dataset dir not found: {DEMO_CALLS_DIR}")
        return []
    files = sorted(DEMO_CALLS_DIR.glob("*.txt"))
    if not files:
        print("No demo transcripts found.")
        return []
    results = []
    for f in files:
        account_id = get_account_id(f.name, "demo_")
        out_dir = OUTPUTS_DIR / account_id / "v1"
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            r = subprocess.run(
                ["python3", "scripts/extract_account_data.py", account_id, str(f), "demo_call"],
                cwd=Path(__file__).parent.parent,
                capture_output=True,
                text=True,
            )
            if r.returncode != 0:
                print(f"  [ERROR] {account_id}: {r.stderr[:200]}")
                continue
            memo = json.loads(r.stdout)
            (out_dir / "memo.json").write_text(json.dumps(memo, indent=2), encoding="utf-8")
            r2 = subprocess.run(
                ["python3", "scripts/generate_agent_prompt.py", "-"],
                cwd=Path(__file__).parent.parent,
                input=json.dumps(memo),
                capture_output=True,
                text=True,
            )
            (out_dir / "prompt.txt").write_text(r2.stdout, encoding="utf-8")
            r3 = subprocess.run(
                ["python3", "scripts/generate_agent_spec.py", str(out_dir / "memo.json"), str(out_dir / "prompt.txt"), "v1"],
                cwd=Path(__file__).parent.parent,
                capture_output=True,
                text=True,
            )
            spec = json.loads(r3.stdout) if r3.returncode == 0 else {}
            (out_dir / "agent_spec.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")
            results.append((account_id, "v1", "ok"))
            print(f"  [OK] {account_id} v1")
        except Exception as e:
            print(f"  [ERROR] {account_id}: {e}")
    return results


def run_pipeline_b():
    """Process all onboarding transcripts -> v2."""
    ensure_dirs()
    if not ONBOARDING_CALLS_DIR.exists():
        print(f"Dataset dir not found: {ONBOARDING_CALLS_DIR}")
        return []
    files = sorted(ONBOARDING_CALLS_DIR.glob("*.txt"))
    if not files:
        print("No onboarding transcripts found.")
        return []
    results = []
    for f in files:
        account_id = get_account_id(f.name, "onboarding_")
        v1_memo = OUTPUTS_DIR / account_id / "v1" / "memo.json"
        if not v1_memo.exists():
            print(f"  [SKIP] {account_id}: v1 memo not found. Run Pipeline A first.")
            continue
        out_dir = OUTPUTS_DIR / account_id / "v2"
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            r = subprocess.run(
                ["python3", "scripts/apply_onboarding_patch.py", str(v1_memo), str(f), account_id, "onboarding_call"],
                cwd=Path(__file__).parent.parent,
                capture_output=True,
                text=True,
            )
            if r.returncode != 0:
                print(f"  [ERROR] {account_id}: {r.stderr[:200]}")
                continue
            v2 = json.loads(r.stdout)
            (out_dir / "memo.json").write_text(json.dumps(v2, indent=2), encoding="utf-8")
            r2 = subprocess.run(
                ["python3", "scripts/generate_diff.py", str(v1_memo), str(out_dir / "memo.json"), "onboarding_call"],
                cwd=Path(__file__).parent.parent,
                capture_output=True,
                text=True,
            )
            changes = json.loads(r2.stdout) if r2.returncode == 0 else {"changes": []}
            (out_dir / "changes.json").write_text(json.dumps(changes, indent=2), encoding="utf-8")
            r3 = subprocess.run(
                ["python3", "scripts/generate_agent_prompt.py", "-"],
                cwd=Path(__file__).parent.parent,
                input=json.dumps(v2),
                capture_output=True,
                text=True,
            )
            (out_dir / "prompt.txt").write_text(r3.stdout, encoding="utf-8")
            r4 = subprocess.run(
                ["python3", "scripts/generate_agent_spec.py", str(out_dir / "memo.json"), str(out_dir / "prompt.txt"), "v2"],
                cwd=Path(__file__).parent.parent,
                capture_output=True,
                text=True,
            )
            spec = json.loads(r4.stdout) if r4.returncode == 0 else {}
            (out_dir / "agent_spec.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")
            results.append((account_id, "v2", "ok"))
            print(f"  [OK] {account_id} v2")
        except Exception as e:
            print(f"  [ERROR] {account_id}: {e}")
    return results


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    print("Zen Automation Pipeline - Batch Run")
    print("=" * 40)
    if mode in ("a", "all", "pipeline_a"):
        print("Pipeline A: Demo transcripts -> v1")
        run_pipeline_a()
        print()
    if mode in ("b", "all", "pipeline_b"):
        print("Pipeline B: Onboarding transcripts -> v2")
        run_pipeline_b()
        print()
    print("Done.")


if __name__ == "__main__":
    main()
