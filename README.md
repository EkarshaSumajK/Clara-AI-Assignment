# Zen Automation Pipeline

Zero-cost automation for converting customer call transcripts into AI voice agent configurations. Simulates the Clara Answers onboarding flow.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         ZEN AUTOMATION PIPELINE                          │
├─────────────────────────────────────────────────────────────────────────┤
│  PIPELINE A: Demo Call → Agent v1                                        │
│  ┌──────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌──────────┐ │
│  │ Trigger  │→│ Ingest     │→│ Extract    │→│ Generate   │→│ Store    │ │
│  │          │→│ Transcript │→│ Memo JSON  │→│ Prompt/Spec│→│ v1       │ │
│  └──────────┘ └────────────┘ └────────────┘ └────────────┘ └──────────┘ │
├─────────────────────────────────────────────────────────────────────────┤
│  PIPELINE B: Onboarding → Agent v2                                        │
│  ┌──────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌──────────┐ │
│  │ Trigger  │→│ Load v1    │→│ Apply      │→│ Generate   │→│ Store    │ │
│  │          │→│ Memo       │→│ Patch      │→│ Diff/v2    │→│ v2       │ │
│  └──────────┘ └────────────┘ └────────────┘ └────────────┘ └──────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
```

## Stack (Zero-Cost)

- **n8n** (Docker): Orchestration
- **Python 3**: Extraction, transformation, prompt generation
- **Local JSON**: Storage (GitHub-friendly)
- **Optional**: Whisper (local) for transcription

## Folder Structure

```
zen/
├── workflows/              # n8n workflow definitions
│   ├── pipeline_a_demo_to_v1.json
│   └── pipeline_b_onboarding_to_v2.json
├── scripts/               # Python scripts
│   ├── extract_account_data.py
│   ├── generate_agent_prompt.py
│   ├── generate_agent_spec.py
│   ├── apply_onboarding_patch.py
│   ├── generate_diff.py
│   ├── run_batch.py
│   └── config.py
├── schemas/               # JSON schemas
│   ├── account_memo.json
│   ├── retell_agent_spec.json
│   └── changes.json
├── dataset/
│   ├── demo_calls/        # Demo call transcripts
│   └── onboarding_calls/  # Onboarding transcripts
├── outputs/
│   ├── accounts/
│   │   └── {account_id}/
│   │       ├── v1/
│   │       │   ├── memo.json
│   │       │   ├── agent_spec.json
│   │       │   └── prompt.txt
│   │       └── v2/
│   │           ├── memo.json
│   │           ├── agent_spec.json
│   │           ├── prompt.txt
│   │           └── changes.json
│   └── task_tracker.json
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Quick Start (Python Only)

Run without n8n for testing and reproducibility:

```bash
# Install dependencies
cd zen
pip install -r scripts/requirements.txt

# Run Pipeline A (demo transcripts → v1)
python scripts/run_batch.py a

# Run Pipeline B (onboarding transcripts → v2)
python scripts/run_batch.py b

# Run both
python scripts/run_batch.py all
```

## Run with n8n (Docker)

The n8n workflows use **Code nodes only** (no Execute Command, no Python in container). They load `scripts/extract.js` from the mounted workspace.

### 1. Start n8n

```bash
docker compose up -d
```

### 2. Import Workflows

1. Open n8n at http://localhost:5678
2. **Workflows** → **Import** → Select `workflows/pipeline_a_demo_to_v1.json`
3. **Import** → Select `workflows/pipeline_b_onboarding_to_v2.json`

### 3. Execute

- Click **Execute Workflow** on Pipeline A to process all demo transcripts
- Click **Execute Workflow** on Pipeline B to process all onboarding transcripts

### 4. Environment

The project is mounted at `/workspace`. `ZEN_PROJECT_ROOT` defaults to `/workspace` in docker-compose.

## Account Mapping

Transcripts are mapped to accounts by filename:

| Demo | Onboarding | account_id |
|------|------------|------------|
| `demo_acme_plumbing.txt` | `onboarding_acme_plumbing.txt` | `acme_plumbing` |
| `demo_summit_hvac.txt` | `onboarding_summit_hvac.txt` | `summit_hvac` |
| etc. | etc. | etc. |

**Rule**: `demo_{id}.txt` and `onboarding_{id}.txt` share the same `account_id`.

## Python Scripts

| Script | Purpose |
|--------|---------|
| `extract_account_data.py` | Extract structured memo from transcript |
| `generate_agent_prompt.py` | Build system prompt from memo |
| `generate_agent_spec.py` | Build Retell agent spec JSON |
| `apply_onboarding_patch.py` | Merge onboarding data into v1 memo |
| `generate_diff.py` | Produce changelog (v1 → v2) |
| `run_batch.py` | Batch process full dataset |

## Output Schemas

### Account Memo

- `account_id`, `company_name`, `business_hours`, `office_address`
- `services_supported`, `emergency_definition`
- `emergency_routing_rules`, `non_emergency_routing_rules`, `call_transfer_rules`
- `integration_constraints`, `after_hours_flow_summary`, `office_hours_flow_summary`
- `questions_or_unknowns`, `notes`

### Retell Agent Spec

- `agent_name`, `voice_style`, `system_prompt`, `variables`
- `call_transfer_protocol`, `transfer_fail_protocol`, `version`

### Changelog (changes.json)

```json
{
  "field": "business_hours",
  "old_value": null,
  "new_value": "Mon-Fri 8am-5pm CST",
  "source": "onboarding_call"
}
```

## Idempotency

- Re-running Pipeline A overwrites v1 outputs for each account
- Re-running Pipeline B overwrites v2 outputs
- Task tracker records completion timestamps

## Error Handling

- Missing v1 memo: Pipeline B skips the account and logs a warning
- Parse errors: Scripts log to stderr and exit non-zero
- n8n: `saveDataErrorExecution: all` saves failed executions for debugging

## License

MIT
