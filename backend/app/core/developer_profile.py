"""Loads and resolves the configurable Developer / Architect profile."""

from __future__ import annotations

import json
from pathlib import Path

from app.models import DeveloperProfile

PROFILE_PATH = Path(__file__).resolve().parents[2] / "developer_profile.json"


def get_developer_profile(override: DeveloperProfile | None = None) -> DeveloperProfile:
    """Return an explicit override profile or load from developer_profile.json."""
    if override is not None:
        return override
    if PROFILE_PATH.exists():
        try:
            data = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
            return DeveloperProfile(**data)
        except Exception:
            pass
    return DeveloperProfile()
