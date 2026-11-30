---
plan: 108
unit: 04
name: backlinks
repo: Ciemaar/campaign_logger
pr:
iteration: 1
---

# 108-04 backlinks — which pages and log entries refer to a given tag

Add `get_tag_references`. Given a tag such as `#"Eastland Mall"`, it lists every
page and log entry in a campaign that refers to it, each with a one-line
snippet, so an assistant can answer "what do we know about X" without fetching
every entry. Read issue
[#124](https://github.com/Ciemaar/campaign_logger/issues/124). Unit 03 must have
merged: if `tags.py` has no reference-parsing helper, stop and say so.

# Scope

**Modify only these files:**

- `src/campaign_logger/tags.py` — add `extract_references`
- `src/campaign_logger/mcp_server.py` — add the tool
- new test files under `tests/`
- `docs/mcp-server.md`

**Also in scope, always:** `reports/108-04-backlinks.md` (Part 1 only).

**Do not modify:** `api.py`, existing tests, dependency manifests, CI
configuration, `AGENTS.md`, plan or prompt files.

# Conventions

**Read `AGENTS.md` first.** Reuse unit 03's reference parsing and name matching
rather than writing a second version.

- **`extract_references(text)`** returns every `<symbol>"<value>"` reference in
  a body, with its symbol, value and position. It must also report symbols that
  are not in `TAG_TYPES` (#97). The lint pass in #106 will reuse it, so test it
  on its own.
- **Unquoted single-word references** (`@Alice`): recognise them only if the
  repository already documents that the application supports them. Check
  `docs/data-model.md` and the existing tests. If it doesn't, leave them
  unrecognised and record the question in the report and the PR description.
- **`get_tag_references(tag, campaign_id, tag_symbol=None)`** scans the
  campaign's pages (both `raw_text` and `raw_public`) and its log entries. Log
  entries belong to a campaign through their log. For each reference it returns
  id, kind, label, the date for a log entry, and a one-line snippet. Never
  return a body (#104). A page does not count as referring to itself.

# Acceptance criteria

- [ ] `tox -e check` passes
- [ ] `tox -e py314-cover` passes, including the coverage floor
- [ ] tests for `extract_references` cover a multi-word quoted value, two
  references on one line, a symbol not in `TAG_TYPES`, and text with none
- [ ] tests over a fixture campaign cover a page referenced from a log entry,
  from another page, from `raw_public` only, and not at all
- [ ] a test shows the output has snippets and not bodies
- [ ] the report contains the verbatim output of every check above, as text

# Anti-goals

No caching. No `referenced_in` field on `get_*`. No lint pass (#106).

# Before you finish

Run the checks, write the report, then rerun `tox -e check`.

# Test integrity

Do not modify or delete existing tests. New tests only.

# Answering questions

Put questions in the PR description.

# PR description

Name `plan 108, unit 04`, the reference syntax supported, the unquoted-reference
answer, and anything you were unsure of.
