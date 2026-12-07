# Changelog

## 1.0.1

Works on Windows with Git for Windows or PowerShell 7.

- The hook ran `python3`. Windows usually has `python` and `py` instead, so there the hook failed. It now tries `python3`, then `python`, then `py -3`.
- Windows writes paths with backslashes, so the finder read installed plugins as not installed and lost their names. Paths are now read the same way on every system.
- One emoji or non-Latin letter in a skill description stopped the finder when its output went to a pipe, which is how Claude reads it. Output and saved files are now UTF-8.
- Tests run on Windows too. One job installs the plugin with the real Claude Code on Windows, then runs the hook in Git Bash and PowerShell 7 and the finder as the skill calls it.

## 1.0.0

First public release.

- `/skillselect <what you want to build>` lists the installed skills that fit, with when and how to use each, and up to 5 public skills from GitHub with the line that adds each one.
- `/skillselect categorize` sorts the skills you have into categories.
- Counts only skills that are installed and switched on, and names the agent each belongs to (Claude Code, Codex, Cursor).
- Works without a GitHub login: a list of 4,136 public skills from 80 repositories ships with it, and `--offline` sends nothing.
- Treats skill text as data: descriptions are quoted, and a skill whose text gives orders to the assistant is left out or flagged.
- A `skillselect` command for any terminal (`pip install`), with add lines for Codex and Cursor (`--for codex|cursor`).
- One sentence added to every request for short, finished answers. `/skillselect short off` turns it off.
- 81 tests, run on Python 3.9, 3.11 and 3.13.
