---
name: "skill-building-guide"
description: "Rules and checklist from Anthropic's guide to building skills. Use when writing, reviewing, debugging or packaging a SKILL.md, or when a skill under- or over-triggers."
---

# Skill building guide

Condensed from "The Complete Guide to Building Skills for Claude" (Anthropic, January 2026). Use it alongside skill-creator: skill-creator drives the drafting and eval loop, this skill is the rulebook to check the result against.

## 1. Plan before writing

- Name 2 to 3 concrete use cases. For each: trigger phrase the user would say, the steps, the tools (built-in or MCP), and the end result.
- Decide the category:
  - Document and asset creation: style guides, templates, quality checklist before finalizing. Usually no external tools.
  - Workflow automation: step-by-step with validation gates, iterative refinement loops.
  - MCP enhancement: sequences MCP calls, embeds domain knowledge, handles common MCP errors.
- Decide the framing: problem-first (user describes an outcome, skill picks the tools) or tool-first (user has a tool connected, skill teaches how to use it well).
- Best practice: get Claude to succeed on one hard task in a normal chat first, then extract the winning approach into the skill.

## 2. Structure rules (hard requirements)

```
your-skill-name/
  SKILL.md        required, exact spelling, case-sensitive
  scripts/        optional, executable code
  references/     optional, docs loaded only when needed
  assets/         optional, templates, fonts, icons
```

- Folder and `name`: kebab-case only. No spaces, capitals or underscores. `name` should match the folder.
- No README.md inside the skill folder. A repo-level README for humans is fine.
- Names containing "claude" or "anthropic" are reserved and rejected.
- No XML angle brackets anywhere in the frontmatter.
- Frontmatter must open and close with `---`. Watch for unclosed quotes.

Optional frontmatter fields: `license` (MIT, Apache-2.0), `compatibility` (1 to 500 chars, environment needs), `allowed-tools` (e.g. "Bash(python:*) WebFetch"), `metadata` (author, version, mcp-server, tags, etc.).

## 3. The description field (most important line)

The description is the only part always loaded. It decides whether the skill triggers.

Formula: what it does + when to use it + key capabilities. Under 1024 characters.

- Include phrases users would actually say, and file types if relevant.
- Bad: "Helps with projects." (vague), "Creates sophisticated multi-page documentation systems." (no trigger), "Implements the Project entity model with hierarchical relationships." (technical, no user language).
- Good: "Analyzes Figma design files and generates developer handoff documentation. Use when user uploads .fig files, asks for 'design specs', 'component documentation', or 'design-to-code handoff'."
- To stop over-triggering, add negative triggers: "Do NOT use for simple data exploration (use data-viz skill instead)."

## 4. Writing the body

Suggested layout: title, Instructions (numbered steps, each with what success looks like), Examples (user says X, actions, result), Troubleshooting (error, cause, fix).

- Be specific: "Run `python scripts/validate.py --input {file}`; if it fails, check for missing fields and dates not in YYYY-MM-DD" beats "Validate the data."
- Put critical rules at the top under a clear header. Repeat key points if needed.
- Replace vague verbs with checkable conditions ("verify name is non-empty, start date not in the past").
- For validations that must never be skipped, bundle a script. Code is deterministic, language is not.
- Progressive disclosure: keep SKILL.md under about 5,000 words. Move detail to references/ and say exactly when to read which file.
- Assume other skills are loaded too. Don't write as if this is the only capability.

## 5. Testing

1. Triggering: 10 to 20 queries. Should trigger on obvious and paraphrased requests, should not trigger on unrelated ones. Target about 90% of relevant queries.
2. Functional: given/when/then cases. Outputs correct, tool calls succeed, errors handled, edge cases covered.
3. Baseline comparison: same task with and without the skill. Compare messages needed, failed calls, tokens.
4. Consistency: run the same request 3 to 5 times and compare structure and quality.

Debug trick: ask "When would you use the [skill] skill?" Claude quotes the description back, which shows what it thinks the trigger is.

## 6. Diagnosing problems

| Symptom | Likely cause | Fix |
|---|---|---|
| Never loads | Description generic or lacks user phrases | Add trigger phrases, technical keywords, file types |
| Loads for unrelated queries | Description too broad | Narrow scope, add negative triggers |
| Loads but steps ignored | Too verbose, critical rules buried, vague wording | Shorten, move rules to top, make conditions checkable, use a script |
| Cuts corners | Model laziness | Explicit note that thoroughness beats speed (works better in the user prompt than in SKILL.md) |
| MCP calls fail | Connection, auth, or wrong tool name | Test the MCP without the skill first; tool names are case-sensitive |
| Slow or degraded | SKILL.md too big or too many skills on | Move content to references/; keep enabled skills well under 20 to 50 |
| Upload error "Could not find SKILL.md" | Wrong filename case | Rename to SKILL.md exactly |

## 7. Reusable patterns

- Sequential workflow: explicit step order, data passed between steps, validation at each step, rollback on failure.
- Multi-MCP coordination: separate phases per service, validate before moving on, central error handling.
- Iterative refinement: draft, run a check script, fix, re-check, with an explicit stop condition.
- Context-aware tool selection: decision tree for which tool to use, fallbacks, tell the user why.
- Domain intelligence: embed the rules (e.g. compliance checks) before any action, keep an audit trail.

## 8. Pre-ship checklist

- [ ] 2 to 3 use cases and tools identified
- [ ] Folder and name in kebab-case, no reserved words
- [ ] SKILL.md spelled exactly, frontmatter delimited, no angle brackets
- [ ] Description says what and when, with real trigger phrases
- [ ] Steps specific and checkable; error handling and examples included
- [ ] references/ linked with clear "read when" instructions
- [ ] Triggering tested (obvious, paraphrased, unrelated)
- [ ] Functional tests pass; tool integration works
- [ ] Zipped for upload if needed
- After upload: watch for under/over-triggering, collect feedback, iterate on description first, bump metadata version.

## 9. Distribution

- Individuals: upload the zipped folder in Claude settings, or place it in the Claude Code skills directory.
- Organizations: admins can deploy workspace-wide.
- API: `/v1/skills` endpoint, attach via `container.skills` in Messages requests; needs the code execution tool.
- Public sharing: GitHub repo with a human README, install steps and screenshots. Describe outcomes ("sets up a workspace in seconds"), not mechanics ("a folder with YAML frontmatter").