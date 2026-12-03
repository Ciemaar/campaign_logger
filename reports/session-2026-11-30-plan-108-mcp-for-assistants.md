---
plan: 108
unit:
name: plan-108-mcp-for-assistants
prompt: /prompts/session-2026-11-30-plan-108-mcp-for-assistants.md
iteration: 1
author: claude
reviewer: Andy Fundinger
session: https://claude.ai/code/session_01EQrwqUYDb6sbjM6ZUmEL4w
pr: 190
verdict:
opened: 2026-11-30
reviewed:
partial:
---

# Report — plan-108-mcp-for-assistants

- **Diff:** plan, five unit prompts, session prompt and report
- **Prompt:** `/prompts/session-2026-11-30-plan-108-mcp-for-assistants.md`
- **Implemented by:** claude — **Verified by:** human (PR review)

______________________________________________________________________

## Part 1 — Implementation record

### What changed, and why

Adds plan 108, which covers nine issues (#108, #175, #107, #125, #126, #105,
#122, #124, #123) in seven units. It also adds prompts for the five units that
can be written now, and this session pair. Units 06 (prompts) and 07 (Claude
Desktop bundle) are `blocked` with no prompt, because their form depends on
owner check B: what Claude Desktop shows to the model.

The plan is one plan because almost every unit edits `mcp_server.py`. The limits
from #107 feed the tag validation (#175), the partial edits (#123), the
descriptions (#126) and the instructions (#108). And the descriptions and
instructions must describe the final set of tools.

The owner asked for the units to be combined where possible. About thirteen
candidate pieces became seven: #108's five stages plus the other issues. The
plan's *Approach* has the table of merges and the two merges I rejected.

Every unit is `claude`, because Jules is shut down (#155). I state this in the
plan's *Cost* section, as plan 167 does.

### Local checks at PR-open

<!-- mdformat off -->

| check                            | command                                                                                                          | result                 |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ---------------------- |
| markdown format of the new files | `mdformat --check --wrap 80` (mdformat 1.0.0, mdformat-gfm 1.0.0, mdformat-frontmatter 2.2.0: the set #189 pins) | see the PR description |
| lint, types, docs format         | `tox -e check`                                                                                                   | see the PR description |

<!-- mdformat on -->

The change adds markdown only; no code and no tests.

### Deviations from the prompt

None.

### Left undone

- Prompts for units 06 and 07, which are deliberately blocked.
- #108's Claude Code plugin stage. #104. Listed under *Not doing*.

### Uncertain about

- **The swagger snapshot in unit 01.** The swagger is not in the repository. The
  prompt says to fetch it from staging, or else to fall back to #107's
  documented column and say so.
- **Unit 02's minimum description length.** It is left to the implementer, with
  the constraint that it must fail today's one-liners.
- **The renames and release 0.1.0 (#183).** If 0.1.0 ships before unit 02, the
  renames break published names. The plan leaves that call to the owner.
- **Open PRs that overlap.** #127 (audit logging in every write tool), and #186
  and #188 (plan 167), touch the same files. The plan recommends merging #127
  before unit 01.
- **Whether unit 01 is still one comfortable review.** It covers limits, the
  split helper, tags across three layers, a fixture and a live test. If its diff
  runs long, the tags can move to a unit of their own.

______________________________________________________________________

## Part 2 — Independent verification

Claude wrote this plan, so there is no independent agent reviewer. Review
happens in the pull request's comments.
