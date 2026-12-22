"""Hooks for Dev sessions: commands the user sets to run before and after a tool (a formatter after every edit, a check
that blocks writes to a folder), like the hooks of command-line coding agents.

They come only from `$SPIKE_HOME/hooks.json`, a file the user writes by hand: never from the project folder (a cloned
repository must not run commands on its own) and never through the app's API. Shape:

    {"pre_tool":  [{"tools": "edit_file|write_file", "command": "python check.py"}],
     "post_tool": [{"tools": "edit_file", "command": "ruff format --quiet ."}]}

`tools` is a regular expression matched against the whole tool name (default: every tool). Each command runs with the
project folder as its working directory, gets the call as JSON on stdin ({"event", "tool", "arguments", and for
post_tool "ok" and "result"}), and has 60 s. Exit 2 from a pre_tool hook blocks the call and its stderr tells the model
why; exit 2 from a post_tool hook adds its stderr to the result as feedback. Exit 0 output of a post_tool hook is
added to the result. Any other exit is reported in the result and changes nothing else."""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from spike.tools.base import Tool, ToolResult

FILE = "hooks.json"
TIMEOUT_S = 60.0
MAX_OUTPUT = 4000
EVENTS = ("pre_tool", "post_tool")


@dataclass(frozen=True)
class Hook:
    event: str
    tools: re.Pattern[str]
    command: str


def load_hooks(home: Path) -> list[Hook]:
    """The hooks in `home/hooks.json`; ValueError naming the problem when the file is malformed."""
    path = Path(home) / FILE
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: not valid JSON ({exc})") from exc
    if not isinstance(data, dict) or set(data) - set(EVENTS):
        raise ValueError(f"{path}: only {', '.join(EVENTS)} are allowed at the top level")
    hooks = []
    for event in EVENTS:
        for i, entry in enumerate(data.get(event) or []):
            if not isinstance(entry, dict) or not str(entry.get("command", "")).strip():
                raise ValueError(f"{path}: {event}[{i}] needs a command")
            try:
                pattern = re.compile(str(entry.get("tools") or ".*"))
            except re.error as exc:
                raise ValueError(f"{path}: {event}[{i}].tools is not a valid regular expression ({exc})") from exc
            hooks.append(Hook(event, pattern, str(entry["command"])))
    return hooks


async def run_hook(hook: Hook, payload: dict[str, Any], cwd: Path) -> tuple[int, str, str]:
    """(exit code, stdout, stderr); 124 when it ran out of time."""
    shell = ["cmd", "/c"] if sys.platform == "win32" else ["/bin/sh", "-c"]
    proc = await asyncio.create_subprocess_exec(
        *shell, hook.command, cwd=str(cwd), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE, env={**os.environ, "SPIKE_HOOK_EVENT": hook.event})
    try:
        out, err = await asyncio.wait_for(proc.communicate(json.dumps(payload, default=str).encode()), TIMEOUT_S)
    except TimeoutError:
        proc.kill()
        await proc.wait()
        return 124, "", f"hook timed out after {TIMEOUT_S:.0f} s"
    clip = lambda b: b.decode("utf-8", "replace").strip()[:MAX_OUTPUT]  # noqa: E731
    return proc.returncode or 0, clip(out), clip(err)


class HookedTool(Tool):
    """`tool` with the user's hooks around its runs; everything else (policy, review, undo targets) is the tool's."""

    def __init__(self, tool: Tool, hooks: list[Hook], cwd: Path):
        self.inner, self.cwd = tool, cwd
        self.pre = [h for h in hooks if h.event == "pre_tool" and h.tools.fullmatch(tool.name)]
        self.post = [h for h in hooks if h.event == "post_tool" and h.tools.fullmatch(tool.name)]
        self.name, self.description, self.parameters = tool.name, tool.description, tool.parameters
        self.risk, self.default_policy = tool.risk, tool.default_policy

    def __getattr__(self, attr: str) -> Any:
        return getattr(self.inner, attr)

    def targets(self, args):
        return self.inner.targets(args)

    def review(self, args):
        return self.inner.review(args)

    def isolation(self, args):
        return self.inner.isolation(args)

    async def run(self, args: dict[str, Any]) -> ToolResult:
        notes: list[str] = []
        for hook in self.pre:
            code, out, err = await run_hook(hook, {"event": "pre_tool", "tool": self.name, "arguments": args}, self.cwd)
            if code == 2:
                return ToolResult(ok=False, content=f"blocked by the user's hook ({hook.command}): "
                                                    f"{err or 'no reason given'}")
            if code != 0:
                notes.append(f"[pre_tool hook `{hook.command}` failed with exit {code}: {err or out}]")
        result = await self.inner.run(args)
        for hook in self.post:
            payload = {"event": "post_tool", "tool": self.name, "arguments": args, "ok": result.ok,
                       "result": result.content[:MAX_OUTPUT]}
            code, out, err = await run_hook(hook, payload, self.cwd)
            if code == 0 and out:
                notes.append(f"[post_tool hook `{hook.command}`]\n{out}")
            elif code == 2:
                notes.append(f"[feedback from the user's hook `{hook.command}`]\n{err}")
            elif code != 0:
                notes.append(f"[post_tool hook `{hook.command}` failed with exit {code}: {err or out}]")
        if notes:
            result = ToolResult(ok=result.ok, content="\n\n".join([result.content, *notes]), data=result.data,
                                private=result.private)
        return result


def with_hooks(tools: list[Tool], hooks: list[Hook], cwd: Path) -> list[Tool]:
    if not hooks:
        return tools
    out: list[Tool] = []
    for t in tools:
        wrapped = HookedTool(t, hooks, cwd)
        out.append(wrapped if wrapped.pre or wrapped.post else t)
    return out
