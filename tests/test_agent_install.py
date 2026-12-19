"""The install prompt people paste into an agent: one text everywhere, and every command, agent id
and JSON field it names exists."""

import json
import re
import shlex
from pathlib import Path

from forjia.cli import build_parser

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "AGENT-INSTALL.md"
COPIES = [ROOT / "README.md", ROOT / "docs" / "INSTALL.md"]
BLOCK = re.compile(r"<!-- agent-install-prompt:start -->\n(.*?)<!-- agent-install-prompt:end -->",
                   re.S)


def prompt() -> str:
    found = BLOCK.findall(SOURCE.read_text(encoding="utf-8"))
    assert len(found) == 1
    return found[0]


def test_readme_and_install_guide_show_the_same_prompt():
    for path in COPIES:
        assert BLOCK.findall(path.read_text(encoding="utf-8")) == [prompt()], path.name


def test_prompt_names_every_agent_id_the_installer_knows():
    agents = json.loads((ROOT / "src/forjia/install/agents.json").read_text(encoding="utf-8"))
    listed = re.search(r"\(([a-z-]+(?:, [a-z-]+)+),\s+or agents for any other\)",
                       " ".join(prompt().split()))
    assert listed, "the prompt lists the agent ids"
    assert set(listed.group(1).split(", ")) | {"agents"} == set(agents["agents"])


def test_every_forjia_command_in_the_prompt_parses():
    parser = build_parser()
    text = prompt() + SOURCE.read_text(encoding="utf-8")
    commands = set(re.findall(r"`(forjia [^`]+)`", text))
    assert {"forjia doctor", "forjia skills list", "forjia env detect"} <= commands
    for command in commands - {"forjia --version"}:
        args = shlex.split(command.replace("<your id>", "codex"))[1:]
        parser.parse_args(args)


def test_doctor_has_the_fields_the_prompt_reads(forjia):
    _, envelope = forjia("doctor")
    assert {"ok", "summary", "next"} <= set(envelope)
    assert {"mcp_registered", "installed_skill_links", "extras"} <= set(envelope["data"])
