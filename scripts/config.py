"""
Zen Automation - Configuration and Paths
"""
from pathlib import Path

# Base paths (relative to project root)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUTS_DIR = PROJECT_ROOT / "outputs" / "accounts"
DATASET_DIR = PROJECT_ROOT / "dataset"
WORKFLOWS_DIR = PROJECT_ROOT / "workflows"

# Dataset paths
DEMO_CALLS_DIR = DATASET_DIR / "demo_calls"
ONBOARDING_CALLS_DIR = DATASET_DIR / "onboarding_calls"

# Task tracker
TASK_TRACKER_PATH = PROJECT_ROOT / "outputs" / "task_tracker.json"


def ensure_dirs():
    """Create required directories if they don't exist."""
    for d in [OUTPUTS_DIR, DEMO_CALLS_DIR, ONBOARDING_CALLS_DIR, WORKFLOWS_DIR]:
        d.mkdir(parents=True, exist_ok=True)
