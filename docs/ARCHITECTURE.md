# Zen Automation - System Architecture

## Overview

Zen is a zero-cost automation pipeline that converts customer call transcripts into AI voice agent configurations. It mimics the Clara Answers onboarding flow.

## Design Principles

1. **Zero cost**: No paid APIs; only free-tier tools
2. **Reproducible**: Deterministic outputs; idempotent runs
3. **Batch**: Process entire datasets in one run
4. **Modular**: Python scripts are reusable outside n8n

## Data Flow

### Pipeline A: Demo Call → Agent v1

```
Input: demo_{account_id}.txt
  ↓
1. Ingest transcript (file read)
2. Normalize text (whitespace, artifacts)
3. Extract structured data (pattern-based)
4. Generate memo.json
5. Generate prompt.txt
6. Generate agent_spec.json
7. Store in outputs/accounts/{account_id}/v1/
8. Update task_tracker.json
```

### Pipeline B: Onboarding → Agent v2

```
Input: onboarding_{account_id}.txt
  ↓
1. Load v1 memo (must exist)
2. Extract from onboarding transcript
3. Merge: onboarding overrides v1
4. Resolve conflicts (prefer onboarding)
5. Generate v2 memo.json
6. Generate changes.json (diff)
7. Regenerate prompt.txt, agent_spec.json
8. Store in outputs/accounts/{account_id}/v2/
9. Update task_tracker.json
```

## Extraction Strategy

The `extract_account_data.py` script uses **regex-based extraction** (no LLM). Patterns target:

- Company name
- Business hours
- Office address
- Emergency definition
- Services
- Routing rules
- Flow summaries

**Rule**: Never hallucinate. Missing data goes to `questions_or_unknowns`.

## n8n Node Design

| Node Type | Purpose |
|-----------|---------|
| Manual Trigger | Start workflow on demand |
| Code | List files, parse JSON, run Python via execSync |
| Execute Command | Run Python scripts (when Code not sufficient) |
| Read/Write File | (Optional) File I/O |

## Path Conventions

- `ZEN_PROJECT_ROOT`: Project root (default `/workspace` in Docker)
- Demo: `dataset/demo_calls/demo_{id}.txt`
- Onboarding: `dataset/onboarding_calls/onboarding_{id}.txt`
- Outputs: `outputs/accounts/{id}/v1/` and `outputs/accounts/{id}/v2/`

## Optional: Whisper Transcription

For audio input, add a transcription step before extraction:

1. Install Whisper: `pip install openai-whisper`
2. Add node: `whisper /path/to/audio.mp3` → transcript text
3. Pass transcript to pipeline

Whisper runs locally; no API cost.
