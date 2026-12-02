---
name: "lean-execution"
description: "Use on any multi-step task with tools (files, code, web search, artifacts) to get the same result with fewer tokens."
---

# Lean execution

Goal: identical quality, less spend. Never skip a step that affects correctness. Cut only waste.

## Tool calls
- Send independent tool calls together in one turn, not one per turn.
- Load deferred tools in a single ToolSearch call covering every tool you expect to need.
- Do not spawn subagents unless the user asks. Each one starts cold and re-reads context you already have.
- Use web search in standard mode first. Use extended only if standard results are thin, off-target or stale.
- Stop searching once every part of the answer is grounded in something retrieved.

## Reading
- Search (grep, keyword) before reading. Read only the line range you need from large files.
- Do not re-read a file you just wrote or edited. The tool would have errored if the change failed.
- Do not paste large tool output into the reply. Summarize it or point to the file.

## Writing and revising
- Change existing files and artifacts in place (Edit, edit_version) instead of regenerating them whole.
- For a long document or codebase, build in sections rather than one giant draft that gets redone.
- When asked to change one part of a piece, return that part, unless the user asks for the full version.

## Replies
- No narration between tool calls and no recap of steps at the end.
- Answer at the length the question needs.

## Never cut
- Verification of facts, math and code. A wrong answer that has to be redone costs more than the check.
- One clarifying question on an expensive, ambiguous task. One question up front beats a full redo.