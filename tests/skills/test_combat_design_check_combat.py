"""Tests for skills/combat-design/scripts/check_combat.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/combat-design"
SCRIPT = SKILL / "scripts/check_combat.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_templates_pass():
    assets = SKILL / "assets"
    code, out = run("--combatants", assets / "combatants.csv", "--attacks",
                    assets / "attacks.csv", "--encounters", assets / "encounter-table.csv",
                    "--json")
    assert code == 0, out
    ttk = {r["enemy"]: r for r in json.loads(out)["data"]["ttk"]}
    assert ttk["enemy_light"]["hits_to_kill"] == 3


def test_unreadable_attacks_and_kill_targets(tmp_path):
    combatants = write(tmp_path, "c.csv", "name,hp,role,threat,target_hits\n"
                       "player,100,player,0,\nwolf,40,fodder,1,1-2\n")
    attacks = write(tmp_path, "a.csv",
                    "actor,attack,kind,windup_ms,active_ms,recovery_ms,damage,telegraph\n"
                    "player,light,attack,200,50,200,10,anim\n"
                    "player,slow,attack,400,50,400,10,anim\n"
                    "player,roll,defend,100,200,100,0,anim\n"
                    "wolf,bite,attack,150,50,300,30,anim\n"
                    "wolf,lunge,attack,600,50,300,5,\n")
    encounters = write(tmp_path, "e.csv", "encounter,order,enemies,max_attackers,intensity\n"
                       "den,1,wolf*5,,3\n")
    code, out = run("--combatants", combatants, "--attacks", attacks, "--encounters",
                    encounters, "--json")
    envelope = json.loads(out)
    problems = "\n".join(envelope["data"]["problems"])
    warnings = "\n".join(envelope["warnings"])
    assert code == 1
    assert "wolf.bite: windup 150 ms is not longer" in problems
    assert "under the readable floor 417" in problems
    assert "heavy attack telegraphed by one channel" in problems
    assert "wolf.lunge: no telegraph channel" in problems
    assert "dies in 4 hits" in problems
    assert "'slow' commits longer" in warnings
    assert "no max_attackers" in warnings


def test_bad_input(tmp_path):
    combatants = write(tmp_path, "c.csv", "name,hp\nwolf,10\n")
    attacks = write(tmp_path, "a.csv", "actor,attack,windup_ms,damage\nwolf,bite,500,3\n")
    assert run("--combatants", combatants, "--attacks", attacks)[0] == 2
