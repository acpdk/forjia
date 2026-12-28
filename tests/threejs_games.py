"""What the tests of the three.js engine share."""

import json
import shutil

import pytest

needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")


def engine(forjia, project, *args):
    return forjia("engine", *args, "--engine", "threejs", "--project", project)


def scene(project, name="main"):
    return json.loads((project / "src" / "scenes" / f"{name}.json").read_text())
