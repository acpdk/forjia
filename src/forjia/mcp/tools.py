"""The MCP tools: thin wrappers over the same functions the CLI calls."""

from __future__ import annotations

from forjia.mcp.server import call


def register_tools(server) -> None:
    from forjia.assets.check import check
    from forjia.audio.loudness import report
    from forjia.blender.export import export
    from forjia.blender.runner import run_script, trusted_script
    from forjia.engines.select import run_operation
    from forjia.env.detect import detect
    from forjia.env.doctor import doctor
    from forjia.project.game_file import project_validate as validate_game
    from forjia.project.game_file import write_game
    from forjia.review.budget import budget as budget_report
    from forjia.review.dispatch import GATES, run_gate
    from forjia.setup.plan import plan
    from forjia.skills.listing import list_skills, read_file
    from forjia.texture.pack import pack

    @server.tool()
    def env_detect() -> dict:
        """OS, hardware, installed game tools with versions, package managers and AI agents."""
        return call(detect)

    @server.tool()
    def forjia_doctor() -> dict:
        """Check that forjia, the skills, MCP registration and the project's tools respond."""
        return call(doctor)

    @server.tool()
    def skills_list(layer: str | None = None, engines: str | None = None) -> dict:
        """List the game-development skills (name, layer, description). Skills of engines other
        than three.js and the one in game.yaml are only counted; engines='godot' (or unity,
        unreal, o3de, cryengine, forjia, all) lists them."""
        return call(list_skills, None, layer, engines)

    @server.tool()
    def skill_read(name: str, file: str = "SKILL.md") -> dict:
        """Read a skill's SKILL.md or one of its files (references/..., scripts/...)."""
        return call(read_file, name, file)

    @server.tool()
    def project_init(answers: dict, directory: str = ".", force: bool = False,
                     dry_run: bool = False) -> dict:
        """Validate answers against schemas/game.schema.json and write game.yaml."""
        return call(write_game, answers, directory, force, dry_run)

    @server.tool()
    def project_validate(path: str | None = None) -> dict:
        """Validate game.yaml against its schema."""
        return call(validate_game, path)

    @server.tool()
    def setup_plan(tools: list[str] | None = None) -> dict:
        """Installs, plugins, settings and repository files the project needs."""
        return call(plan, tools or [])

    @server.tool()
    def asset_check(paths: list[str], budget: str | None = None) -> dict:
        """Check meshes (glTF/GLB), textures (PNG) and audio (WAV, others via ffprobe)."""
        return call(check, paths, budget)

    @server.tool()
    def audio_report(paths: list[str]) -> dict:
        """Integrated loudness (LUFS), true peak and loudness range per file (needs ffmpeg)."""
        return call(report, paths)

    @server.tool()
    def texture_pack(r: str, g: str, out: str, b: str | None = None,
                     a: str | None = None) -> dict:
        """Pack grayscale maps into one RGB(A) texture, e.g. ORM or mask maps."""
        return call(pack, r, g, b, a, out)

    @server.tool()
    def blender_run(script: str, blend: str | None = None,
                    args: list[str] | None = None) -> dict:
        """Run a bundled (mesh_report, silhouettes, export_for_engine) or custom Blender
        script, or one shipped in a skill's scripts/ folder, headless and return its JSON
        result. Other scripts run only from the CLI (`forjia blender run`)."""
        return call(lambda: run_script(trusted_script(script), blend, args or []))

    @server.tool()
    def export_asset(asset: str, engine: str, out: str | None = None,
                     collection: str | None = None) -> dict:
        """Export a .blend for godot, unity, unreal or o3de with the right preset."""
        return call(export, asset, engine, out, collection)

    @server.tool()
    def engine_op(operation: str, params: dict | None = None, engine: str | None = None,
                  project: str | None = None, access: str | None = None) -> dict:
        """Engine-contract operation (project.create, asset.import, scene.add, run, capture,
        logs, test, build, ...) for the engine in game.yaml, via its MCP server or CLI."""
        return call(run_operation, operation, params or {}, engine, project, access)

    @server.tool()
    def budget(path: str | None = None, build: str | None = None) -> dict:
        """Triangles, texture memory and build size against game.yaml budgets."""
        return call(budget_report, path, build)

    @server.tool()
    def review(gate: str, paths: list[str], options: dict | None = None) -> dict:
        """Run a review gate: loudness, mesh, texture, narrative-graph, silhouettes, palette,
        visual (sheets and measures against concept art; options.concept, options.target a
        style family or "aaa" to score against its quality target, options.references a folder
        of the person's reference captures) or visual-verdict."""
        if gate not in GATES:
            return {"ok": False, "summary": f"Unknown gate; use one of {list(GATES)}.",
                    "data": {}, "warnings": [], "next": None}

        return call(run_gate, gate, paths, options or {})

    @server.tool()
    def log_digest(paths: list[str], full: bool = False) -> dict:
        """Unique errors and warnings of engine logs with counts and first/last line, instead
        of the whole log. full=True adds every group and line number."""
        from forjia.lean.logdigest import digest

        return call(digest, paths, full)

    @server.tool()
    def test_digest(paths: list[str], full: bool = False) -> dict:
        """Counts and first failures of JUnit, NUnit 3 or Unreal automation test reports."""
        from forjia.lean.testdigest import digest

        return call(digest, paths, full)

    @server.tool()
    def shot_reduce(paths: list[str], out: str, max_side: int = 768,
                    baseline: str | None = None, pixel_art: bool = False) -> dict:
        """Downscaled copies of captures, skipping those unchanged since the last call."""
        from forjia.lean.shots import reduce

        return call(reduce, paths, out, max_side, baseline, pixel_art=pixel_art)

    @server.tool()
    def project_map(path: str | None = None, find: str | None = None,
                    full: bool = False) -> dict:
        """Index of the project's scenes, scripts (classes, functions) and assets, saved in
        .forjia/map.json; find='name' answers where something is."""
        from forjia.lean.projmap import project_map as build_map

        return call(build_map, path, full, find)

    @server.tool()
    def tokens_report(budget: str | None = None, full: bool = False) -> dict:
        """Tokens spent per phase, task and role against the run's budget (max, balanced,
        min)."""
        from forjia.lean.tokens import report

        return call(report, budget, None, full)

    @server.tool()
    def play_run(route: str, engine: str | None = None, project: str | None = None,
                 out: str | None = None, render: bool = False, build: str | None = None) -> dict:
        """A bot plays one route of the game through its own controls (Godot, web, Unity,
        Unreal) and returns the outcome, where it got stuck and a capture of the failure."""
        from forjia.play.run import play

        return call(play, route, engine, project, out, render, False, build)

    @server.tool()
    def play_check(results: list[str], levels: str | None = None, first: int | None = None,
                   full_game: bool = False) -> dict:
        """Is every level finishable from its start, without cheats or engine errors?"""
        from forjia.play.check import check

        return call(check, results, levels, first, full_game)

    @server.tool()
    def flow_next(root: str | None = None) -> dict:
        """The one step to do now in this game, checked from its files (kickoff, plan, design,
        fun gate, levels played, depth, delivery). Call it after every step."""
        from forjia.flow.cli import next_step

        return call(next_step, root)

    @server.tool()
    def flow_status(root: str | None = None, every: bool = False) -> dict:
        """Every stage of this game's flow and the first one that fails."""
        from forjia.flow.cli import status

        return call(status, root, every)

    @server.resource("skill://{name}")
    def skill_resource(name: str) -> str:
        """A skill's SKILL.md (Skills over MCP)."""
        envelope = call(read_file, name)
        return envelope["data"].get("content", envelope["summary"])
