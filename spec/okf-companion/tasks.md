---
status: approved
---

# Implementation Tasks: okf-companion

This document defines the implementation plan as a numbered checklist. Each task is linked to one or more acceptance criteria from [`requirements.md`](./requirements.md). The design is in [`design.md`](./design.md) and the stack in [`tech.md`](./tech.md).

The plugin depends on okf-core for parsing, rules, link resolution, ignore matching and fix planning. Tasks 2 to 6 need a released okf-core version, and each names the core modules it needs. Work that does not need okf-core (project setup, the scheduler, the index store, the user interface shell) can start first.

## Task List

### Milestone 1: Notes are checked and results are stored

Once this is done, the plugin checks changed notes in time slices and keeps one result per note in a rebuildable index.

- [ ] **TASK-1: Set up the project skeleton**
  - **Associated Acceptance Criteria**: `13.1`, `19.2`, `20.1`, `20.2`
  - **Concrete Steps**:
    1. Create the repository locally with the TypeScript strict configuration, esbuild bundling, pnpm with a pinned version, ESLint with `typescript-eslint` and the Obsidian rules, Prettier, and Vitest with coverage.
    2. Write the plugin manifest with `isDesktopOnly` set to false and the minimum app version chosen in `tech.md`.
    3. Add a build check that fails if the bundle imports a Node built-in module or contains a network call (`fetch`, `XMLHttpRequest`, `WebSocket`).
    4. Record the pinned OKF spec commit and the pinned reference validator commit in one place.
    5. Add a `NOTICE` file crediting the reference validator under Apache-2.0.

- [ ] **TASK-2: Depend on okf-core and add the vault port**
  - **Associated Acceptance Criteria**: none (integration scaffolding, exercised by the later tasks)
  - **Concrete Steps**:
    1. Add okf-core as a Git dependency pinned to a release tag, and record the tag.
    2. Define the `VaultPort` interface (list, read, atomic process, dot-file read and stat).
    3. Implement the Obsidian adapter over `app.vault` and `app.vault.adapter`.
    4. Implement an in-memory port for unit tests.
    5. Add a small test that the two ports behave the same for the cases the plugin relies on.

- [ ] **TASK-3: Load configuration, including ignore sources**
  - **Associated Acceptance Criteria**: `5.1`, `5.2`, `5.3`, `5.4`, `17.1`, `17.2`, `17.3`
  - **Concrete Steps**:
    1. Read `.okfignore` through the adapter, then the `okfignore` blocks of every `type: OKF Config` note in the configuration folder, in path order and then block order.
    2. Run the approved version 1 test vectors against okf-core's ignore matcher as part of this plugin's tests.
    3. Parse the other fenced configuration blocks and report an invalid block with its note and line while applying the valid ones.
    4. Re-resolve the configuration at startup, when the window regains focus, when a configuration note changes, and on a reload command, and invalidate the index records the change affects.
    5. Keep configuration notes in the normal check path so they are validated like any note.

- [ ] **TASK-4: Build the event queue and scheduler**
  - **Associated Acceptance Criteria**: `8.2`, `9.3`, `9.4`, `12.5`
  - **Concrete Steps**:
    1. Subscribe to create, modify, delete and rename events, file-open and layout-ready, writing nothing inside any event handler.
    2. De-duplicate queued paths and release each after its settle period (about one second for renames and moves, a configured debounce for saves).
    3. Run work in time slices that yield to the interface, with a concurrency cap and smaller slices on mobile.
    4. Support cancelling a job within one slice while keeping the index consistent.
    5. Write an event-order test proving no write happens between a rename event and the settle time.

- [ ] **TASK-5: Build the index store**
  - **Associated Acceptance Criteria**: `12.1`, `12.2`, `12.4`
  - **Concrete Steps**:
    1. Implement the note records, the reverse-link map and the folder roll-ups in IndexedDB, with a chunked JSON fallback.
    2. Re-check a note only when its size or modification time changed and its hash then differs, and invalidate records when the rule-set version or configuration changes.
    3. Re-check dependants for link findings only when a note changes.
    4. Rebuild the index when it is missing or corrupt, without changing any note.
    5. Test that restarting on an unchanged vault re-queues nothing and that deleting the index reproduces the same findings.

- [ ] **TASK-6: Run the checks and store the findings**
  - **Associated Acceptance Criteria**: `1.1`, `1.2`, `1.3`, `1.4`, `1.5`, `1.6`, `2.1`, `3.1`, `3.4`, `3.6`, `4.1`, `4.2`, `4.3`, `4.4`, `4.5`, `5.5`, `5.6`
  - **Concrete Steps**:
    1. Run okf-core's rule set over each queued note and store its findings, outbound links and bundle in the index.
    2. Skip ignored paths, template folders (except a folder's own folder note), dot-paths and the vault's configuration folder, while keeping them in the link resolution set.
    3. Count ignored paths and expose the count to every report.
    4. Add the optional strictness findings, labelled as strictness and off by default.
    5. Run the reference validator's fixtures through the plugin's check path and compare rule codes and severities.

### Milestone 2: Results can be seen and acted on

Once this is done, a user can run checks from the ribbon and the command palette and read the results in a report view and the status bar.

- [ ] **TASK-7: Build the report view and status bar**
  - **Associated Acceptance Criteria**: `10.1`, `10.2`, `10.3`, `10.4`
  - **Concrete Steps**:
    1. Show summary statistics, results grouped by folder or rule with errors first, a filter, the run log and the ignored-path count.
    2. Read roll-ups first and fetch a folder's notes a page at a time when it is expanded.
    3. Open the view from stored results with no scan and no note reads.
    4. Add the status-bar item for the active note and the vault total.
    5. Give every control an accessible label and follow Obsidian's interface text conventions.

- [ ] **TASK-8: Add the ribbon button, commands and settings**
  - **Associated Acceptance Criteria**: `11.1`, `11.2`, `11.3`
  - **Concrete Steps**:
    1. Add the ribbon button that runs the vault check.
    2. Register the commands: validate vault, validate note, plan fixes, generate index, add log entry, convert wikilinks, show bundle dependencies, reload configuration and cancel scan.
    3. Build the settings tab for rules and strictness, automatic-check behaviour and loudness, the type list, ignore sources, index and log options, the stamp actor, performance options and sub-bundle options.
    4. Provide generic presets (a strict OKF preset and a lenient one) and no preset of any one person's conventions.
    5. Apply settings changes without a restart and store no credential in the settings file.

- [ ] **TASK-9: Add the automatic checks**
  - **Associated Acceptance Criteria**: `9.1`, `9.2`
  - **Concrete Steps**:
    1. Warn when the user leaves a note whose `type` is empty, plus any other required fields the strictness settings add.
    2. Check a note after a save debounce.
    3. Catch up incrementally and silently at startup, showing only the status bar.
    4. Let the user choose a notice, the status bar only, or the report view for each trigger.
    5. Run the full scan from the ribbon in chunks with visible progress and cancellation.

### Milestone 3: Fixes can be planned, reviewed, applied and undone

Once this is done, a user can review a plan of fixes, apply the approved ones safely and undo a batch.

- [ ] **TASK-10: Build the applier**
  - **Associated Acceptance Criteria**: `2.2`, `2.3`, `2.4`, `2.5`, `6.3`, `6.4`, `6.5`
  - **Concrete Steps**:
    1. Apply a note's non-overlapping edits in one `vault.process` call.
    2. Recompute the note's hash inside the callback and return the text unchanged, reporting a conflict, when it differs from the plan.
    3. Re-parse the edited text and reject the edit unless it equals exactly the intended change.
    4. Keep the note's line endings and every unchanged byte.
    5. Apply in configured batch sizes, yielding between batches, and make a second application of the same plan change nothing.

- [ ] **TASK-11: Build the fix review flow**
  - **Associated Acceptance Criteria**: `6.1`, `6.2`, `6.6`, `13.3`
  - **Concrete Steps**:
    1. Ask okf-core to plan fixes and show the plan with before and after text, using the line diff library, without writing anything.
    2. Filter by rule, folder or note, and approve all or part of the plan.
    3. Mark ambiguous fixes "fix by hand" and exclude them from "apply all".
    4. Report counts of applied, skipped and conflicted, summing to the planned total.
    5. Make the review modal and report usable by touch.

- [ ] **TASK-12: Implement the fix set**
  - **Associated Acceptance Criteria**: `3.2`, `3.3`, `3.5`, `4.6`, `9.5`
  - **Concrete Steps**:
    1. Fill empty `type` and `description` values in place and keep the key's position, only where the user opts in.
    2. Normalise timestamps, quote ambiguous YAML values, and percent-encode link targets including parentheses.
    3. Never auto-correct a link whose case differs when two files differ only by case.
    4. Convert wikilinks to existing notes, and leave wikilinks to missing notes where the setting allows.
    5. Offer a `generated.by` stamp only when the user opts in, and add safe missing fields on save only when that setting is on.

- [ ] **TASK-13: Add the operation log and undo**
  - **Associated Acceptance Criteria**: `7.1`, `7.2`, `7.3`
  - **Concrete Steps**:
    1. Record each applied note's path, the hash before and after, and the replaced spans.
    2. Bound the log by size and age and drop the oldest entries first.
    3. Undo a batch by reversing the spans only where the note still matches its recorded result.
    4. List any note that changed since the batch as not undone.

### Milestone 4: Moves and renames are safe

Once this is done, moving a note never corrupts it, and links that stopped working under OKF's strict rules are reported.

- [ ] **TASK-14: Add rename and move safety**
  - **Associated Acceptance Criteria**: `8.1`, `8.3`, `8.4`
  - **Concrete Steps**:
    1. Queue the old and new paths on a rename or move, and check after the settle period or the next metadata change.
    2. Report links in a moved note that Obsidian's lenient resolution still finds but OKF's strict resolution does not, and plan fixes for them.
    3. Verify that links to the moved note elsewhere were updated and report any that were not.
    4. Add an automated test that moves notes with frontmatter and links repeatedly and checks that no file is corrupted.

### Milestone 5: Indexes and logs are generated

Once this is done, a user can generate and refresh `index.md` and `log.md` safely.

- [ ] **TASK-15: Generate index and log files**
  - **Associated Acceptance Criteria**: `15.1`, `15.2`, `15.3`, `15.4`, `15.5`, `19.3`
  - **Concrete Steps**:
    1. Produce an edit set for `index.md` and `log.md` and hand it to the applier.
    2. In additive mode, keep prose and add only missing entries. In rebuild mode, regenerate the listing.
    3. Keep the root index's frontmatter and write none in a subdirectory index.
    4. Write log entries under `YYYY-MM-DD` headings, newest first.
    5. Offer generation on note changes as an option, and never run it inside an event handler.
    6. Check that generated files contain only vault-relative paths.

### Milestone 6: Sub-bundles are understood

Once this is done, the plugin lists each sub-bundle's dependencies and reports what separating one would break.

- [ ] **TASK-16: Add bundles and dependencies**
  - **Associated Acceptance Criteria**: `14.1`, `14.2`, `14.3`, `14.4`
  - **Concrete Steps**:
    1. Recognise a sub-bundle by a root `index.md` with `okf_version`, or by a root listed in the configuration.
    2. List links that leave a sub-bundle as its dependencies.
    3. Add the portable-bundle setting that makes an undeclared outbound link a warning.
    4. Add the "separate this bundle" report with outbound and inbound links.
    5. Run index and log generation per bundle.

### Milestone 7: The plugin cooperates and scales

Once this is done, other plugins can use it, it coexists with sync and Git, and its scale results are measured.

- [ ] **TASK-17: Expose the versioned API**
  - **Associated Acceptance Criteria**: `16.1`, `16.2`, `16.3`
  - **Concrete Steps**:
    1. Expose `apiVersion: 0` with note state, note check, fix planning and a change subscription, and no method that writes.
    2. Write a test consumer that reads state, requests findings, plans fixes and receives a change event.
    3. Run the plugin's full test suite with no other plugin installed.

- [ ] **TASK-18: Coexist with sync, Git snapshots and other plugins**
  - **Associated Acceptance Criteria**: `18.1`, `18.2`, `18.3`
  - **Concrete Steps**:
    1. Skip a note the sync layer reports as open elsewhere, and list it, where that information exists.
    2. Tune batch sizes so a run of 200 fixes produces no more write bursts than the configured batch count.
    3. Test that two writers applying the same link fix leave one correct change and no error.

- [ ] **TASK-19: Measure scale and verify on a phone**
  - **Associated Acceptance Criteria**: `12.3`, `13.2`, `19.1`
  - **Concrete Steps**:
    1. Generate synthetic vaults of 4,000, 50,000 and 250,000 notes with okf-core's generator.
    2. Measure startup, incremental check time and memory, compare them with the goals, and record the results.
    3. Run the plugin on a phone or emulator against a 5,000-note vault and check, fix and undo from the plugin alone.
    4. Run with network access blocked and confirm that behaviour does not change.
    5. Tune the scheduler, batches and index based on the measurements.

- [ ] **TASK-20: Enforce coverage and the conformance gates**
  - **Associated Acceptance Criteria**: `20.3`, `20.4`
  - **Concrete Steps**:
    1. Configure coverage with thresholds of 70 percent overall and 90 percent on the rule integration and the applier.
    2. Add a repository scan that fails on real local paths, account names, hosts or secrets in any file.
    3. Make the coverage and scan gates part of the build.

- [ ] **TASK-21: Write the documentation and prepare for release**
  - **Associated Acceptance Criteria**: none (documentation and packaging)
  - **Concrete Steps**:
    1. Write the README, covering installation, the commands and the settings.
    2. Add the licence the maintainers choose and a changelog entry.
    3. Document the API for other plugins and the generic presets.
    4. Prepare the release through the project's release process.
