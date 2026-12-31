"""The nightly schedule builds the site once per weekday, whatever hour GitHub starts it."""

import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "tools" / "due.sh"
pytestmark = pytest.mark.skipif(os.name == "nt", reason="the script runs on GitHub's Linux machines")


@pytest.fixture
def repo(tmp_path):
    """A small repository whose last build was on Thursday 31 December."""
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, check=True,
                                    capture_output=True)
    git("init", "-q")
    for message in ("data: daily update 2026-12-31", "Edit the README"):
        git("commit", "-q", "--allow-empty", "-m", message)
    return tmp_path


@pytest.mark.parametrize("now, event, wanted", [
    ("2026-12-31T18", "schedule", "no"),             # an evening run on time, the day is built
    ("2027-01-01T01", "schedule", "yes"),            # the same run started after midnight
    ("2027-01-01T09", "schedule", "yes"),            # a night run that starts late
    ("2027-01-01T22", "schedule", "no"),             # the exchanges are changing session
    ("2027-01-02T03", "schedule", "no"),             # Saturday
    ("2027-01-03T18", "schedule", "no"),             # Sunday evening, on time
    ("2027-01-04T00", "schedule", "yes"),            # Monday
    ("2026-12-31T18", "workflow_dispatch", "yes"),   # started by hand
])
def test_one_build_per_weekday(repo, now, event, wanted):
    out = subprocess.run(["bash", str(SCRIPT), event], cwd=repo, env={**os.environ, "NOW": now}, check=True,
                         capture_output=True, text=True)
    assert out.stdout.strip() == wanted
