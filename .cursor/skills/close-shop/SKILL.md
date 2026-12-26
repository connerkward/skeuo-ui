---
name: close-shop
description: End-of-session wrap-up. Use when the user says "close shop" (or "wrap up", "shut it down", "end of session", "pack it up") — document what changed, update TODO, commit + push every touched repo, clean up loose ends (stray files, dev servers, Chrome tabs, background tasks), then report a per-repo summary.
author: Conner K Ward
---

# Close Shop

Run autonomously, no confirmation (saying "close shop" is the opt-in). Skip silently any step that doesn't apply. Batch commands: one Bash call per step where possible, because every call late in a session re-reads the whole context. Scope is repos touched this session, not a fleet sweep.

## Routine

1. **Docs and to-dos.** Update README/notes for what changed, with absolute dates (`YYYY-MM-DD`). To-dos live in the llm-wiki, not files: `scripts/todo done <id>` for finished items, `scripts/todo add <KEY> "<text>"` for each new follow-up (keys in `docs/codes.md`). On each touched repo:
   - Move any item lines under `TODO.md`'s header into the wiki with `todo add` and delete them from the file (move, not copy). If the wiki is unreachable, leave them and say so.
   - Run `~/dev/central/scripts/todo-scan <repo>`: give each `UNTAGGED` comment a wiki id (`TODO(<id>)`) or remove it; remove `CLOSED`; fix or remove `MISSING`. Report any left.
   - Run `python3 ~/dev/central/skills/docs-check/scripts/docs_check.py <repo>`; fix what you broke, report remaining counts. Every `research` flag (research filed with no follow-up to-do) is an open question: file the to-do and stamp `followup:`, or list it under unresolved in the report.
   - If the session made a non-obvious decision with a real tradeoff, record it with `todo decide <KEY> "<title>" --body-file -` (decision log lives in the llm-wiki; see docs/plans/decision-log-contract.md) and cite the returned `<KEY>-D<n>` in the commit.

2. **Project wiki page.** For each project worked on that has a page `projects/<id>.md`, append what changed to its `## Log` (through `kb_apply` on the online wiki, never a local checkout). Do not update the project timeline.
<!-- provenance · 2026-12-26 · Conner: "Remove updating timeline to the close shop command / skill on all platforms". Dropped the touched/progress/status bump and assemble_timeline.py; nothing renders timeline.json. -->

3. **Commit.** Stage and commit all outstanding changes in every touched repo, with a message describing the change. Commit as the user; the global commit-msg hook strips LLM attribution lines (`scripts/git-hooks/`). Branch first if the default branch is protected.

4. **Push.** Push every repo with an upstream. If `central` itself was edited (rules/skills), run `export_config.py` and commit sources and exports together ([[universal-rule-skill-export]]).

5. **Clean up.**
   - Triage `/tmp` and this session's scratchpad; never blind-`rm`. A deliverable goes to `~/Desktop/cc-<project>/` with a `file://` link ([[file-output-rule]]). Unfinished WIP gets a wiki to-do (and a durable home if worth keeping). Real scratch is removed. Media goes through `trash`, never `rm` ([[media-rm-rule]]).
   - Stop dev servers you started (`~/dev/central/scripts/serve --stop-session` for everything registered to this session, `serve --stop <dir>` for one, `scripts/mcserver stop <dir>`; never broad `pkill`/`killall`). Verify with `lsof` on the ports in `~/.claude/devservers/<session_id>.ports` (or `~/.gemini/...`) and any `.serve-url` files, not the registry; kill survivors by pid.
   - Close every Chrome tab this session opened, if it used `claude-in-chrome`: `tabs_context_mcp` (without `createIfEmpty`) lists them, `tabs_close_mcp` each, then list again to confirm none are left. Do it for each browser used (device ids: `machines` skill). No other session can close them later. This includes tabs opened by your subagents.
   - Stop this session's finished or idle background tasks, loops and Monitors.
   - Run `~/dev/central/scripts/wt-sweep <repo>` on each touched repo.
   - A server, page or tab the user says they are still using stays up (re-run `serve <dir> --bg --keep` so the sweep leaves it); name it in the report.

6. **Report.** Lead with the result, no preamble. Per repo: commit hash and subject, what was pushed, what was cleaned up, anything unresolved. If `$CLAUDE_CODE_SESSION_ID` is set, end with the verbatim output of `npx ccusage@latest session --id "$CLAUDE_CODE_SESSION_ID"`; skip silently on error or other agents. Then run `~/dev/central/scripts/ccusage-impact` and add its three lines (phone charges, gallons, pounds of CO2) as a rough estimate.

A `UserPromptSubmit` hook fires on "close shop" and loads this skill; `/close-shop` and wrap-up phrasings work too.
