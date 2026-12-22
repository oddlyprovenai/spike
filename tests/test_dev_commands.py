"""Custom /commands for spike dev: prompts from .spike/commands or $SPIKE_HOME/commands."""
from spike.dev.commands import expand, find_command, list_commands


def test_project_commands_win_and_arguments_are_filled_in(tmp_path):
    root, home = tmp_path / "proj", tmp_path / "home"
    (root / ".spike" / "commands").mkdir(parents=True)
    (home / "commands").mkdir(parents=True)
    (root / ".spike" / "commands" / "review.md").write_text("# Review a file\nReview $ARGUMENTS for bugs.")
    (home / "commands" / "review.md").write_text("user version")
    (home / "commands" / "tests.md").write_text("Write tests for the last change.")
    path = find_command("review", root, home)
    assert expand(path, " src/app.py ") == "# Review a file\nReview src/app.py for bugs."
    assert expand(find_command("tests", root, home), "focus on parsing") == (
        "Write tests for the last change.\n\nfocus on parsing")
    assert list_commands(root, home) == [("review", "Review a file"), ("tests", "Write tests for the last change.")]


def test_names_cannot_leave_the_commands_folder(tmp_path):
    (tmp_path / "commands").mkdir()
    (tmp_path / "secret.md").write_text("x")
    for name in ("../secret", "a/b", "", "UPPER!", "x" * 41):
        assert find_command(name, tmp_path / "p", tmp_path) is None
    assert find_command("missing", tmp_path / "p", tmp_path) is None
