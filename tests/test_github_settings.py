"""scripts/github-settings.sh against a fake `gh` that records every call."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "github-settings.sh"
FAKE_GH = """#!/bin/sh
body=
case "$*" in *"--input -"*) body=$(cat | tr '\\n' ' ');; esac
printf '%s\\t%s\\n' "$*" "$body" >> "$GH_CALLS"
"""


@pytest.mark.skipif(sys.platform == "win32", reason="needs a POSIX shell")
def test_settings_are_sent_as_valid_json_without_array_fields(tmp_path):
    fake = tmp_path / "gh"
    fake.write_text(FAKE_GH, encoding="utf-8")
    fake.chmod(0o755)
    calls = tmp_path / "calls"
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
           "GH_CALLS": str(calls), "FORJIA_GITHUB_REPO": "example/lantern-keeper"}
    subprocess.run(["sh", str(SCRIPT)], env=env, check=True, capture_output=True)

    bodies = {}
    for line in calls.read_text(encoding="utf-8").splitlines():
        args, body = line.split("\t")
        assert "[]=" not in args and "][" not in args  # gh 2.4 cannot parse these
        if body:
            bodies[args.split()[3].removeprefix("repos/example/lantern-keeper")] = json.loads(body)

    assert "gamedev" in bodies["/topics"]["names"]
    assert "security_and_analysis" in bodies[""]
    assert bodies["/code-scanning/default-setup"]["state"] == "configured"
    rules = {rule["type"]: rule.get("parameters") for rule in bodies["/rulesets"]["rules"]}
    checks = rules["required_status_checks"]["required_status_checks"]
    assert [check["context"] for check in checks] == ["ci-fast", "ci-full"]
