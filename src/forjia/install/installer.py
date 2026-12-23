"""`forjia install` and `forjia uninstall`."""

from __future__ import annotations

from pathlib import Path

from forjia.envelope import BadInput, Envelope, ok
from forjia.flow import agent_hooks
from forjia.install import (
    instructions,
    manifest,
    mcp_register,
    registry,
    role_agents,
    skills_link,
    source,
)
from forjia.skills import engine_groups

SKILL_ACTIONS = ("linked", "copied", "refreshed", "present")


def model_overrides(models: list[str] | None, fast_model: str | None,
                    strong_model: str | None) -> dict[str, dict[str, str]]:
    """Host -> tier -> model from `--model HOST:TIER=ID` and the OpenCode shortcuts."""
    tiers = role_agents.tiers()
    out: dict[str, dict[str, str]] = {}
    for value, names in ((strong_model, ("strongest", "strong")),
                         (fast_model, ("fast", "cheap"))):
        if value is not None:
            for tier in names:
                out.setdefault("opencode", {})[tier] = value
    for item in models or []:
        host, _, rest = item.partition(":")
        tier, _, model_id = rest.partition("=")
        host, tier, model_id = host.strip(), tier.strip(), model_id.strip()
        if not (host and tier and model_id) or tier not in tiers:
            raise BadInput(f"--model {item!r} must be HOST:TIER=MODEL with TIER one of "
                           f"{', '.join(tiers)}, e.g. codex:fast=gpt-6.2-sol")
        out.setdefault(host, {})[tier] = model_id
    for host, given in out.items():
        if host not in role_agents.HOST_OF_FORMAT.values():
            raise BadInput(f"--model names {host!r}, which has no role agents; use one of "
                           f"{', '.join(sorted(set(role_agents.HOST_OF_FORMAT.values())))}")
        bad = [v for v in given.values() if host == "opencode" and "/" not in v.strip("/")]
        if bad:
            flag = "--strong-model" if strong_model in bad else (
                "--fast-model" if fast_model in bad else "--model")
            raise BadInput(f"{flag} {bad[0]!r} is not provider/model, e.g. "
                           "anthropic/claude-sonnet-5-5 (`opencode models` lists yours).")
    return out


def install(agents: str = "auto", scope: str = "user", copy: bool = False,
            source_dir: str | None = None, project_dir: str | None = None,
            mcp: bool = True, dry_run: bool = False,
            fast_model: str | None = None, strong_model: str | None = None,
            budget: str = role_agents.DEFAULT_BUDGET,
            models: list[str] | None = None, guide: bool = True,
            hooks: bool = True, engines: str | None = None) -> Envelope:
    if budget not in role_agents.budgets():
        raise BadInput(f"--budget {budget!r} must be one of {', '.join(role_agents.budgets())}")
    overrides = model_overrides(models, fast_model, strong_model)
    asked = engine_groups.parse(engines)
    project = Path(project_dir or Path.cwd()).resolve()
    skills_src, repo = source.resolve(source_dir, dry_run)
    chosen = registry.resolve(agents)
    existing = manifest.read()
    warnings: list[str] = []
    hosts = {role_agents.HOST_OF_FORMAT.get(a.role_agents.get("format", "")) for a in chosen}
    warnings += [f"--model for {host} ignored: {host} is not among the agents installed now."
                 for host in sorted(set(overrides) - hosts)]
    added: list[dict] = []
    report: dict[str, dict] = {}
    done_dirs: dict[Path, str] = {}
    shown: set[str] = set()
    for agent in chosen:
        if not agent.skills_verified():
            warnings.append(f"{agent.id}: the {scope} skills folder location is unverified; "
                            "confirm the agent lists the skills.")
        dest_root = agent.skills_dir(scope, project)
        agent_report = {"skills_dir": str(dest_root) if dest_root else None}
        if dest_root and dest_root not in done_dirs:
            wanted = _chosen_engines(existing, dest_root) if asked is None else asked
            counts, entries, more = _place_all(agent.id, scope, skills_src, dest_root, copy,
                                               existing, dry_run, wanted)
            shown |= {f.name for f in _listed_folders(skills_src, wanted)}
            agent_report["skills"] = counts
            added += entries
            warnings += more
            existing, dropped, more = _drop_retired(existing, skills_src, dest_root, dry_run,
                                                    wanted)
            if dropped:
                counts["retired"] = len(dropped)
            warnings += more
            done_dirs[dest_root] = agent.id
        elif dest_root:
            agent_report["skills"] = f"shared with {done_dirs[dest_root]}"
        roles, entries, more = role_agents.install(
            agent.id, agent.role_agents, agent.role_agents_dir(scope, project), skills_src,
            scope, existing, dry_run, budget,
            overrides.get(role_agents.HOST_OF_FORMAT.get(agent.role_agents.get("format"), "")))
        if roles:
            agent_report["role_agents"] = roles
        added += entries
        warnings += more
        if guide:
            entry, more = instructions.install(agent, scope, project, dest_root, skills_src,
                                               dry_run)
            if entry:
                agent_report["instructions"] = entry["file"]
                added.append(entry)
            warnings += more
        if mcp:
            entry, more = mcp_register.register(agent, scope, project,
                                                mcp_register.forjia_command(), dry_run)
            agent_report["mcp"] = entry["kind"] if entry else "not registered"
            added += [entry] if entry else []
            warnings += more
        if hooks:
            entry, more = agent_hooks.install(agent, scope, project,
                                              mcp_register.forjia_command(), dry_run)
            if entry:
                agent_report["flow_hooks"] = entry["file"]
                added.append(entry)
            warnings += more
        report[agent.id] = agent_report
    if repo:
        source.remember_repo(repo, dry_run)
    if not dry_run:
        manifest.write(manifest.merge(existing, added))
    verb = "Would install" if dry_run else "Installed"
    total = len(skills_link.skill_folders(skills_src)) if skills_src.is_dir() else 0
    on_demand = total - len(shown)
    note = (f" {on_demand} skills of other engines load only when asked for (--engines)."
            if on_demand and shown else "")
    return ok(f"{verb} {len(shown)} skills for {', '.join(a.id for a in chosen)} "
              f"({scope} scope).{note}",
              {"source": str(skills_src), "agents": report, "dry_run": dry_run,
               "on_demand": on_demand, "manifest": str(manifest.manifest_path())},
              warnings, next="forjia doctor")


def _chosen_engines(existing: list[dict], dest_root: Path) -> set[str]:
    """Engines an earlier `--engines` asked for in this folder; an update keeps them."""
    return {entry["engine"] for entry in existing if entry["kind"] == "skill"
            and entry.get("engine") and Path(entry.get("path", "")).parent == dest_root}


def _listed_folders(skills_src: Path, engines: set[str]) -> list[Path]:
    folders = skills_link.skill_folders(skills_src) if skills_src.is_dir() else []
    return [folder for folder in folders if engine_groups.listed(folder.name, engines)]


def _place_all(agent_id, scope, skills_src, dest_root, copy, existing, dry_run, engines):
    counts: dict[str, int] = {}
    entries: list[dict] = []
    warnings: list[str] = []
    for folder in _listed_folders(skills_src, engines):
        dest = dest_root / folder.name
        owned_entry = manifest.skill_entry(existing, dest)
        owned = owned_entry is not None
        if owned and skills_link.edited_copy(dest, owned_entry):
            counts["kept-edited"] = counts.get("kept-edited", 0) + 1
            warnings.append(f"{dest} was edited after forjia copied it; left untouched. Move "
                            "your changes elsewhere and delete it to get the new version.")
            continue
        result = skills_link.place(folder, dest, copy, owned, dry_run)
        counts[result.action] = counts.get(result.action, 0) + 1
        if result.warning:
            warnings.append(result.warning)
        # A link that was already there before forjia ever ran is the user's: never record it.
        if result.action in SKILL_ACTIONS and (result.action != "present" or owned):
            entry = {"kind": "skill", "agent": agent_id, "scope": scope,
                     "path": str(dest), "source": str(folder), "mode": result.mode}
            if engine_groups.engine_of(folder.name):
                entry["engine"] = engine_groups.engine_of(folder.name)
            if result.mode == "copy" and not dry_run:
                entry["hash"] = skills_link.tree_hash(dest)
            entries.append(entry)
    return counts, entries, warnings


def _drop_retired(existing, skills_src, dest_root, dry_run, engines):
    """Remove what forjia placed from this source for a skill the source no longer has, or that
    belongs to an engine nobody asked for.

    An edited copy or a link that now points elsewhere belongs to the user and stays."""
    if not skills_src.is_dir() or not skills_link.skill_folders(skills_src):
        return existing, [], []
    keep, dropped, warnings = [], [], []
    for entry in existing:
        source_dir, path = Path(entry.get("source", "")), Path(entry.get("path", ""))
        retired = (entry["kind"] == "skill" and path.parent == dest_root
                   and source_dir.parent == skills_src
                   and not ((source_dir / skills_link.SKILL_FILE).is_file()
                            and engine_groups.listed(path.name, engines)))
        if not retired:
            keep.append(entry)
        elif skills_link.edited_copy(path, entry):
            keep.append(entry)
            warnings.append(f"{path} is no longer installed by ForjIA, but you edited it; "
                            "left untouched. Delete it by hand if you do not need it.")
        else:
            warnings += _undo(entry, dry_run)
            dropped.append(str(path))
    return keep, dropped, warnings


def uninstall(agents: str | None = None, scope: str | None = None,
              dry_run: bool = False) -> Envelope:
    entries = manifest.read()
    wanted = {part.strip() for part in agents.split(",") if part.strip()} \
        if agents and agents not in ("auto", "all") else None
    known = {*registry.load(), *(e.get("agent") for e in entries)}
    if wanted is not None and (not wanted or wanted - known):
        raise BadInput(f"Unknown agent {', '.join(sorted(wanted - known)) or agents!r}.",
                       {"known": sorted(a for a in known if a)})
    keep, removed, edited, warnings = [], [], [], []
    # Last installed, first removed: each undo then finds the file as its install left it, so
    # a backup with the same content can give back the original bytes.
    for entry in reversed(entries):
        selected = (wanted is None or entry.get("agent") in wanted) and (
            scope is None or entry.get("scope") == scope)
        if not selected:
            keep.append(entry)
            continue
        target = entry.get("path") or entry.get("file")
        # An edited copy now belongs to the user: forget it, never delete it.
        if entry["kind"] == "skill" and skills_link.edited_copy(Path(entry["path"]), entry):
            edited.append(target)
            warnings.append(f"{target} was edited after forjia copied it; left untouched. "
                            "Delete it by hand if you no longer need your changes.")
            continue
        warnings += _undo(entry, dry_run)
        removed.append(target)
    keep.reverse()
    if not dry_run:
        manifest.write(keep)
    verb = "Would remove" if dry_run else "Removed"
    summary = f"{verb} {len(removed)} item(s) that forjia had installed."
    if edited:
        summary += f" Kept {len(edited)} edited skill copy(ies)."
    return ok(summary, {"removed": removed, "kept": len(keep), "kept_edited": edited,
                        "dry_run": dry_run}, warnings)


def _undo(entry: dict, dry_run: bool) -> list[str]:
    if entry["kind"] == "role-agent":
        return role_agents.uninstall(entry, dry_run)
    if entry["kind"] == instructions.KIND:
        return instructions.uninstall(entry, dry_run)
    if entry["kind"] == agent_hooks.KIND:
        return agent_hooks.uninstall(entry, dry_run)
    if entry["kind"] != "skill":
        return mcp_register.unregister(entry, dry_run)
    path = Path(entry["path"])
    if path.is_symlink() and not skills_link.points_to(path, Path(entry["source"])):
        return [f"{path} now points elsewhere; left untouched."]
    if not dry_run:
        skills_link.remove(path)
    return []
