______________________________________________________________________

## plan: unit: name: pr-127-edit-log prompt: iteration: 1 author: jules, then claude # Jules opened the PR; Claude finished it after Jules shut down reviewer: claude session: https://claude.ai/code/session_01EQrwqUnkxAL1dkjU79igBi pr: 127 verdict: opened: 2026-12-02 reviewed: partial:

# Report — pr-127-edit-log

- **Diff:** `4 files changed, +351/-0` against `main` (CHANGELOG.rst,
  docs/mcp-server.md, src/campaign_logger/mcp_server.py,
  tests/test_mcp_tools.py); this report is a fifth file
- **Prompt:** none. The PR predates the plan workflow: Jules opened it from a
  task, and the owner's review comments of 2026-11-11 and 2026-11-29 are the
  specification.
- **Implemented by:** jules (first draft) and claude (review items, commit
  a43dd31) — **Verified by:** none independent (see Part 2)

______________________________________________________________________

## Part 1 — Implementation record

*Written by the implementing agent. This is a self-report: a statement of what
the author believes and intends, not evidence that any of it is true.*

This report is written late. It was due when the PR opened, and a43dd31 did not
add it.

### What changed, and why

MCP write tools (create, update, delete) now append one JSON line per call to a
rotating audit log, `~/.campaign_logger/mcp_edits.log`, so the owner can see
what an assistant changed. Each write tool calls
`EDIT_LOG.info(EDIT_MESSAGE, {...})` directly, and `JsonEditFormatter` turns the
record's dict into the JSON line, using the record's own UTC time. The logger is
set up only for a server that registers write tools, does not propagate to the
root logger, and replaces its handler if set up again. Every email address
anywhere in a record is written as `***@***.***`. The owner's requests are all
in: logging's own dict handling instead of a hand-made timestamp,
`requires-python` back to `>=3.14`, setup only when not read-only,
`propagate = False`, masking, and tests that read the log file.

### Criteria as claimed

<!-- mdformat off -->

| #   | criterion                                       | command run                                        | claimed result                             |
| --- | ----------------------------------------------- | -------------------------------------------------- | ------------------------------------------ |
| 1   | A write tool call produces one JSON line        | `tests/test_mcp_tools.py` (create, update, delete) | pass                                       |
| 2   | Email addresses are masked anywhere in a record | `tests/test_mcp_tools.py` (masking test)           | pass                                       |
| 3   | A read-only server writes no log                | `tests/test_mcp_tools.py` (read-only test)         | pass                                       |
| 4   | No test touches the real `~/.campaign_logger`   | autouse fixture sends the log to `tmp_path`        | `~/.campaign_logger/` absent after the run |

<!-- mdformat on -->

### Local checks at PR-open

Run on 2026-12-02 in a worktree of head `a43dd31` with current `main`
(`4756df2`) merged in. That merge was local only and is not on the branch. Not
CI.

<!-- mdformat off -->

| check  | command              | result                                                                              |
| ------ | -------------------- | ----------------------------------------------------------------------------------- |
| tests  | `tox -e py314-cover` | 522 passed, 12 skipped; total coverage 97.29% (gate 95%)                            |
| checks | `tox -e check`       | OK: `ruff check`, `ruff format --check`, `pyright` (0 errors), `mdformat`, `rstfmt` |

<!-- mdformat on -->

The earlier comment on the PR, written before the merge, reports the same suite
as 520 passed, 12 skipped.

### Deviations from the prompt

There is no prompt. The branch has the following history: five Jules commits, a
merge of `main` (889ec3f) and a43dd31. The merge was made before the review
items were applied, and did not conflict.

### Left undone

- `AUTHORS.rst` already acknowledges both Jules and Claude Code (checked on
  `main`), so this PR changes nothing there. An earlier comment on this PR said
  that acknowledgement was missing, and that was wrong.
- The PR is still a draft.
- Not re-measured in this run: the per-file coverage of `mcp_server.py` (an
  earlier comment states 100%).

### Uncertain about

- **Sensitive path:** the diff changes `src/campaign_logger/mcp_server.py`,
  which `.claude/reference/local-conventions.md` lists as credential-handling
  code. The change adds logging only. It is meant to leave credential handling
  alone, but a human should confirm. The log records what was edited, so its
  contents and the mask are the part to read closely.
- Masking is a pattern match for email addresses. It does not hide other
  personal data, such as player names, that may appear in an edited record.
- Rotation settings (size and backup count) came from Jules and were not
  revisited.

______________________________________________________________________

## Part 2 — Independent verification

Claude implemented the last round of changes, so there is no independent agent
reviewer. Review is in the PR comments.
