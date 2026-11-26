"""Resolve backend data paths independently of the process working directory."""
from __future__ import annotations

import os
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]


def backend_data_path(environment_name: str, default_relative: str) -> str:
    """Return an absolute backend data path.

    Relative overrides are anchored to the backend directory. Legacy values
    beginning with "backend/" are anchored to the repository root.
    """
    configured = os.getenv(environment_name, "").strip()
    if not configured:
        return str((BACKEND_ROOT / default_relative).resolve())

    path = Path(configured).expanduser()
    if path.is_absolute():
        return str(path.resolve())
    if path.parts and path.parts[0].lower() == "backend":
        return str((BACKEND_ROOT.parent / path).resolve())
    return str((BACKEND_ROOT / path).resolve())
