"""Step 3e: the code version of a saved file. Shared by every sphere (like src.fpl.accepted). Standard library only.

The code version is the commit of the job's checkout (git rev-parse HEAD). Not GITHUB_SHA: the projection job checks
out the newest main, and GITHUB_SHA is the commit when the event started. With the code and the data of that commit,
the file can be made again (CLAUDE.md, "Three spheres", rule 3).
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UNKNOWN = "unknown"
SHA = re.compile(r"^[0-9a-f]{40}$")


def code_version(repo_dir: Path = ROOT) -> str:
    """The commit of the checkout that holds the code, or "unknown" (no git, or not a git checkout)."""
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_dir, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return UNKNOWN
    sha = out.stdout.strip()
    return sha if out.returncode == 0 and SHA.match(sha) else UNKNOWN
