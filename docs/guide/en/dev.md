# Spike Dev and Device Lab

Language: [Español](../es/dev.md) | **English** · [Guide Index](README.md)

![Spike Dev and Device Lab](../images/dev.png)

## What it does

Provides a terminal software-engineering loop (`spike dev`) with file editing, test execution, and checkpoints, plus **Device Lab** in the web app: a multi-viewport inspector that renders a local or approved URL in real headless Chromium across mobile, tablet, desktop, dark-mode, and 150% text-scale profiles to detect horizontal overflow, overlapping elements, small touch targets (`< 44 px`), and console errors.

## Step-by-step usage

1. For terminal coding sessions, run `.venv/bin/spike dev` inside your project directory (refuses `$HOME` or `/` unless confirmed).
2. Inside `spike dev`, use `/plan` for read-only planning, `/act` for broker-governed edits, and `/undo` to roll back a step.
3. In the app, **Dev sessions** (sidebar or Ctrl/Cmd+K) opens the same agent on a folder: every edit and every command asks on a card. On the right (below, on a phone) is the **task space**: the plan, each action with the permission it got, the changed files with **Undo the latest change**, and the deliverables. Resuming a saved session rebuilds it from what was saved: nothing is asked or run again.
4. For **Device Lab** in the web UI, click **Device Lab** in the sidebar, enter the target URL, select device profiles, check the approval box, and click **Test profiles**.
5. Inspect the per-device screenshots, layout/touch-target findings, and the downloadable report.


## Task list and hooks

- The agent keeps a step list with the `todo` tool (pending, in progress, done) on multi-step tasks, so a long task loses fewer steps and you see where it is.
- **Hooks** run your own commands before and after a tool, for example a formatter after every edit or a check that blocks writes. Write them in `~/.spike/hooks.json` (your `SPIKE_HOME`); a project folder can never add hooks.

```json
{"pre_tool":  [{"tools": "edit_file|write_file", "command": "python check_paths.py"}],
 "post_tool": [{"tools": "edit_file", "command": "ruff format --quiet ."}]}
```

Each command runs in the project folder with the call as JSON on stdin and 60 s to finish. Exit 2 from a `pre_tool` hook blocks the call and its stderr tells the model why; a `post_tool` hook's output is added to the tool result.

- **Custom commands**: a Markdown file in the project's `.spike/commands/` (or `~/.spike/commands/`) is a prompt you reuse: `/review src/app.py` sends `review.md` with `$ARGUMENTS` replaced. `/commands` lists them. A command only writes the request; every tool call still asks.
- `read_file` reads part of a long file with `start_line` and `line_count` and says where to continue, so a small context window still reaches the whole file.

## Real limits

- `Device Lab` requires a local Chromium installation (`CHROMIUM_PATH` or `npx playwright-core install chromium`) and explicit per-run approval (`approved: true`).
- Android hardware inspection requires `adb` and a USB-connected device with debugging enabled; see [../../DEVICE-LAB.md](../../DEVICE-LAB.md) and [../../STATUS.md](../../STATUS.md).

## How to verify

- Run `.venv/bin/python -m pytest -q tests/test_dev.py tests/test_device_lab.py tests/test_studios_reliability.py`.
- Run `cd web && npx vitest run src/deviceLab.test.tsx`.
