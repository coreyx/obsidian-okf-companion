---
status: draft
---

# okf-companion: design

Draft 2026-12-02. A proposal for the OKF compliance and scale plugin. It is not yet derived through the requirements, tech and tasks documents, which follow once the maintainers approve this direction. It depends on [product](../okf-suite/product.md), the [suite architecture](../okf-suite/architecture.md) and the [shared contract](../../analysis/shared-contract/contract.md).

## Scope

**In:** parse and validate notes against OKF v0.3; report problems; plan, review and apply fixes; keep links valid across renames and moves; generate and refresh `index.md` and `log.md`; honour the ignore configuration; recognise sub-bundles; check provenance fields for conformance; expose a small API for okf-flow; scale to very large vaults.

**Out (belongs to okf-flow or the harness):** review policy, status markers, the review panel, staging and promotion, the needs-attention queue, judge calls, the agent skill, agent permissions, any memory layer.

The companion never needs okf-flow, and knows nothing about policy.

## Needs this design answers (traceability)

| Request | Where it is designed |
|---|---|
| Ribbon button that runs checks | Commands and UI |
| View of stats, results, warnings and a run log | Report view |
| Hooks and automatic checks (for example warn on leaving an untyped note) | Automatic checks |
| Fixes as plan, review, apply through Obsidian's file API | Fix pipeline |
| All TypeScript, no Python or external processes | Architecture |
| Desktop and mobile from the start | Architecture, Mobile |
| Independent repo, open-sourceable | Licensing and packaging |

## Architecture

```mermaid
flowchart LR
    subgraph Plugin["okf-companion"]
        Events["Event layer: vault, metadata cache, workspace"]
        Index["Scan index (persistent)"]
        Engine["Check engine (okf-core rules)"]
        Planner["Fix planner (okf-core)"]
        Apply["Applier: vault.process, batched"]
        UI["UI: report view, status bar, settings, commands"]
        API["API v0 for other plugins"]
    end
    Events --> Index --> Engine --> UI
    Engine --> Planner --> UI
    UI --> Apply
    Engine --> API
    Planner --> API
```

- **okf-core** supplies parsing, rules, link resolution, ignore matching and fix planning as pure TypeScript with no Obsidian or Node dependency. The plugin supplies the Obsidian adapter around it (file access through `app.vault`, `app.vault.adapter` for dot-files, `metadataCache`).
- **Event layer** subscribes to create, modify, delete and rename events, file-open and layout-ready. It never writes inside a rename event: it queues the note and writes after about one second of quiet, or on the next metadata change (lesson 1).
- **Scan index** stores, per note: path, content hash, modification time, the last result, outbound links and the bundle it belongs to. It lives in plugin storage (IndexedDB where available, otherwise plugin data) and is rebuildable. Only changed notes are re-checked.
- **Check engine** runs the rule set over an indexed note and returns findings with codes.
- **Fix planner** turns findings into planned changes. It never writes.
- **Applier** performs approved changes with `vault.process`, as targeted text edits, verifying each note still matches the planned content hash before writing, and in small batches (lesson 11).
- **API v0** is read-only plus planning: get a note's state, check a note, plan fixes, subscribe to changes. It is versioned so okf-flow can depend on it, and flow degrades gracefully without it.

## Rules

The rule set ports the reference validator's codes (`E002`, `W101`–`W126`, `I201`–`I205`) under Apache-2.0 with a NOTICE and credit. Rules follow v0.3 semantics:

- A note without a non-empty `type` is not a concept (warn). An empty `type` or `description` (`key:`, `""`, `''`, `~`, `null`, whitespace) counts as unset. No word is reserved as a placeholder.
- Frontmatter is a YAML 1.2 mapping between exact `---` lines. Duplicate keys and malformed blocks are errors. Never repaired by guessing.
- Links are only `[text](target)`. Targets resolve relative to the linking file, or from the root with a leading `/`. Case-sensitive. Reserved characters percent-encoded, including parentheses (`%28`, `%29`). Broken links are advisory.
- Wikilinks are not OKF links. A wikilink to an existing note can be converted (fix). A wikilink to a note that doesn't exist yet is allowed to stay (setting).
- Provenance: `generated.by` is an actor in a valid form. Timestamps are RFC 3339 with an offset, or a date. `verified` events have `by` and `at`. `status` is one of the three values. `stale_after` parses. `superseded_by` is a path and is meaningful only when deprecated. Unknown keys are never errors.
- Reserved files: `index.md` and `log.md` are not concepts. Subdirectory indexes have no frontmatter. Root index frontmatter is preserved.
- Optional strictness settings: a closed type list, required fields per type, a description word limit, required `generated`.
- Template folders (from the core Templates plugin and Templater) are skipped, except a folder's own folder note.
- Dot-paths are outside the bundle. The vault's config folder is always skipped.

## Fix pipeline

1. **Plan.** Findings become a plan: a list of changes per note with the rule that motivated each, shown as before and after.
2. **Review.** The user filters by rule, folder or note, previews diffs, and approves. Anything ambiguous (several possible link targets, case differences) is marked "fix by hand" and never guessed (lesson 4).
3. **Apply.** Batched, with hash verification. A mismatch is a conflict shown to the user, not overwritten. The result is reported, with counts of applied, skipped and conflicted.
4. **Undo.** Each applied batch is recorded in an operation log in plugin storage, with enough to reverse it while the note still matches. Vault history (Git snapshots, file recovery) is the backstop.

Fixes include: add missing `type`/`description` placeholders only where the user opts in, normalise timestamps, quote ambiguous YAML values, percent-encode link targets, repair or flag links that no longer resolve after a move, convert wikilinks, add `generated.by` stamps from a configured actor (opt-in), fill an empty value in place keeping its key, and migrate legacy keys.

Edits are text edits (lesson 5). A `processFrontMatter` call is never used, and the parsed result is checked to be exactly the intended change before writing.

## Rename and move safety

- Rename events are only observed, never written to. Affected notes are queued.
- After the move settles, links in the moved note that Obsidian kept working by its lenient rules but that fail OKF's strict resolution are reported and offered as fixes (lesson 2).
- Links to the moved note from elsewhere are normally updated by Obsidian. The companion verifies and reports any that weren't.

## Ignore

The ignore configuration is read through the vault adapter (dot-files aren't in `app.vault`) and from the visible `OKF Config` notes. Matching uses a pure-JS gitignore-style matcher from okf-core. Ignored files are skipped by checks and fixes but still exist, so links to them resolve and are not reported broken. Every report states how many paths were ignored, because what is checked is then no longer what every OKF reader sees.

## Bundles

- The vault root is a bundle. A subdirectory whose root `index.md` has `okf_version` is a sub-bundle.
- Links leaving a sub-bundle are listed as its dependencies, and shown as external when the sub-bundle is considered alone.
- A portable-bundle setting makes an undeclared outbound link a warning.
- A "separate this bundle" report lists outbound links (what it needs) and inbound links (what would break).
- Index and log generation work per bundle.

## Index and log generation

- Additive mode (default) keeps hand-written prose and adds missing entries. Rebuild mode regenerates the listing.
- Generation runs on request and, optionally, when notes change, never inside an event handler.
- `log.md` entries are date-headed (`YYYY-MM-DD`), newest first.
- The companion keeps the root index's frontmatter.

## Automatic checks

| Trigger | Default | Notes |
|---|---|---|
| Leaving a note | Warn if `type` is empty | Also covers other required fields per settings |
| Saving | Check the note | Debounced. Optionally add safe missing fields |
| Moving or renaming | Queue and check after quiet | Never inside the event |
| Startup | Incremental catch-up | Silent, status bar only |
| Manual | Full scan from the ribbon | Chunked, cancellable, with progress |

Loudness is a setting: a notice, the status bar only, or the report view.

## UI

- **Ribbon button** runs the full check. A status-bar item shows the active note's state and the vault total.
- **Report view** in the side panel: summary stats, results grouped by folder or rule, errors first, a filter, a log of past runs, and "ignored paths: N". It can be opened without running a scan.
- **Fix review modal** for the plan and diffs.
- **Settings:** rules and their strictness, automatic-check behaviour, the type list, ignore sources, index and log options, actor for stamps, performance options (batch size, scan chunking), and the sub-bundle settings.
- **Commands:** validate vault, validate note, plan fixes for note or vault, generate index (folder or all), add log entry, convert wikilinks, show bundle dependencies.
- Every message, button and heading follows Obsidian's UI conventions (sentence case, accessible labels).

## Performance and scale

- Startup does no full scan. The index loads, then only notes whose hash or modification time changed are re-queued.
- Scanning is chunked into small time slices that yield to the UI, with a concurrency cap, and can be cancelled.
- Results are stored per note, so the report view paginates rather than building one huge list.
- The report summarises at folder level first and expands on demand.
- Targets: first interaction under a second at 100,000 indexed notes, and incremental re-check of a changed note in tens of milliseconds. These are goals to be measured on the synthetic vaults, not promises.
- Very large, agent-heavy areas are meant to be sub-bundles ignored by live checks and audited by the command-line tool.

## Mobile

No Node APIs. The index uses IndexedDB where available. Scanning is chunked more conservatively on mobile, with smaller batches. The report view and fix review are touch-friendly. The command-line tool is not available, so the plugin must be able to do everything it does for a vault of typical mobile size.

## Interaction with other things

- **Sync layer:** writes are small text edits, so merges stay clean. The plugin avoids touching a note that a collaborator has open if the sync layer reports it, where it can.
- **Git snapshots:** batched writes avoid a flood of tiny commits.
- **okf-flow:** reads the companion's API. The companion never reads flow's data.
- **Other OKF plugins:** conflicts are possible if two plugins write the same fix. Fixes are idempotent and hash-checked, so a second writer finds a mismatch and skips.

## Testing

Full tier, so a real framework (for example Vitest) with coverage targets: 70–85% line coverage on new and changed code, higher on rule logic and the applier (data-integrity code). Fixtures come from the synthetic vault generator and from small hand-written cases for each rule. A throwaway test vault with made-up notes is used for in-app checks, never a real vault. Scale tests run the generator at 4,000, 50,000 and 250,000 notes. Performance numbers are recorded in the walkthrough.

## Licensing and packaging

The plugin is a new, independent repo. Code ported from the reference validator keeps its Apache-2.0 notice with a NOTICE file and credit. The plugin's own licence is for the maintainers to choose. Everything specific to one vault is a setting. Personal conventions ship only as an optional preset, if the user agrees.

## Risks

- Obsidian's performance at very large scale is unmeasured.
- The sync layer's behaviour with dot-files and nested shares is unverified.
- Rule drift against the reference validator. Mitigation: pin the spec and validator commit, and test against its own fixtures.
- Two plugins both offering fixes. Mitigation: the API and hash-checked, idempotent edits.

## Roadmap

1. MVP: validate note and vault, status bar, report view, plan-review-apply for the safe fixes, ignore, automatic leave-note warning.
2. Rename safety, link repair and wikilink conversion.
3. Index and log generation.
4. Bundles and dependencies.
5. API v0 for okf-flow.
6. Scale tuning against the 250,000-note vault.
