"""The judges' files: the screenshot test and the cohesion review."""

from __future__ import annotations

from pathlib import Path

from soul_bible import COHESION_DOMAINS
from soul_files import InputError, read_json, text


def artifact_exists(root: Path, artifact: str) -> bool:
    try:
        return (root / artifact).exists()
    except (OSError, ValueError):
        return False


def screenshot_problems(data, root: Path) -> list[str]:
    if not isinstance(data, dict):
        return ["the file must be a JSON object"]
    found = []
    neighbours = data.get("neighbours")
    if not isinstance(neighbours, list) or len({str(n).lower() for n in neighbours}) < 3:
        found.append("'neighbours' must list at least 3 well-known games of the genre")
    items = data.get("items")
    if not isinstance(items, list) or not items:
        return [*found, "'items' must list every capture, text excerpt and track judged"]
    if not any(isinstance(i, dict) and i.get("kind") == "image" for i in items):
        found.append("judge at least one capture (kind image)")
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            found.append(f"items[{index}] must be an object")
            continue
        name = text(item.get("artifact")) or f"items[{index}]"
        if item.get("kind") not in ("image", "text", "audio"):
            found.append(f"{name}: 'kind' must be image, text or audio")
        if text(item.get("artifact")) and not artifact_exists(root, item["artifact"]):
            found.append(f"{name}: the artifact does not exist")
        if item.get("kind") == "audio":
            if text(item.get("measured")) is None:
                found.append(f"{name}: an agent cannot hear: give what a tool 'measured' (forjia "
                             "audio report, the score's key, tempo and instruments)")
        elif text(item.get("blind_description")) is None:
            found.append(f"{name}: needs the 'blind_description' written before comparing")
        confused = text(item.get("confused_with"))
        verdict = item.get("verdict")
        if verdict not in ("pass", "fail"):
            found.append(f"{name}: 'verdict' must be pass or fail")
        elif verdict == "fail" or confused:
            found.append(f"{name}: could be mistaken for {confused or 'a known game'}; change "
                         "it toward the style bible and judge it again")
    return found


def cohesion_problems(data, rules: dict[str, str], root: Path, levels: list[str]) -> list[str]:
    if not isinstance(data, dict) or not isinstance(data.get("artifacts"), list) \
            or not isinstance(data.get("verdicts"), list):
        return ["the file must be an object with 'artifacts' and 'verdicts' lists"]
    found = []
    artifacts: dict[str, list[str]] = {}
    for index, item in enumerate(data["artifacts"]):
        name = text(item.get("id")) if isinstance(item, dict) else None
        if name is None:
            found.append(f"artifacts[{index}] needs an 'id'")
            continue
        domains = item.get("domains")
        if not isinstance(domains, list) or not domains or \
                any(d not in COHESION_DOMAINS for d in domains):
            found.append(f"{name}: 'domains' must list domains from {', '.join(COHESION_DOMAINS)}")
            domains = []
        files = item.get("files")
        if not isinstance(files, list) or not files:
            found.append(f"{name}: 'files' must list the captures or audio files judged")
        else:
            found += [f"{name}: {f} does not exist" for f in files
                      if not (isinstance(f, str) and artifact_exists(root, f))]
        artifacts[name] = domains
    used = {d for domains in artifacts.values() for d in domains}
    ruled = {rule.rsplit("-", 1)[0] for rule in rules}
    for domain in sorted(ruled - used):
        found.append(f"no artifact judged for the '{domain}' rules of the bible")
    for level in levels:
        if "scenery" not in artifacts.get(level, []):
            found.append(f"level {level}: needs an artifact with id {level} in domain scenery")
    verdicts: dict[tuple[str, str], dict] = {}
    for index, verdict in enumerate(data["verdicts"]):
        if not isinstance(verdict, dict) or verdict.get("rule") not in rules \
                or verdict.get("artifact") not in artifacts:
            found.append(f"verdicts[{index}]: 'artifact' and 'rule' must name an artifact here "
                         "and a rule id of the bible (art-1, music-2, ...)")
            continue
        verdicts[(verdict["artifact"], verdict["rule"])] = verdict
        if not isinstance(verdict.get("fits"), bool) or text(verdict.get("evidence")) is None:
            found.append(f"{verdict['artifact']} {verdict['rule']}: needs 'fits' true or false "
                         "and the 'evidence' seen")
        elif not verdict["fits"]:
            found.append(f"{verdict['artifact']} breaks {verdict['rule']} "
                         f"('{rules[verdict['rule']]}'): {verdict['evidence']}; change it "
                         "toward the rule and judge it again")
    for name, domains in artifacts.items():
        for rule in rules:
            if rule.rsplit("-", 1)[0] in domains and (name, rule) not in verdicts:
                found.append(f"{name}: no verdict for {rule}")
    return found


def level_ids(path: Path) -> list[str]:
    data = read_json(path, "level progression")
    levels = data.get("levels") if isinstance(data, dict) else None
    if not isinstance(levels, list):
        raise InputError(f"{path} needs a 'levels' list")
    return [str(level["id"]) for level in levels if isinstance(level, dict) and level.get("id")]
