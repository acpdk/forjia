"""scripts/github-settings.sh against a fake `gh` that records every call."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="needs a POSIX shell")

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "github-settings.sh"
REPO = "repos/example/lantern-keeper"
FAKE_GH = """#!/bin/sh
body=
case "$*" in *"--input -"*) body=$(cat | tr '\\n' ' ');; esac
printf '%s\\t%s\\n' "$*" "$body" >> "$GH_CALLS"
case "$*" in *"--jq"*) printf '%s' "$GH_RULESET_ID";; esac
for part in $GH_FAIL; do
    case "$*" in *$part*) exit 1;; esac
done
exit 0
"""


def apply_settings(tmp_path, ruleset_id="", fail=""):
    """Run the script; return [(method, path, arguments, JSON body or None)]."""
    fake = tmp_path / "gh"
    fake.write_text(FAKE_GH, encoding="utf-8")
    fake.chmod(0o755)
    calls = tmp_path / "calls"
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
           "GH_CALLS": str(calls), "GH_RULESET_ID": ruleset_id, "GH_FAIL": fail,
           "FORJIA_GITHUB_REPO": REPO.removeprefix("repos/")}
    done = subprocess.run(["sh", str(SCRIPT)], env=env, check=False, capture_output=True,
                          text=True)
    assert done.returncode == 0, done.stderr
    result = []
    for line in calls.read_text(encoding="utf-8").splitlines():
        args, body = line.split("\t")
        assert "[]=" not in args and "][" not in args  # gh 2.4 cannot parse these
        words = args.split()
        if words[1] == "-X":
            result.append((words[2], words[3].removeprefix(REPO), args,
                           json.loads(body) if body else None))
    return result


def test_settings_sent_to_github(tmp_path):
    calls = apply_settings(tmp_path)
    bodies = {path: body for _, path, _, body in calls if body}
    sent = {(method, path): args for method, path, args, body in calls if not body}

    assert "web_commit_signoff_required=true" in sent["PATCH", ""]
    approval = sent["PUT", "/actions/permissions/fork-pr-contributor-approval"]
    assert "approval_policy=all_external_contributors" in approval
    assert "gamedev" in bodies["/topics"]["names"]
    assert bodies[""]["security_and_analysis"] == {
        "secret_scanning": {"status": "enabled"},
        "secret_scanning_push_protection": {"status": "enabled"}}
    codeql = bodies["/code-scanning/default-setup"]
    assert codeql["state"] == "configured"
    assert set(codeql["languages"]) == {"python", "javascript-typescript", "actions"}

    ruleset = bodies["/rulesets"]
    assert ruleset["enforcement"] == "active" and ruleset["bypass_actors"] == []
    rules = {rule["type"]: rule.get("parameters") for rule in ruleset["rules"]}
    checks = rules["required_status_checks"]["required_status_checks"]
    assert [check["context"] for check in checks] == ["ci-fast", "ci-full"]


def test_second_run_updates_labels_and_ruleset(tmp_path):
    calls = [(method, path) for method, path, _, _ in
             apply_settings(tmp_path, ruleset_id="7", fail="POST?repos/*/labels")]
    assert ("PATCH", "/labels/dependencies") in calls
    assert ("PUT", "/rulesets/7") in calls
    assert ("POST", "/rulesets") not in calls


def test_private_repository_still_gets_labels_and_ruleset(tmp_path):
    public_only = "private-vulnerability-reporting default-setup fork-pr-contributor-approval"
    calls = [(method, path) for method, path, _, _ in apply_settings(tmp_path, fail=public_only)]
    assert ("POST", "/labels") in calls
    assert ("POST", "/rulesets") in calls
