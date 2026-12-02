---
status: draft
---

# The existing ecosystem and what to take from it

Research 2026-12-02. Public pages and repositories only. Claims are from each project's own text unless noted, and nothing was run. Counts are as shown on the pages at the time.

## OKF-aware Obsidian plugins

| Plugin | Role | Mobile | Take | Leave |
|---|---|---|---|---|
| OKF Enforcer | Validator and fixer, OKF v0.3. Excluded folders, index generation, status bar, vault report, extension API | Yes | Closest core. Additive vs rebuild index modes. Batched queue with progress. Report grouped by folder with errors first | No general ignore patterns. Doesn't update links on rename |
| OKF Reviewer | Review panel and file-explorer markers | Yes | Tier badge, review-due flag, author colour, review dot, decoration toggle | No AI review flow. `processFrontMatter` for edits |
| OKF Wiki | MCP server serving bundles to agents. Drafts and approval | No | Draft-first writes, human-only review, snapshots and revert, no writes while typing, per-token limits | Desktop-only. Installs into agent config files |
| okvault | MCP and HTTP server, search, FAQ, bundle map, review queue | No | Knowledge-gap list (questions nobody answered), problem rings on a bundle map | Needs a separate binary. Conflicts with Obsidian Git |
| Frontmatter Operator | Bulk frontmatter edits, LLM field generator | Yes | Filter-then-act, snapshots with undo of the last 50, dry-run | `processFrontMatter`. Cloud-key handling |
| Gemini Helper | AI chat, workflows, RAG, OKF knowledge sources | Yes | See below | Key kept in plain settings |
| Stashpad | Capture-first outliner with OKF export | Yes | Composer-at-the-bottom capture, drill-in outline, Focus view | Alpha. Unaudited encryption |

Gaps across all of them: no gitignore-style ignore file, no OKF-aware rename repair, no agent write path that works on mobile, and nothing that connects review state, provenance and policy as one workflow.

## Agent harness references

**Vault Operator** (in-plugin agent, 83 tools, desktop-only, Apache-2.0):
- Fail-closed approvals with scopes (once, run, session, always), a permission centre listing every grant, and reset to default-deny.
- Checkpoints in a shadow repository outside the vault, taken before the first change to each file, with undo-all and diff review.
- Two gitignore-style files: one hides paths from the agent, one makes them read-only. It also honours Obsidian's own excluded files.
- A content-free operation log kept for 30 days, and skill scripts approved by hash.
- Gaps: no per-folder or per-actor write scopes, no notion of status or provenance, desktop-only.

**Gemini Helper**:
- Proposals as data (`propose_edit`, bulk proposals) with explicit apply or discard. Conflict handling when the note changed meanwhile is undocumented.
- Folder scope enforced in the tool executor, but explicit references, retrieval and MCP tools bypass it.
- A separate cheap model answers structured questions (boolean, score, choice, batch) with a timeout and no partial results.
- Lazy skill loading (only names and descriptions until read), OKF bundles injected as index only with on-demand documents capped at 20,000 characters, a per-response tool-call budget, and event triggers with glob filters.
- Gaps: edit history is in memory only, no recursion or re-entry guards, API key in plain settings.

## obsidian-skills (official Agent Skills for Obsidian, MIT)

Seven skills (Markdown, Bases, Canvas, CLI, headless sync, web clipping, templates) following the agentskills.io format, installable into many agents. The Markdown skill tells agents to use wikilinks for in-vault links, which OKF forbids (§6.1). The CLI skill tells agents to move files with the app's rename so links are updated, and warns about content escaping in long text. Our agent skill layers on top and overrides the link advice for OKF vaults.

## Sync and collaboration

Relay (CRDT multi-user sync for Obsidian) and self-hosted control planes for it:
- Syncs only while Obsidian runs. Edits on disk merge when it opens. Outside writes are picked up (events, then mtime and hash polling, with a 500 ms settle).
- Notes merge three-way with a conflict view. Frontmatter is mirrored into the CRDT. Canvas and other types follow separate paths.
- By default, only Markdown, canvas, bases and common media sync. "Unsupported" extensions don't sync unless a setting is on. Nothing in the code read excludes dot-paths, but listing and extension gating mean a dot-file probably won't sync. **Unverified.**
- The plugin exposes `getCurrentUser()`, `getUsers()` and change events, which can supply `human:<id>`.
- Whole-vault share plus sub-folder shares is untested and unclear in the code.
- Per-edit attribution is not confirmed. A Reader role makes a read-only token (verified in the control plane code read).
- Control-plane security notes for anyone self-hosting: invite keys have no expiry or use limit, tokens last an hour and aren't revoked, the defaults are plain `http`.

## Judge model

A hosted structured-decision model (yes/no, choice and score with probabilities, hosted only, own request schema, inexpensive, vendor benchmarks against an LLM consensus, 64k context). Good as a cheap triage tier. Not enough alone for source or continuity checks, and its data policy means opt-in per folder.

## The memory layer

Hindsight, GBrain and brain.md are compared in [brain-layer findings](../brain-layer/findings.md).

## Where each idea lands

| Idea | Component |
|---|---|
| Parsing, rules, link resolution, ignore matcher, fixtures | okf-core |
| Incremental scan, fix planning, rename safety, index and log generation | okf-companion |
| Review panel, status markers, needs-attention queue, policies, staging UX | okf-flow |
| Proposals, permissions, checkpoints, operation log, budgets, judge calls, memory adapters | okf-harness |
