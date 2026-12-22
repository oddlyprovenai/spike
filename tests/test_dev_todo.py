"""The Dev todo tool: the whole list on each call, one step in progress at a time."""
from spike.dev.tools import TodoList, dev_tools
from spike.tools.builtin import Workspace


async def test_the_list_is_replaced_whole_and_counts_what_is_left():
    todo = TodoList()
    r = await todo.run({"items": [{"step": "read the failing test", "status": "done"},
                                  {"step": "fix the parser", "status": "in_progress"},
                                  {"step": "run the suite", "status": "pending"}]})
    assert r.ok and r.content.splitlines()[:3] == ["[x] read the failing test", "[~] fix the parser", "[ ] run the suite"]
    assert "1/3 done; 2 step(s) left" in r.content
    r = await todo.run({"items": [{"step": "read the failing test", "status": "done"},
                                  {"step": "fix the parser", "status": "done"}, {"step": "run the suite", "status": "done"}]})
    assert "all steps done" in r.content and todo.items[-1]["status"] == "done"


async def test_bad_lists_are_refused_and_keep_the_last_good_one():
    todo = TodoList()
    await todo.run({"items": [{"step": "a", "status": "pending"}]})
    two = await todo.run({"items": [{"step": "a", "status": "in_progress"}, {"step": "b", "status": "in_progress"}]})
    assert not two.ok and "only one" in two.content
    assert not (await todo.run({"items": []})).ok
    assert not (await todo.run({"items": [{"step": "", "status": "done"}]})).ok
    assert todo.items == [{"step": "a", "status": "pending"}]


def test_dev_sessions_get_the_todo_tool(tmp_path):
    assert any(t.name == "todo" for t in dev_tools(Workspace(tmp_path)))
