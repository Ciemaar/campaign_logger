---
plan: 108
unit: 05
name: partial-edits
repo: Ciemaar/campaign_logger
pr:
iteration: 1
---

# 108-05 partial-edits — append to, or change one passage of, a page or log entry

Add four write tools so an assistant sends only the change, not the whole body:
`append_to_page`, `replace_in_page`, `append_to_log_entry` and
`replace_in_log_entry`. Nothing outside the edit may be lost, and a log entry
must never be pushed past its limit. Read issue
[#123](https://github.com/Ciemaar/campaign_logger/issues/123). Units 01 and 02
must have merged: if `limits.py` does not exist or tool schemas still publish
`client`, stop and say so.

# Scope

**Modify only these files:**

- `src/campaign_logger/mcp_server.py`
- `src/campaign_logger/api.py` — only if sending `revision` needs it (see below)
- new test files under `tests/`
- `docs/mcp-server.md`, `docs/api-observations-for-campaign-logger.md`

**Also in scope, always:** `reports/108-05-partial-edits.md` (Part 1 only).

**Do not modify:** `limits.py`, existing tests, the live-test guards, dependency
manifests, CI configuration, `AGENTS.md`, plan or prompt files.

# Conventions

**Read `AGENTS.md` first.** Follow unit 02's parameter names (`page_id`,
`log_entry_id`) and its description rules.

- **Registered only with `--write`**, like every write tool.
- **Each tool reads the current `raw_text`, applies the change, and writes it
  back through `LoggerClient`'s update method.** Unit 01's length check then
  applies to the result, and its error is what the caller sees.
- `append_*(…, text, separator="\n\n")` adds the separator and the text to the
  end.
- `replace_in_*(…, old, new)` fails unless `old` occurs exactly once. The error
  gives the number of occurrences found.
- **Only `raw_text` is edited.** The descriptions say so; `raw_public` edits are
  out of scope.
- **The experiment:** with `--run-live-write` and the sandbox guards, check once
  whether a PATCH carrying a stale `revision` is rejected. Record the request
  and the answer in `docs/api-observations-for-campaign-logger.md`.
  - If it is rejected, send the revision read at the start of the edit, and
    report a rejection as "changed since read; read it again".
  - If not, don't send it, and say in each tool's description that an edit made
    in the web UI between the read and the write is overwritten.

# Acceptance criteria

- [ ] `tox -e check` passes
- [ ] `tox -e py314-cover` passes, including the coverage floor
- [ ] a test asserts each tool's PATCH body is the original text plus exactly
  the change
- [ ] tests show replace fails at zero matches and at two, with the count in the
  error, and sends nothing
- [ ] a test shows an append that would take a log entry over 2,500 characters
  is refused, sends nothing, and the error states the resulting length
- [ ] the four tools are absent from a read-only server's tool list
- [ ] the experiment's result is in
  `docs/api-observations-for-campaign-logger.md`, or the report says why it
  could not be run
- [ ] the report contains the verbatim output of every check above, as text

# Anti-goals

No section-based patching. No `raw_public` edits. No clipping. No retries.

# Before you finish

Run the checks, write the report, then rerun `tox -e check`.

# Test integrity

Do not modify or delete existing tests. New tests only.

# Answering questions

Put questions in the PR description.

# PR description

Name `plan 108, unit 05`, the revision experiment's result and what the tools do
about it, and anything you were unsure of.
