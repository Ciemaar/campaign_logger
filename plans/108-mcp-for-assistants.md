---
id: 108
issues: [108, 175, 107, 125, 126, 105, 122, 124, 123]
title: Make the MCP server safe and easy for an assistant to use
status: draft
created: 2026-11-30
updated: 2026-11-30
units:
  - name: write-safety
    assignee: claude   # Jules is shut down (#155); every unit is worked in-session, as in plan 167
    prompt: /prompts/108-01-write-safety.md
    report:
    pr:
    status: pending
    depends_on: []
  - name: tool-contract
    assignee: claude
    prompt: /prompts/108-02-tool-contract.md
    report:
    pr:
    status: blocked   # waits for 01: the descriptions and instructions state 01's limits and tag parameters
    depends_on: [write-safety]
  - name: find
    assignee: claude
    prompt: /prompts/108-03-find.md
    report:
    pr:
    status: blocked   # waits for 02: new tools follow 02's names and must pass its description test
    depends_on: [tool-contract]
  - name: backlinks
    assignee: claude
    prompt: /prompts/108-04-backlinks.md
    report:
    pr:
    status: blocked   # waits for 03, whose tag-reference parsing and campaign scan it reuses
    depends_on: [find]
  - name: partial-edits
    assignee: claude
    prompt: /prompts/108-05-partial-edits.md
    report:
    pr:
    status: blocked   # waits for 01 (limits) and 02 (names, description test)
    depends_on: [write-safety, tool-contract]
  - name: prompts
    assignee: claude
    prompt:           # written after owner check B (the Claude Desktop spike) says how prompts surface
    report:
    pr:
    status: blocked
    depends_on: [tool-contract, find]
  - name: desktop-bundle
    assignee: claude
    prompt:           # written after owner check B and the credential decision in plan 40 (#156)
    report:
    pr:
    status: blocked
    depends_on: [prompts]
---

# 108 — Make the MCP server safe and easy for an assistant to use

## Intent

The MCP server gives an assistant 24 tools, a one-line description for each, and
nothing else. An assistant learns the data model by getting it wrong. Long log
entries fail with an opaque `500` (#107). Pages are always created untagged, so
they have no kind and no name (#175). There is no way to find a page by its name
(#122), filter a listing (#105), see what refers to a page (#124), or change one
line without resending the whole page (#123). Tool parameters are unclear
(#125), descriptions don't say what a write replaces (#126), and the server
sends no instructions (#108).

This plan fixes all of that in an order where each step makes the next one
cheaper to get right. Write safety comes first, because the guidance must state
the real limits. The tool contract (names, descriptions and instructions) comes
before new tools, so every new tool is held to it by a test. Prompts and the
Claude Desktop bundle come last, because they depend on what Claude Desktop
actually shows to the model, and nobody has checked that yet.

Primary client: **Claude Desktop**. Claude Code is secondary (#108).

## Current state

Checked against `upstream/main` `63b38ac` on 2026-11-30.

- `src/campaign_logger/mcp_server.py` — `create_mcp_server()` builds
  `MCPServer("campaign-logger")` with no `instructions`. It registers 12 read
  tools, plus 12 write tools when `read_only` is false. Every tool except
  `get_tag_types` has a description of 31–79 characters. The `require_logger`
  and `require_generator` decorators inject a `client` keyword, and that
  `client` parameter is published in **every** tool's input schema except
  `get_tag_types`.
  - Parameter names: `entry_id` is used for both log entries and pages;
    `generate_result` takes `target`.
  - `list_logs` takes no parameters. `list_log_entries` and
    `list_campaign_entries` filter only by parent id and do not sort.
- `src/campaign_logger/api.py` — `LoggerClient` write methods
  (`create_campaign_entry`, `update_campaign_entry`, `create_log_entry`,
  `update_log_entry`, and the campaign, log and player-log equivalents) send
  whatever they are given. Nothing checks lengths. `create_campaign_entry` sends
  only `raw-text` and `campaign-id`, and `update_campaign_entry` only
  `raw-text`, so no tag is ever written. `get_log_entries` and
  `get_campaign_entries` fetch every record and filter client-side (#76).
- `src/campaign_logger/models.py` — `CampaignEntry` carries `tag_symbol`,
  `tag_value`, `tag_value_case_insensitive`, `raw_text` and `raw_public`.
  `LogEntry` carries `ordering` and `created_on`. `BaseEntity` carries
  `revision`.
- `src/campaign_logger/tags.py` — `TAG_TYPES`, `TAG_NAMES` and `tag_name()`.
  Nothing parses `@"Name"` references in text.
- `src/campaign_logger/cli.py` — the `page` and `entry` groups each have
  `create` and `update`, with no tag options.
- No module holds the field limits. #107's 2026-11-19 comment has the measured
  table. Every tested limit equals the swagger's, and over-length log-type
  writes answer `500 DbUpdateException`.
- `docs/mcp-server.md` documents setup and the read-only default.
  `docs/data-model.md` does not state the limits.
- Five skills (`session-log`, `session-prep`, `npc-page`, `campaign-lint`,
  `rules-lookup`) exist only in one user's `~/.claude/skills/`, not in this
  repository. They name the current tools and parameters.

## Approach

**Seven units, folded down from about thirteen candidates.** #108 alone proposes
five stages, and the other eight issues each read as one or more units. I merged
pieces that edit the same code for the same reason, so that each unit is one
coherent pull request:

<!-- mdformat off -->

| unit              | covers                   | merged because                                                                                                                                                                                                               |
| ----------------- | ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 01 write-safety   | #107, #175               | Both change the write methods in `api.py` and the page write tools. The tag fields are two more limited fields (1 and 250), validated by the same check.                                                                     |
| 02 tool-contract  | #125, #126, #108 stage 1 | All three decide what the model is told. #126 explicitly splits facts between descriptions and `instructions`, which only works if one change writes both. The renames (#125) touch the same signatures as the descriptions. |
| 03 find           | #105 items 1–3, #122     | #122 says to "implement them together; they share the matching logic".                                                                                                                                                       |
| 04 backlinks      | #124                     | Its own parser and campaign scan. Kept apart because 03 plus 04 is too large for one review.                                                                                                                                 |
| 05 partial-edits  | #123                     | New write tools with their own experiment (stale-revision PATCH).                                                                                                                                                            |
| 06 prompts        | #108 stages 0 and 2      | The spike decides the form of the prompts. Its findings are recorded in the same PR.                                                                                                                                         |
| 07 desktop-bundle | #108 stage 3             | Depends on the spike and on plan 40's credential decision.                                                                                                                                                                   |

<!-- mdformat on -->

I considered and rejected two further merges. Putting 05 into 01 would double
the most sensitive diff in the plan. Putting 04 into 03 would give one review
three new tools, a parser and a scan.

**Order.** 01 → 02 → 03 → 04. 05 can go in any time after 02. 06 waits for owner
check B, and 07 waits for 06 and plan 40. All units are `claude` and worked
in-session, so in practice they run one after another; `depends_on` records the
real dependencies. Almost every unit edits `mcp_server.py`, so two open at once
will conflict. Open the next one only after the previous one merges.

**Decisions made here, so the prompts don't re-open them:**

- **Limits are validated on writes only**, in the `LoggerClient` write methods.
  Never on the models: a read-side constraint turns unexpected server data into
  a client crash (#90, #107). Over-length text **raises; it is never clipped**.
  Clipping is what lost the endings of two real entries (#107, 2026-11-20).
- **Renames land before release 0.1.0 if possible** (#183): `entry_id` becomes
  `page_id` on page tools and `log_entry_id` on log-entry tools, and
  `generate_result(target)` takes `generator`. No `id` aliases (#125). If 0.1.0
  ships first, the renames are a breaking change; the owner decides then.
- **Durable, data-model-wide facts go in `instructions`; per-tool facts go in
  descriptions** (#126). Every number in either one comes from the limits
  module, and a test enforces that.
- **The instructions claim only what has merged.** Tagging on create (unit 01)
  will be true when 02 lands. Bounded reads (#104) are not in this plan, so the
  instructions must not suggest them.
- **New lookup, search and backlink tools return ids, labels and snippets, never
  whole bodies,** so they don't add to #104's problem.
- **Partial edits change `raw_text` only**, matching `update_*` today.

## Units

### 01 — write-safety

- **Approach:** a new `src/campaign_logger/limits.py` holds the effective limits
  (#107 table) as named constants plus a table that maps each limit to a
  resource and attribute. `LoggerClient` write methods check every text field
  they send, before any request, and raise a `ValueError` subclass naming the
  field, the cap and the length supplied. For log-entry text, the message also
  says to split the scene. `split_for_log_entries(text, limit)` backs off to the
  last line break at or under the limit and never loses a character. Page create
  and update take `tag_symbol` and `tag_value`, sent as `tag-symbol` and
  `tag-value`. The symbol must be exactly 1 character and the value at most 250.
  An unknown symbol only warns. The CLI `page create`/`page update` commands and
  the MCP page write tools expose the tags. MCP write tools turn the length
  error into a `ToolError` with the same message. A snapshot of the swagger's
  `maxLength` values is committed as a test fixture and pins the constants. A
  `--run-live-write` test checks the boundary for log-entry and page text. The
  limits and the "one log entry per scene is enforced" rule go into
  `docs/data-model.md`.
- **Scope:** `limits.py` (new), `api.py`, `cli.py` (page tag options only),
  `mcp_server.py` (page write tools' tag parameters and error conversion only),
  new tests, `tests/fixtures/` (new snapshot), `docs/data-model.md`,
  `docs/api-observations-for-campaign-logger.md`.
- **Out of scope:** models' field constraints, tool descriptions and renames
  (02), any read path.
- **Acceptance criteria:** `tox -e check` and `tox -e py314-cover` pass. Tests
  show every write method refuses one-over-limit text without sending a request,
  and accepts text exactly at the limit. `split_for_log_entries` output joins
  back to the input, and no piece exceeds the limit. Tags reach the request
  body. Over-length text in an MCP write returns the field and limit. **Owner
  check A passes before merge.**
- **Depends on:** none

### 02 — tool-contract

- **Approach:** stop publishing `client` in tool schemas, while tools still
  receive it. Rename the parameters as decided above. Every id parameter gets a
  description that says where the id comes from. Rewrite every tool description
  to say what it returns or changes, replace-vs-append, the text format
  (Markdown with `@"Name"`-style references; see `get_tag_types`), any limit
  that applies, and which tool to call next. Build `instructions` from the
  limits module, following #108's draft, and pass it to `MCPServer`. Write tools
  are described in the instructions only when registered. Tests walk the tool
  list and the instructions text. `docs/mcp-server.md` records the tool names
  and what the instructions say.
- **Scope:** `mcp_server.py`, new tests, the parameter-name keyword arguments of
  existing calls in `tests/test_mcp_tools.py` and `tests/test_mcp.py` (nothing
  else in them), `docs/mcp-server.md`.
- **Out of scope:** new tools, `api.py`, the CLI.
- **Acceptance criteria:** `tox -e check` and `tox -e py314-cover` pass. A test
  shows no tool schema contains `client`, and every `*_id` parameter has a
  description. A test fails on any description under the agreed minimum length,
  and on any write tool that doesn't say whether it replaces, appends, creates
  or deletes. A test shows every number in the instructions is a constant in
  `limits.py`, the read-only server's instructions mention no write tool, and no
  configured credential value appears in them.
- **Depends on:** 01

### 03 — find

- **Approach:** `list_logs(campaign_id=None)` filters and shows each log's
  campaign. `list_log_entries` sorts oldest to newest by `ordering` and then
  `created_on`, shows the date, and takes a `since` date.
  `list_campaign_entries` filters by `tag_symbol` and by a case-insensitive name
  substring. `get_page_by_tag` takes a reference as it appears in text
  (`#"Eastland Mall"`) or a bare name with an optional symbol. It matches after
  casefolding and whitespace normalisation, and returns the page. No match is a
  `ToolError` naming up to five close names; several matches is a `ToolError`
  listing them. `search_entries(query, campaign_id, kinds)` does a
  case-insensitive substring search over pages and log entries, returning id,
  kind, label and a short snippet, with a result cap that it reports when hit.
  The parsing and matching helpers live in `tags.py`. Test once whether
  `filter[tag-value]` works server-side on staging and record the answer in
  `docs/api-observations-for-campaign-logger.md`. The implementation scans
  client-side either way (#76 is out of scope).
- **Scope:** `mcp_server.py`, `api.py` (listing filters only), `tags.py`, new
  tests, `docs/mcp-server.md`, `docs/api-observations-for-campaign-logger.md`.
- **Out of scope:** scoped routes (#76), compact `get_*` output (#104), writes.
- **Acceptance criteria:** `tox -e check` and `tox -e py314-cover` pass, with
  `requests-mock` tests asserting the URLs requested. Tests cover each filter,
  the sort order, no-match and multi-match lookups, a reference given with
  quotes, and a search that returns snippets without a full body.
- **Depends on:** 02

### 04 — backlinks

- **Approach:** `tags.py` gains `extract_references(text)`, returning each
  `<symbol>"<value>"` reference with its position.
  `get_tag_references(tag, campaign_id)` scans the campaign's pages (`raw_text`
  and `raw_public`) and its log entries. It returns id, kind, label, date for
  log entries, and a one-line snippet per reference, with no bodies. The
  reference syntax is pinned by tests. Unquoted single-word references are
  recognised only if the repository already documents that the application
  supports them; otherwise the PR records it as an open question.
- **Scope:** `tags.py`, `mcp_server.py`, new tests, `docs/mcp-server.md`.
- **Out of scope:** the lint pass (#106) that will reuse the extractor, and
  caching.
- **Acceptance criteria:** `tox -e check` and `tox -e py314-cover` pass. Tests
  over a fixture campaign cover a page referenced from a log entry, from another
  page, from `raw_public` only, and not at all.
- **Depends on:** 03

### 05 — partial-edits

- **Approach:** four write tools, registered only with `--write`:
  `append_to_page`, `replace_in_page`, `append_to_log_entry` and
  `replace_in_log_entry`. Each reads the current `raw_text`, applies the change,
  and writes it back through the 01 write methods, so the limits apply to the
  result. A replace fails unless `old` occurs exactly once. Test once on the
  sandbox whether a PATCH carrying a stale `revision` is rejected, and record
  the answer. If it is rejected, send the revision; if not, document the race
  with a web-UI edit in the tool descriptions.
- **Scope:** `mcp_server.py`, `api.py` (only if sending `revision` needs it),
  new tests, `docs/mcp-server.md`,
  `docs/api-observations-for-campaign-logger.md`.
- **Out of scope:** section-based patching, `raw_public` edits.
- **Acceptance criteria:** `tox -e check` and `tox -e py314-cover` pass. Tests
  show the PATCH body is the original text plus exactly the change. Replace
  fails at zero and at two matches. An append that would take a log entry over
  2,500 characters is refused, and the error states the resulting length.
- **Depends on:** 01, 02

### 06 — prompts (blocked)

- **Approach:** after owner check B, register MCP prompts `session_log`,
  `session_prep` and `npc_page`, with text kept in the repository. Record check
  B's findings in `docs/mcp-server.md`. A test asserts that every tool a prompt
  names is registered in the mode that prompt needs. `campaign_lint` waits for
  #106 and is not in this plan.
- **Depends on:** 02, 03, owner check B

### 07 — desktop-bundle (blocked)

- **Approach:** an `.mcpb` with `manifest.json`, `server.type: "uv"`, and
  `user_config` collecting the credentials with `sensitive: true`. CI builds it,
  so the manifest cannot rot. The prompt is written once check B is done and
  plan 40 (#156) has decided how bundle credentials relate to
  `~/.campaign_logger.json`.
- **Depends on:** 06, plan 40

## Owner checks

Things only a person at a UI can establish. Each one blocks only what it names.

- **A. Is a page tagged through the API linkable?** (blocks merging 01; #175)
  Create a page with unit 01's branch, for example
  `campaign-logger logger page create … --tag-symbol @ --tag-value "Test Person"`.
  In the Campaign Logger web UI, check three things: it shows its name, it
  appears under People, and `@"Test Person"` in a log entry links to it.
  - If it doesn't link, 01 also sends `tag-value-case-insensitive` and you
    re-check.
- **B. What does Claude Desktop show?** (blocks writing 06 and 07; #108 stage 0)
  With 02 merged, connect Claude Desktop and record:
  - whether the model and the user see the instructions;
  - whether a throwaway prompt is listed, and how it is invoked;
  - the largest tool result Desktop accepts, in whatever unit it states, and
    what happens at that limit.
- **C. Does the web UI clip a pasted log entry?** (optional, blocks nothing;
  #107) Paste about 3,000 characters into a new log entry and count what
  survives. The answer goes in `docs/api-observations-for-campaign-logger.md`.

## Sensitive paths

From `.claude/reference/local-conventions.md`. Every `claude` unit already
escalates to the owner, because a unit cannot be self-reviewed. This list says
which units are heavier.

- credential-handling code: `src/campaign_logger/api.py`,
  `src/campaign_logger/cli.py`, `src/campaign_logger/mcp_server.py` — touched by
  01, 02, 03 and 05. None of them may change how credentials are read, sent or
  stored.
- live-test guards: `tests/live_guard.py`, `tests/live_sandbox.py`,
  `tests/conftest.py` — 01's boundary test and the 03/05 experiments **use** the
  guards and must not modify them.
- dependency manifests (`pyproject.toml`, `uv.lock`) — no unit adds a
  dependency.
- CI configuration — only 07 may touch it, to build the bundle.
- the agents' own instruction files — none.

## Risks and unknowns

- **Open PRs on the same files.** #127 (edit audit log) adds a logging call to
  every MCP write tool. #186 and #188 (plan 167) touch `cli.py` and
  `docs/mcp-server.md`. Whichever merges second gets a conflict. Merging #127
  before 01 is simplest.
- **The renames break anything that uses the current names.** In particular the
  five user-level skills name `entry_id`. Their content moves into the
  repository in 06; until then, update them by hand after 02 merges.
- **`tag-value-case-insensitive`** may be what makes a reference link (#175).
  Owner check A decides.
- **A whole-campaign scan is slow on a large account** (03, 04). Listings fetch
  everything (#76). The cost is accepted here and stated in the tool
  descriptions.
- **Stale-revision behaviour is unknown** (05). If the API ignores `revision`, a
  partial edit can overwrite a concurrent web-UI edit. That gets documented, not
  prevented.
- **Claude Desktop may not surface instructions or prompts at all.** Then 06
  shrinks to what Desktop does show, and the instructions still serve Claude
  Code.
- **The swagger snapshot can only show drift when someone refreshes it.** The
  live test is the real check, and it runs only with `--run-live-write`.

## Not doing

- #104, bounded or compact reads of a large page. Linked from several of these
  issues, but separate. The instructions don't claim it.
- #108 stage 4, a Claude Code plugin. Optional in #108, and the target is Claude
  Desktop.
- the `campaign_lint` prompt, until #106 exists.
- #76, scoped related-resource routes. 03 and 04 scan client-side.
- `id` parameter aliases (#125 recommends against them).
- section-based patching and `raw_public` edits (#123).
- caching the backlink index (#124). Add it only if real use shows a need.
- MCP resources and serving skills over MCP, both declined in #108.

## Cost

**0 Jules sessions.** Jules is shut down (#155), so every unit is a `claude`
unit worked in-session, as plan 167 did. The live experiments in 01, 03 and 05
run against the staging sandbox through the #62 guards.

## Outcome

<!-- Fill in before archiving. Delete this comment. -->

- **Shipped:**
- **Dropped:**
- **Deviations:**
- **Prompt lessons:**
