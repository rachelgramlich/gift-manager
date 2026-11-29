"""Streamlit Community Cloud installs from requirements.txt, local dev and CI from pyproject.toml.

Keep the two runtime dependency lists in step so a deploy never misses a package.
"""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _normalize(requirement: str) -> str:
    return re.sub(r"\s+", "", requirement).lower()


def test_requirements_txt_matches_pyproject_dependencies() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())
    declared = {_normalize(dep) for dep in pyproject["project"]["dependencies"]}

    lines = (ROOT / "requirements.txt").read_text().splitlines()
    pinned = {
        _normalize(line)
        for line in (raw.split("#", 1)[0].strip() for raw in lines)
        if line and line != "." and not line.startswith("-")
    }

    assert pinned == declared
