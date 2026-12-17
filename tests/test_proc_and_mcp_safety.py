import sys

import pytest

from forjia.blender.runner import trusted_script
from forjia.envelope import BadInput
from forjia.proc import run


def test_child_does_not_read_our_stdin():
    result = run([sys.executable, "-c", "import sys; print(repr(sys.stdin.read()))"])
    assert result.ok
    assert result.stdout.strip() == "''"


def test_mcp_blender_runs_only_trusted_scripts(tmp_path):
    assert trusted_script("mesh_report").endswith("mesh_report.py")
    custom = tmp_path / "anything.py"
    custom.write_text("print('hi')")
    with pytest.raises(BadInput):
        trusted_script(str(custom))
