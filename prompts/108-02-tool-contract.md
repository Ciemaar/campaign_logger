---
plan: 108
unit: 02
name: tool-contract
repo: Ciemaar/campaign_logger
pr:
iteration: 1
---

# 108-02 tool-contract — clear parameters, full tool descriptions, and server instructions

Decide what an assistant is told, in one place:

- every tool's schema has only real, described parameters;
- every tool's description says what it does, in enough detail to use it right
  the first time;
- the server sends `instructions` that carry the data-model facts every tool
  shares.

Read issues [#125](https://github.com/Ciemaar/campaign_logger/issues/125),
[#126](https://github.com/Ciemaar/campaign_logger/issues/126) and
[#108](https://github.com/Ciemaar/campaign_logger/issues/108) ("What the
instructions should say"), and the plan's *Approach*. Unit 01 must have merged:
if `src/campaign_logger/limits.py` does not exist, stop and say so in the PR
description.

# Scope

**Modify only these files:**

- `src/campaign_logger/mcp_server.py`
- new test files under `tests/`
- in `tests/test_mcp_tools.py` and `tests/test_mcp.py`, **only** the keyword
  argument names of existing tool calls that this unit renames
- `docs/mcp-server.md`

**Also in scope, always:** `reports/108-02-tool-contract.md` (Part 1 only).

**Do not modify:** `api.py`, `cli.py`, `limits.py`, `tags.py`, any other part of
an existing test, dependency manifests, CI configuration, `AGENTS.md`, any plan
or prompt file. Add no new tools; units 03–05 do that.

# Conventions

**Read `AGENTS.md` first.** Line length 140, ruff, pyright, Python 3.14.
`MCPServer.tool(description=…)` and `MCPServer(…, instructions=…)` exist in the
installed `mcp` package.

- **`client` must not appear in any published input schema.** Today
  `require_logger` and `require_generator` inject it as a keyword argument, and
  `Field(exclude=True)` does not hide it from the schema. Tools must still
  receive the client.

- **Renames** (decided in the plan; no aliases): `entry_id` becomes `page_id` on
  the page tools and `log_entry_id` on the log-entry tools, and
  `generate_result`'s `target` becomes `generator`. Tool names stay the same.

- **Every `*_id` parameter's description** says it is the id shown by the
  matching `list_*` tool. Check the id format against a fixture in
  `tests/fixtures/` before stating it.

- **Each description covers, in two or three sentences** (#126):

  1. what the tool returns or changes;
  1. for writes, whether it replaces the whole body, appends, creates or
     deletes;
  1. the text format (Markdown with inline references such as `@"Name"` that
     resolve only on an exact match to a page's tag value; point at
     `get_tag_types`);
  1. any limit that applies;
  1. which tool to call before or instead.

  `get_tag_types` is the model to follow. `create_log_entry` should say it is
  how to add a new note to a log.

- **Any number** in a description or in the instructions comes from `limits.py`,
  never typed in.

- **Instructions** follow #108's draft, trimmed rather than extended. They state
  that pages can be tagged on create (unit 01). They state nothing about reading
  a large page in pieces (#104 is not done). For a read-only server they say
  write tools are not available and name none. They contain no credential, no
  environment-variable value and no account id. Keep durable facts there and
  per-tool facts in descriptions, so the two don't repeat each other.

- **`docs/mcp-server.md`** lists each tool with its parameters, and says what
  the instructions contain and how to see them.

# Acceptance criteria

- [ ] `tox -e check` passes
- [ ] `tox -e py314-cover` passes, including the coverage floor
- [ ] a test loads the tool list from `create_mcp_server(read_only=False)` and
  asserts no input schema has a `client` property, and every property ending in
  `_id` has a non-empty description
- [ ] a test fails on any tool description shorter than a stated minimum (pick
  one that every rewritten description clears, and that would fail today's
  31–79-character one-liners)
- [ ] a test fails on any write tool whose description doesn't say whether it
  replaces, appends, creates or deletes
- [ ] a test asserts every integer in the instructions text is a value defined
  in `limits.py`
- [ ] a test asserts the read-only server's instructions name no write tool, and
  that the configured test credentials appear in neither mode's instructions
- [ ] existing tool tests pass, with only renamed keyword arguments changed
- [ ] the report contains the verbatim output of every check above, as text

# Anti-goals

No new tools. No aliases for old parameter names. No change to how credentials
are read. Don't state in the instructions or descriptions anything this
repository's `main` doesn't do.

# Before you finish

Run the checks, write the report, then rerun `tox -e check`. In the PR
description, list the old and new parameter names, so the owner can update the
user-level skills that use them.

# Test integrity

Existing tests may change only in the keyword argument names this unit renames.
Nothing else in them changes.

# Answering questions

Put questions in the PR description.

# PR description

Name `plan 108, unit 02`, the renames, the minimum description length chosen and
why, and anything you were unsure of.
