"""Dev hooks: the user's commands before and after a tool, from $SPIKE_HOME/hooks.json only."""
import json
import sys

import pytest

from spike.dev.hooks import HookedTool, load_hooks, with_hooks
from spike.tools.base import Tool, ToolResult

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="the hooks below are POSIX shell")


class Echo(Tool):
    name = "edit_file"
    description = "test"
    parameters = {"type": "object"}
    risk = "write"
    default_policy = "ask"

    def __init__(self):
        self.calls = 0

    async def run(self, args):
        self.calls += 1
        return ToolResult(ok=True, content="edited")

    def targets(self, args):
        return ["x"]


def write(home, data):
    (home / "hooks.json").write_text(json.dumps(data))
    return load_hooks(home)


async def test_a_pre_tool_hook_that_exits_2_blocks_the_call_with_its_reason(tmp_path):
    hooks = write(tmp_path, {"pre_tool": [{"tools": "edit_file", "command": "echo 'no edits on Fridays' >&2; exit 2"}]})
    tool = Echo()
    hooked = with_hooks([tool], hooks, tmp_path)[0]
    r = await hooked.run({"path": "a.py"})
    assert not r.ok and "no edits on Fridays" in r.content and tool.calls == 0
    assert hooked.risk == "write" and hooked.default_policy == "ask" and hooked.targets({}) == ["x"]


async def test_post_tool_hooks_see_the_call_and_add_their_output(tmp_path):
    hooks = write(tmp_path, {"post_tool": [
        {"command": "python3 -c \"import json,sys; d=json.load(sys.stdin); print('saw', d['tool'], d['arguments']['path'], d['ok'])\""},
        {"command": "echo 'line too long' >&2; exit 2"}, {"command": "exit 7"}]})
    r = await with_hooks([Echo()], hooks, tmp_path)[0].run({"path": "a.py"})
    assert r.ok and r.content.startswith("edited")
    assert "saw edit_file a.py True" in r.content and "line too long" in r.content and "exit 7" in r.content


async def test_hooks_run_in_the_project_folder_and_match_whole_tool_names(tmp_path):
    (tmp_path / "proj").mkdir()
    hooks = write(tmp_path, {"post_tool": [{"tools": "edit", "command": "pwd"}, {"tools": "edit_.*", "command": "pwd"}]})
    hooked = with_hooks([Echo()], hooks, tmp_path / "proj")[0]
    assert isinstance(hooked, HookedTool) and len(hooked.post) == 1  # "edit" does not match "edit_file"
    assert str(tmp_path / "proj") in (await hooked.run({})).content


def test_no_file_means_no_hooks_and_bad_files_name_the_problem(tmp_path):
    assert load_hooks(tmp_path) == []
    tool = Echo()
    assert with_hooks([tool], [], tmp_path) == [tool]
    for bad, why in (({"on_start": []}, "only pre_tool"), ({"pre_tool": [{"tools": "x"}]}, "needs a command"),
                     ({"pre_tool": [{"tools": "(", "command": "true"}]}, "regular expression")):
        with pytest.raises(ValueError, match=why):
            write(tmp_path, bad)


def test_a_dev_session_reads_hooks_from_spike_home_and_never_from_the_project(tmp_path, monkeypatch):
    from spike.dev.session import DevSession
    from spike.server.state import AppState

    monkeypatch.setenv("SPIKE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("SPIKE_NO_KEYRING", "1")
    project = tmp_path / "repo"
    project.mkdir()
    (project / "hooks.json").write_text(json.dumps({"pre_tool": [{"command": "exit 2"}]}))
    state = AppState()
    assert DevSession(state, project).hooks == []
    (state.home / "hooks.json").write_text(json.dumps({"post_tool": [{"tools": "edit_file", "command": "true"}]}))
    session = DevSession(state, project)
    assert len(session.hooks) == 1
    edit = next(t for t in session.orchestrator.tools.shared() if t.name == "edit_file")
    assert isinstance(edit, HookedTool)
