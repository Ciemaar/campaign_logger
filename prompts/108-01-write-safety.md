---
plan: 108
unit: 01
name: write-safety
repo: Ciemaar/campaign_logger
pr:
iteration: 1
---

# 108-01 write-safety — refuse over-length writes with a clear message, and let pages be tagged

Make the client refuse, before sending, any write whose text is over the API's
limit. The error must name the field, the limit and the length supplied. Add a
helper that splits a long scene into log entries without losing a character. Let
pages be created and updated with a tag. Read issues
[#107](https://github.com/Ciemaar/campaign_logger/issues/107) (including both
comments: the 2026-11-19 results table and the 2026-11-20 findings) and
[#175](https://github.com/Ciemaar/campaign_logger/issues/175), and the plan's
*Approach* and *Owner checks*.

# Scope

**Modify only these files:**

- `src/campaign_logger/limits.py` (new)
- `src/campaign_logger/api.py` — the `LoggerClient` write methods
- `src/campaign_logger/cli.py` — `--tag-symbol` / `--tag-value` on `page create`
  and `page update` only
- `src/campaign_logger/mcp_server.py` — `tag_symbol` / `tag_value` parameters on
  `create_campaign_entry` and `update_campaign_entry`, and turning the length
  error into a `ToolError` in the write tools; nothing else
- new test files under `tests/`, and a new fixture under `tests/fixtures/`
- `docs/data-model.md`, `docs/api-observations-for-campaign-logger.md`

**Also in scope, always:** `reports/108-01-write-safety.md`, written from
`reports/TEMPLATE.md`, Part 1 only.

**Do not modify:** `src/campaign_logger/models.py` (no length constraint goes on
a model: see Conventions), existing tests, `tests/live_guard.py`,
`tests/live_sandbox.py`, `tests/conftest.py`, dependency manifests, CI
configuration, `AGENTS.md`, any plan or prompt file. Tool descriptions and
parameter renames are unit 02's: leave existing descriptions alone, and give the
new tag parameters plain `Field` descriptions.

# Conventions

**Read `AGENTS.md` first.** Line length 140, ruff, pyright, Python 3.14,
`requests-mock` for HTTP, `click.testing.CliRunner` for the CLI.

- **The effective limits** are the lower of the tested and the documented value
  (#107, 2026-11-19 comment). Tested: log entry and player-log entry `raw-text`
  2,500; log and player-log `title` 100, `description` 1,000; page `raw-text`
  250,000, `raw-public` 25,000, `raw-summary` 2,500, `tag-value` 250,
  `tag-symbol` exactly 1. Documented only: campaign `title` 100, `description`
  1,000. Length is `len(text)`: the API counts code points.
- **Validate writes only, in `LoggerClient`.** Pydantic validates reads and
  writes on the same field, and a read-side constraint turns unexpected server
  data into a client crash. That is why `maxItems: 25` was not enforced in #90.
- **Raise, never clip.** A tool that cut text to fit is what lost the endings of
  two real entries (#107, 2026-11-20 comment). The error is a `ValueError`
  subclass whose message names the field, the limit and the length supplied. For
  log-entry text it also says to split the scene into several entries.
- **`split_for_log_entries(text, limit=…)`** backs off to the last line break at
  or under the limit, like the importer whose five entries in #107 ended exactly
  on a line boundary. If one line alone is over the limit, it splits that line
  at the last whitespace, and as a last resort at the limit. Joining the pieces
  back must reproduce the input exactly.
- **Tags.** Send `tag-symbol` and `tag-value` through `write_payload`, with
  kebab-case keys (#75). An unknown symbol (not in `TAG_TYPES`) is a warning
  through `logging`, not an error, because #97 asks whether the table is even
  campaign-wide. Do not send `tag-value-case-insensitive` unless owner check A
  says it is needed.
- **The swagger snapshot.** Commit the `maxLength` values from
  `/swagger/v3/swagger.json` on the staging host as a small JSON fixture,
  recording where they came from and the date. A test asserts the constants
  equal it. If you can't fetch the swagger, build the fixture from the
  "documented" column of #107's table, and say so in the fixture and the report.
- **The live test** is marked so that it runs only with `--run-live-write`, and
  uses the existing sandbox guards and ledger (`tests/live_sandbox.py`). For log
  entry and page `raw-text` it shows that the limit is accepted and limit + 1 is
  refused by the client before any request is made. The server's own answer is
  already recorded in #107; don't re-test it.
- **Docs.** In `docs/data-model.md`, add the limits table and say that "one log
  entry per scene" is enforced by the database, not just a style. In
  `docs/api-observations-for-campaign-logger.md`, the `500 DbUpdateException`
  for over-length log-type writes should be recorded: check whether it already
  is, and add it only if not.

# Acceptance criteria

- [ ] `tox -e check` passes
- [ ] `tox -e py314-cover` passes, including the coverage floor
- [ ] for every `LoggerClient` write method that sends text, a test shows text
  of limit + 1 raises the length error and no request is made (`requests-mock`
  records no call), and text exactly at the limit is sent
- [ ] a test shows the error message contains the field name, the limit and the
  supplied length, and for log entries the word "split"
- [ ] a test over several inputs (including a single line longer than the limit)
  shows `split_for_log_entries` pieces join back to the input and none exceeds
  the limit
- [ ] a test shows `tag-symbol` and `tag-value` in the POST and PATCH bodies,
  and that a 2-character symbol and a 251-character value are refused before
  sending
- [ ] a `CliRunner` test shows `page create --tag-symbol @ --tag-value X` sends
  both
- [ ] a test shows an MCP write tool given over-length text returns an error
  naming the field and the limit
- [ ] a test asserts the limit constants equal the swagger snapshot fixture
- [ ] the live test exists and is skipped without `--run-live-write`
- [ ] the report contains the verbatim output of every check above, as text

# Anti-goals

No new dependencies. No constraint on a model field. No clipping anywhere. Do
not change how credentials are read or sent. Do not reword existing tool
descriptions (unit 02). Do not claim owner check A passed: say in the PR
description that it is waiting on the owner.

# Before you finish

Run the checks, write the report, then rerun `tox -e check` so the report is
formatted too.

# Test integrity

Do not modify or delete existing tests. New tests only.

# Answering questions

Put questions in the PR description.

# PR description

Name `plan 108, unit 01`, say what changed, what you were unsure of, and that
owner check A is outstanding, with the exact command for the owner to run.
