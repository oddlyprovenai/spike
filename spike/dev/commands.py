"""Custom commands for `spike dev`: a Markdown file per command holds a prompt the user reuses ("/review src/app.py").

Looked up in the project's `.spike/commands/` first, then in `$SPIKE_HOME/commands/`. The file's text is the request,
with `$ARGUMENTS` replaced by what follows the command (or the arguments appended when the file has no
`$ARGUMENTS`). A command is only a prompt: it runs nothing by itself and every tool call still asks as usual."""
from __future__ import annotations

import re
from pathlib import Path

NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
MAX_BYTES = 20_000


def command_dirs(root: Path, home: Path) -> list[Path]:
    return [Path(root) / ".spike" / "commands", Path(home) / "commands"]


def find_command(name: str, root: Path, home: Path) -> Path | None:
    name = name.lower()
    if not NAME.match(name):
        return None
    for folder in command_dirs(root, home):
        path = folder / f"{name}.md"
        if path.is_file() and path.resolve().parent == folder.resolve():  # no symlink out of the folder
            return path
    return None


def list_commands(root: Path, home: Path) -> list[tuple[str, str]]:
    """(name, first line) of every command, the project's hiding the user's of the same name."""
    seen: dict[str, str] = {}
    for folder in command_dirs(root, home):
        if folder.is_dir():
            for path in sorted(folder.glob("*.md")):
                name = path.stem.lower()
                if NAME.match(name) and name not in seen:
                    first = next((ln.strip() for ln in path.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()), "")
                    seen[name] = first.lstrip("# ")[:80]
    return sorted(seen.items())


def expand(path: Path, arguments: str) -> str:
    text = path.read_bytes()[:MAX_BYTES].decode("utf-8", "replace").strip()
    arguments = arguments.strip()
    if "$ARGUMENTS" in text:
        return text.replace("$ARGUMENTS", arguments)
    return f"{text}\n\n{arguments}".strip() if arguments else text
