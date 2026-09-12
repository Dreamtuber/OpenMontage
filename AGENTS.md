# OpenMontage

**MANDATORY: Read `AGENT_GUIDE.md` before responding to ANY user message.**

Do not act on the user's request until you have read AGENT_GUIDE.md.
It contains routing rules that determine your first action based on what the user asked.
Skipping it WILL cause you to take the wrong action.

All project workflow instructions are in `AGENT_GUIDE.md`, with this repository
safety rule repeated here so every agent profile sees it:

## Spec and implementation worktrees

When a brainstorm produces an approved spec, or an approved spec is picked up
for implementation, create a branch under `codex/` in `.worktrees/` before
touching implementation files. Do not implement in the checkout the user has
open or on `main` unless the user explicitly requests that. When the work is
finished, commit it, push the branch, and open a PR; unfinished work gets a draft
PR. Generated production artifacts remain under the gitignored `projects/`
directory as required by `AGENT_GUIDE.md`.
