---
plan:
unit:
name: pr-127-masking-fix
author: claude
session: https://claude.ai/code/session_01EQrwqVkL8HyKKGSPxiaysb
pr: 127
opened: 2026-12-08
---

# PR 127: edit log masking and failed writes

Follow-up to the review comment of 2026-12-08 on the pull request. The owner
asked for the fix and for tests that would have caught the defects.

## Changed

- Email addresses are masked in each string value and key before serialising,
  not in the finished JSON text.
- A failed log write names the edit on stderr without its content.
- Log files are created with mode `0600`.

## Verified

The new tests in `tests/test_mcp_tools.py` were run against the previous
`mcp_server.py` (46 failed) and against the fixed one (all passed). The earlier
tests missed the defects because they only masked an address preceded by a
space.

## Sensitive paths

`src/campaign_logger/mcp_server.py`.

## Uncertain

- A tool call still reports success when its record cannot be written.
- An address whose local part ends in a combining accent (decomposed Unicode) is
  not matched.
