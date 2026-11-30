---
plan: 108
unit:
name: plan-108-mcp-for-assistants
session: https://claude.ai/code/session_01EQrwqUYDb6sbjM6ZUmEL4w
pr: 190
iteration: 1
---

# Session prompt — plan 108, making the MCP server safe and easy for an assistant

User request (verbatim):
`use /agent-repo-workflow:plan to plan 1, 2, and 3.  Be sure to consider that all of these items might be best combined in one plan`

where 1, 2 and 3 were, from the preceding turn:

1. #175 + #107 — MCP writes that fail or lose data;
1. #108 — guidance for MCP clients (instructions, prompts, packaging);
1. #122–#126 and #105 — the MCP usability batch.

Added mid-session: "It seems like this plan will have a lot of units, once
ready, review to see if they can be combined."

Owner answers (2026-11-30):

- file the plan as **108**, the umbrella issue, not 175;
- **one plan** for all nine issues;
- **leave #104 out**.

Plan it as one plan with the fewest units that each stay one reviewable PR.
Every unit is `claude`, because Jules is shut down (#155). Record the things
only the owner can check at a UI as owner checks, not units. Branch, commit the
plan, the unit prompts and this session pair, open a draft PR, and comment on
every covered issue.
