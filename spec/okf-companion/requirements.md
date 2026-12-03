---
status: approved
---

# Requirements Specification: okf-companion

## 1. Project Summary

okf-companion is the Obsidian plugin in the OKF suite that keeps a vault conformant with the Open Knowledge Format (OKF) v0.3. It checks notes against the specification's rules, shows what is wrong and where, and fixes problems through a plan, review and apply flow that never rewrites more than the intended change. It keeps links valid when notes move, generates and refreshes `index.md` and `log.md`, honours an ignore configuration, recognises sub-bundles, and checks provenance fields for conformance. It works on desktop and mobile, stays responsive on very large vaults by checking only what changed, and exposes a small versioned API for the workflow plugin.

This spec covers only OKF validity and scale. Review policy, status markers, staging and promotion, judge calls, agent permissions and any memory layer belong to other components of the suite. The plugin works alone and knows nothing about policy.

Every requirement below is derived from the [original design proposal](<https://github.com/coreyx/obsidian-okf-companion/blob/4ae793e04d7391e8f510c9f5c9c3b0ee02113c67/spec/okf-companion/design.md>) (superseded by the [design](design.md), which was written from these requirements), the [shared contract](../../analysis/shared-contract/contract.md) and the [OKF spec notes](../../analysis/okf-spec/findings.md), unless its Source line says it is new.

**Related documents**
- [Product](../okf-suite/product.md)
- [Suite architecture](../okf-suite/architecture.md)
- [Design](design.md)
- [Original design proposal, superseded](<https://github.com/coreyx/obsidian-okf-companion/blob/4ae793e04d7391e8f510c9f5c9c3b0ee02113c67/spec/okf-companion/design.md>)
- [Shared contract](../../analysis/shared-contract/contract.md)
- [OKF spec notes](../../analysis/okf-spec/findings.md)
- [Ecosystem research](../../analysis/ecosystem/findings.md)

## 2. Requirements (EARS Format)

Requirements use the Easy Approach to Requirements Syntax (EARS):
- **Ubiquitous**: The system shall <response>.
- **Event-Driven**: When <trigger>, the system shall <response>.
- **State-Driven**: While <precondition>, the system shall <response>.
- **Unwanted Behavior**: If <unwanted condition>, then the system shall <response>.
- **Optional Feature**: Where <feature is enabled>, the system shall <response>.

"The plugin" means okf-companion. "A note" means a Markdown file inside the vault that is not ignored and not a dot-path.

### REQ-1: Check notes against the OKF rules

**User Story**: As a vault owner, I want every note checked against the OKF v0.3 rules, so that I know what makes my vault non-conformant.

Source: derived from the original design proposal (Rules) and the OKF spec notes.

- **1.0.1 (Ubiquitous)**: The plugin shall check notes with the rule set ported from the reference validator at the pinned spec commit, reporting each finding with a rule code, a severity, the note path and a human-readable message.
- **1.0.2 (Ubiquitous)**: The plugin shall treat a note without a non-empty `type` as not a concept, and shall report it as a warning.
- **1.0.3 (Ubiquitous)**: The plugin shall treat an empty `type` or `description` (a missing value, `""`, `''`, `~`, `null` or whitespace only) as not set, and shall not reserve any word as a placeholder.
- **1.0.4 (Ubiquitous)**: The plugin shall never report an unknown key, an unknown type or a broken link as an error.
- **1.0.5 (State-Driven)**: While a note is `index.md` or `log.md`, the plugin shall treat it as a reserved file and not as a concept.
- **1.0.6 (Event-Driven)**: When the user checks a single note, the plugin shall return that note's findings without scanning other notes.
- **1.0.7 (Optional Feature)**: Where strictness settings are enabled (a closed type list, required fields per type, a description word limit, required `generated`), the plugin shall report violations of them as findings distinct from OKF conformance findings.

#### Acceptance Criteria
- **1.1**: Running the check on the reference validator's own fixtures produces the same rule codes and severities as the validator.
- **1.2**: A note with `type:` (empty) is reported once as a warning, and a note with `type: Guide` is not.
- **1.3**: A note containing an unknown extension key, an unknown type and a broken link produces no error-severity finding.
- **1.4**: `index.md` and `log.md` are never reported as missing a `type`.
- **1.5**: Checking one note touches no other note's index entry.
- **1.6**: With a closed type list enabled, a note whose type is not in the list produces a strictness finding that is labelled as such.

### REQ-2: Parse and edit frontmatter safely

**User Story**: As a vault owner, I want my frontmatter read exactly and edited minimally, so that no tool reshuffles or loses my keys.

Source: derived from the original design proposal (Rules, Fix pipeline) and the contract's principles.

- **2.0.1 (Ubiquitous)**: The plugin shall locate frontmatter as a block between exact `---` lines at the start of the file and parse it as a YAML 1.2 mapping.
- **2.0.2 (Unwanted Behavior)**: If frontmatter is malformed, unterminated or contains duplicate keys, then the plugin shall report an error and shall not attempt to repair it by guessing.
- **2.0.3 (Ubiquitous)**: The plugin shall change frontmatter only by targeted text edits that leave every unchanged value, comment, key order and unknown key byte-identical.
- **2.0.4 (Ubiquitous)**: The plugin shall not call Obsidian's `processFrontMatter` or re-serialize a whole block.
- **2.0.5 (Event-Driven)**: When the plugin prepares an edit, the plugin shall verify that parsing the edited text yields exactly the intended change before it is applied.
- **2.0.6 (Unwanted Behavior)**: If a note's line endings are CRLF, then the plugin shall preserve them in any text it writes.

#### Acceptance Criteria
- **2.1**: A note with a duplicate key produces an error and the plugin proposes no fix for it.
- **2.2**: Setting one key in a note changes only that line, and a byte-level diff of the file shows no other change.
- **2.3**: Filling an empty `type:` value keeps the key in its original position.
- **2.4**: An edit whose parsed result differs from the intended change is rejected before any write.
- **2.5**: A CRLF note remains entirely CRLF after an edit.

### REQ-3: Check and resolve links by OKF rules

**User Story**: As a vault owner, I want links checked the way OKF readers will resolve them, so that links that work in Obsidian also work elsewhere.

Source: derived from the original design proposal (Rules, Rename and move safety) and the OKF spec notes.

- **3.0.1 (Ubiquitous)**: The plugin shall treat only `[text](target)` and reference-style links as OKF links, and shall not treat wikilinks as OKF links.
- **3.0.2 (Ubiquitous)**: The plugin shall resolve a target relative to the linking file, or from the bundle root when it starts with `/`, matching case exactly.
- **3.0.3 (Ubiquitous)**: The plugin shall require reserved characters in link targets, including parentheses, to be percent-encoded (`%28`, `%29`).
- **3.0.4 (Ubiquitous)**: The plugin shall report a link whose target is a vault file that does not resolve under OKF's strict rules, even when Obsidian's lenient resolution still finds it.
- **3.0.5 (Unwanted Behavior)**: If a link target matches several candidate files, then the plugin shall mark the fix "fix by hand" and shall not choose one.
- **3.0.6 (Ubiquitous)**: The plugin shall not report a link to an ignored file as broken.
- **3.0.7 (Optional Feature)**: Where the setting allows it, the plugin shall leave a wikilink to a note that does not exist yet unreported.
- **3.0.8 (Ubiquitous)**: The plugin shall treat a link target that resolves outside the bundle root as external.

#### Acceptance Criteria
- **3.1**: `[x](Target.md)` in a note whose folder does not contain `Target.md` is reported, even if the note resolves in Obsidian by name.
- **3.2**: A target containing `(` is reported unless written as `%28`, and the fix writes `%28` and `%29`.
- **3.3**: A link whose case differs from the file name is reported and is not auto-corrected when two files differ only by case.
- **3.4**: A link to a file matched by an ignore rule is not reported as broken.
- **3.5**: `[[Existing]]` is offered as a convertible wikilink, and `[[Missing]]` is left alone when the setting is on.
- **3.6**: A link to `../../outside.md` that leaves the bundle is classed as external and is not a broken-link finding.

### REQ-4: Check provenance and lifecycle fields

**User Story**: As a vault owner, I want provenance and lifecycle fields checked, so that who or what wrote a note and how reliable it is stay trustworthy.

Source: derived from the original design proposal (Rules) and the contract (Actors and provenance).

- **4.0.1 (Ubiquitous)**: The plugin shall check that `generated.by` is a valid actor (`<producer>/<version>` or `<scheme>:<id>`), and that `generated.at` and each `verified[].at` are RFC 3339 date-times with an offset, or a date alone.
- **4.0.2 (Ubiquitous)**: The plugin shall check that each `verified` event has a `by` and an `at`.
- **4.0.3 (Ubiquitous)**: The plugin shall check that `status`, when present, is one of `draft`, `stable` or `deprecated`.
- **4.0.4 (Ubiquitous)**: The plugin shall check that `stale_after` parses and that `superseded_by` is a path and is meaningful only on a deprecated note.
- **4.0.5 (Ubiquitous)**: The plugin shall accept any extension key, and shall prefer `x-<producer>-<name>` names only as a recommendation.
- **4.0.6 (Optional Feature)**: Where a configured actor is set and the user opts in, the plugin shall offer a fix that adds a `generated.by` stamp from that actor.

#### Acceptance Criteria
- **4.1**: A `generated.at` of `2026-12-03T10:00:00` (no offset) is reported, and `2026-12-03T10:00:00+00:00` and `2026-12-03` are not.
- **4.2**: A `verified` entry without `at` is reported.
- **4.3**: `status: published` is reported, and an absent `status` is not.
- **4.4**: `superseded_by` on a note with no deprecated status produces the documented finding.
- **4.5**: A note with `x-foo-bar: 1` produces no finding.
- **4.6**: With the stamp setting off, no `generated.by` fix is ever proposed.

### REQ-5: Honour an ignore configuration

**User Story**: As a vault owner, I want templates, archives and bulk areas left out of checks, so that I see only findings that matter, and I want to know what was left out.

Source: derived from the original design proposal (Ignore) and the contract (Ignore).

- **5.0.1 (Ubiquitous)**: The plugin shall read ignore rules from a root `.okfignore` dot-file through the vault adapter, followed by the `okfignore` fenced blocks of every `type: OKF Config` note in the configuration folder, in path order and then block order, with the last matching rule winning.
- **5.0.2 (Ubiquitous)**: The plugin shall match ignore patterns using the approved gitignore subset, with `[` and `]` literal, case-sensitive matching, spaces-only trailing trimming, and NFC normalization of paths and patterns before matching.
- **5.0.3 (Ubiquitous)**: The plugin shall pass every case of the approved version 1 test vectors.
- **5.0.4 (Ubiquitous)**: The plugin shall not check or fix an ignored path, while still keeping it in the link index so links to it resolve.
- **5.0.5 (Unwanted Behavior)**: If an ignore line is invalid, then the plugin shall report it with its source and line number, skip only that line, and continue.
- **5.0.6 (Ubiquitous)**: The plugin shall state in every report and in the status display how many paths were ignored.
- **5.0.7 (Ubiquitous)**: The plugin shall not treat template folders configured in the core Templates plugin or Templater as notes, except a folder's own folder note.
- **5.0.8 (Ubiquitous)**: The plugin shall always skip the vault's configuration folder and every dot-path.

#### Acceptance Criteria
- **5.1**: Every case in the approved test vectors file produces its expected result.
- **5.2**: An NFD path against an NFC pattern, and the reverse, both match.
- **5.3**: A path under `Archive/**` is ignored, the folder `Archive` itself is not, and `!Archive/Keep.md` brings that file back.
- **5.4**: A malformed ignore line yields one message naming its file and line number, and later lines still apply.
- **5.5**: A report shows "ignored paths: N", and N equals the count of paths matched.
- **5.6**: A note in the Templates folder is never checked or fixed, and the folder note of that folder is checked.

### REQ-6: Plan, review and apply fixes

**User Story**: As a vault owner, I want to see every planned fix before it is applied, so that nothing changes without my approval.

Source: derived from the original design proposal (Fix pipeline).

- **6.0.1 (Event-Driven)**: When the user asks for fixes, the plugin shall produce a plan listing, for each note, the changes, the rule that motivated each, and the before and after text, without writing anything.
- **6.0.2 (Ubiquitous)**: The plugin shall let the user filter a plan by rule, folder or note and approve all or part of it.
- **6.0.3 (Ubiquitous)**: The plugin shall mark any ambiguous fix "fix by hand" and exclude it from automatic application.
- **6.0.4 (Event-Driven)**: When the user approves changes, the plugin shall apply them through `vault.process` as targeted text edits.
- **6.0.5 (Unwanted Behavior)**: If a note's content no longer matches the content hash recorded in the plan, then the plugin shall skip the note, report a conflict, and not overwrite it.
- **6.0.6 (Ubiquitous)**: The plugin shall apply changes in small batches and report the counts applied, skipped and conflicted.
- **6.0.7 (Ubiquitous)**: The plugin shall make each fix idempotent, so that applying it a second time changes nothing.

#### Acceptance Criteria
- **6.1**: Generating a plan for a vault changes no file, verified by comparing file hashes before and after.
- **6.2**: A fix for a link with two candidate targets appears as "fix by hand" and is not applied by "apply all".
- **6.3**: Editing a note between planning and applying produces a conflict entry, and the note keeps the user's edit.
- **6.4**: A run of 500 approved fixes writes in batches no larger than the configured batch size.
- **6.5**: Applying the same plan twice leaves the notes identical to the first application.
- **6.6**: The result summary shows applied, skipped and conflicted counts that sum to the planned total.

### REQ-7: Undo applied batches

**User Story**: As a vault owner, I want to reverse an applied batch of fixes, so that a wrong approval is cheap to undo.

Source: derived from the original design proposal (Fix pipeline, step 4).

- **7.0.1 (Ubiquitous)**: The plugin shall record each applied batch in an operation log in plugin storage, with enough information to reverse it while the note still matches.
- **7.0.2 (Event-Driven)**: When the user undoes a batch, the plugin shall restore each note whose content still matches the recorded result.
- **7.0.3 (Unwanted Behavior)**: If a note has changed since the batch, then the plugin shall leave it untouched and list it as not undone.
- **7.0.4 (Ubiquitous)**: The plugin shall keep note content out of the operation log beyond what undo needs, and shall bound the log's size.

#### Acceptance Criteria
- **7.1**: Applying then undoing a batch returns every unchanged-since note to its prior bytes.
- **7.2**: A note edited after the batch is not changed by undo and appears in the "not undone" list.
- **7.3**: The log has a configured maximum, and the oldest entries are dropped first.

### REQ-8: Keep links and notes safe across renames and moves

**User Story**: As a vault owner, I want moving a note never to corrupt it, so that reorganising my vault is safe.

Source: derived from the original design proposal (Rename and move safety).

- **8.0.1 (Ubiquitous)**: The plugin shall never write to a note inside a rename or move event handler.
- **8.0.2 (Event-Driven)**: When a note is renamed or moved, the plugin shall queue it and check it only after about one second of quiet or on the next metadata-cache change.
- **8.0.3 (Event-Driven)**: When a moved note's links worked under Obsidian's lenient resolution but fail OKF's strict resolution, the plugin shall report them and offer fixes.
- **8.0.4 (Ubiquitous)**: The plugin shall verify that links to a moved note elsewhere in the vault were updated, and report any that were not.

#### Acceptance Criteria
- **8.1**: Moving a note with frontmatter and links never leaves the file with a missing closing `---` or misplaced link text, in repeated automated moves.
- **8.2**: No plugin write occurs between the rename event and the settle time, verified by an event-order test.
- **8.3**: After moving `Dir/A.md` containing `[x](B.md)` to a folder without `B.md`, the plugin reports the link as non-resolving under OKF.
- **8.4**: A link from another note to the moved note that Obsidian failed to update is reported.

### REQ-9: Run automatic checks at the right moments

**User Story**: As a vault owner, I want light, timely checks as I work, so that problems are caught early without interrupting me.

Source: derived from the original design proposal (Automatic checks).

- **9.0.1 (Event-Driven)**: When the user leaves a note, the plugin shall warn if its `type` is empty, and shall also check other required fields when strictness settings require them.
- **9.0.2 (Event-Driven)**: When a note is saved, the plugin shall check it after a debounce.
- **9.0.3 (Event-Driven)**: When the plugin starts, the plugin shall catch up incrementally and silently, showing only the status bar.
- **9.0.4 (Ubiquitous)**: The plugin shall let the user choose, per trigger, whether the result appears as a notice, in the status bar only, or in the report view.
- **9.0.5 (Event-Driven)**: When the user starts a full scan from the ribbon, the plugin shall run it in chunks with visible progress and shall let the user cancel it.
- **9.0.6 (Optional Feature)**: Where the setting is on, the plugin shall add safe missing fields on save.

#### Acceptance Criteria
- **9.1**: Leaving a note with an empty `type` shows the configured kind of message, and leaving a typed note shows none.
- **9.2**: Starting Obsidian on an unchanged indexed vault runs no rule check and shows no notice.
- **9.3**: Cancelling a full scan stops work within one chunk and keeps the index consistent.
- **9.4**: Typing continuously in a note triggers at most one check per debounce period.
- **9.5**: With the "add safe fields" setting off, saving never edits the note.

### REQ-10: Show results in a report view and status bar

**User Story**: As a vault owner, I want a clear view of the vault's state and past runs, so that I can find and fix problems quickly.

Source: derived from the original design proposal (UI).

- **10.0.1 (Event-Driven)**: When the user opens the report view, the plugin shall show it without running a scan, using stored results.
- **10.0.2 (Ubiquitous)**: The plugin shall show summary statistics, results grouped by folder or by rule with errors first, a filter, a log of past runs, and the number of ignored paths.
- **10.0.3 (Ubiquitous)**: The plugin shall summarise results at folder level first and expand a folder on demand, paginating long lists.
- **10.0.4 (Ubiquitous)**: The plugin shall show the active note's state and the vault total in a status-bar item.
- **10.0.5 (Ubiquitous)**: The plugin shall follow Obsidian's interface conventions for text and give controls accessible labels.

#### Acceptance Criteria
- **10.1**: Opening the report view on a stored index shows the previous results without any file reads of notes.
- **10.2**: A vault with 100,000 notes opens the report view with folder-level groups and renders the first page without building the full list.
- **10.3**: The report lists past runs with their time, scope and counts.
- **10.4**: Every button and icon has an accessible label.

### REQ-11: Provide commands, a ribbon button and settings

**User Story**: As a vault owner, I want every action reachable from the command palette and the ribbon, and every behaviour adjustable, so that the plugin fits my vault.

Source: derived from the original design proposal (UI), and the original request for a ribbon button.

- **11.0.1 (Ubiquitous)**: The plugin shall provide a ribbon button that runs the vault check.
- **11.0.2 (Ubiquitous)**: The plugin shall provide commands to validate the vault, validate the active note, plan fixes for a note or the vault, generate an index for a folder or all, add a log entry, convert wikilinks, and show bundle dependencies.
- **11.0.3 (Ubiquitous)**: The plugin shall provide settings for rules and strictness, automatic-check behaviour and loudness, the type list, ignore sources, index and log options, the actor for stamps, performance options (batch size, scan chunking) and sub-bundle options.
- **11.0.4 (Ubiquitous)**: The plugin shall keep any credential in Obsidian's secret storage, and shall store no credential in its settings file.

#### Acceptance Criteria
- **11.1**: Each listed command appears in the command palette and runs.
- **11.2**: Changing a setting takes effect without restarting Obsidian.
- **11.3**: The plugin's settings file contains no secrets.

### REQ-12: Scale through an incremental index

**User Story**: As a vault owner with a large and growing vault, I want checks to stay fast, so that the plugin never makes my vault slow.

Source: derived from the original design proposal (Architecture, Performance and scale) and the contract (Scale by increments).

- **12.0.1 (Ubiquitous)**: The plugin shall keep a persistent, rebuildable index that stores, per note, the path, content hash, modification time, last result, outbound links and bundle.
- **12.0.2 (State-Driven)**: While the vault is unchanged since the index was written, the plugin shall do no full scan at startup and shall re-queue only notes whose hash or modification time changed.
- **12.0.3 (Ubiquitous)**: The plugin shall run scans in small time slices that yield to the interface, with a concurrency cap.
- **12.0.4 (Ubiquitous)**: The plugin shall store results per note so that views paginate instead of building one list.
- **12.0.5 (Ubiquitous)**: The plugin shall aim to respond to first interaction in under one second at 100,000 indexed notes and to re-check a changed note in tens of milliseconds, and shall record measured results rather than promise them. A vault of one million notes is a stretch goal that the plugin measures and reports on, not a requirement.
- **12.0.6 (Unwanted Behavior)**: If the index is missing or corrupt, then the plugin shall rebuild it without losing any note content.

#### Acceptance Criteria
- **12.1**: Restarting on an unchanged vault re-queues zero notes.
- **12.2**: Changing one note re-checks only that note and its dependants.
- **12.3**: On synthetic vaults of 4,000, 50,000 and 250,000 notes, startup time, incremental check time and memory use are measured and recorded, and compared with the goals above.
- **12.4**: Deleting the index and restarting rebuilds it and produces the same findings as before.
- **12.5**: Scanning never blocks the interface for longer than a configured slice length.

### REQ-13: Work on desktop and mobile

**User Story**: As a vault owner who works on a phone as well as a desktop, I want the plugin to work on both, so that I am not tied to one device.

Source: derived from the original design proposal (Mobile) and the original handoff decisions.

- **13.0.1 (Ubiquitous)**: The plugin shall use no Node-only APIs, and shall read and write only through the vault and adapter APIs.
- **13.0.2 (Ubiquitous)**: The plugin shall store its index in IndexedDB where available and in plugin data otherwise.
- **13.0.3 (State-Driven)**: While running on mobile, the plugin shall scan in smaller batches and chunks than on desktop.
- **13.0.4 (Ubiquitous)**: The plugin shall make the report view and fix review usable by touch.
- **13.0.5 (Ubiquitous)**: The plugin shall do on mobile everything it does on desktop for a vault of typical mobile size, without needing any external process.

#### Acceptance Criteria
- **13.1**: A static check of the built plugin finds no import of Node built-in modules.
- **13.2**: On a mobile device or emulator, a vault of 5,000 notes can be checked, fixed and undone from the plugin alone.
- **13.3**: On mobile, the report view and the fix review modal can be used without a mouse or keyboard.

### REQ-14: Recognise bundles and their dependencies

**User Story**: As a vault owner who nests bundles inside one vault, I want to know what each sub-bundle depends on and what separating it would break.

Source: derived from the original design proposal (Bundles) and the contract (Bundles).

- **14.0.1 (Ubiquitous)**: The plugin shall treat the vault root as a bundle, and a subdirectory as a sub-bundle when its root `index.md` has `okf_version` or when the configuration lists it as a sub-bundle root.
- **14.0.2 (Ubiquitous)**: The plugin shall list links that leave a sub-bundle as that sub-bundle's declared dependencies.
- **14.0.3 (Optional Feature)**: Where the portable-bundle setting is on, the plugin shall report an undeclared outbound link from a sub-bundle as a warning.
- **14.0.4 (Event-Driven)**: When the user asks for a "separate this bundle" report, the plugin shall list the outbound links the bundle needs and the inbound links that would break.
- **14.0.5 (Ubiquitous)**: The plugin shall run index and log generation per bundle.

#### Acceptance Criteria
- **14.1**: A subdirectory with a root `index.md` carrying `okf_version`, or one listed as a root in the configuration, is listed as a sub-bundle, and any other subdirectory is not.
- **14.2**: The dependency list of a sub-bundle equals the set of its links that resolve outside it.
- **14.3**: The separation report's inbound list equals the links from outside the bundle that target a path inside it.
- **14.4**: With portable mode on, an undeclared outbound link yields a warning, and with it off, none.

### REQ-15: Generate and refresh `index.md` and `log.md`

**User Story**: As a vault owner, I want indexes and logs maintained for me, so that OKF readers find my notes without my hand-editing listings.

Source: derived from the original design proposal (Index and log generation).

- **15.0.1 (Event-Driven)**: When the user asks to generate an index, the plugin shall create or update `index.md` for the chosen folder or bundle.
- **15.0.2 (State-Driven)**: While additive mode is selected, the plugin shall keep hand-written prose and add only missing entries.
- **15.0.3 (State-Driven)**: While rebuild mode is selected, the plugin shall regenerate the listing.
- **15.0.4 (Ubiquitous)**: The plugin shall keep the root index's existing frontmatter and shall write no frontmatter in a subdirectory index.
- **15.0.5 (Ubiquitous)**: The plugin shall write `log.md` entries under date headings (`YYYY-MM-DD`), newest first.
- **15.0.6 (Optional Feature)**: Where the setting is on, the plugin shall generate indexes when notes change, never inside an event handler.

#### Acceptance Criteria
- **15.1**: In additive mode, regenerating an index keeps all prose and adds only entries for new notes.
- **15.2**: In rebuild mode, the listing matches the folder's current notes and no stale entries remain.
- **15.3**: A root index with `okf_version` and `title` keeps both after generation.
- **15.4**: A log entry added today appears under today's date heading above older headings.
- **15.5**: Generation never writes during a rename or modify event.

### REQ-16: Expose a versioned API for the workflow plugin

**User Story**: As the author of the workflow plugin, I want to read note state and plan fixes through a stable API, so that the two plugins work together without being coupled.

Source: derived from the original design proposal (Architecture) and the contract (Components).

- **16.0.1 (Ubiquitous)**: The plugin shall expose a versioned, read-only-plus-planning API that returns a note's state, checks a note, plans fixes, and lets a consumer subscribe to changes.
- **16.0.2 (Ubiquitous)**: The plugin shall never read the workflow plugin's data.
- **16.0.3 (Unwanted Behavior)**: If the workflow plugin is absent, then the plugin shall work unchanged.
- **16.0.4 (Ubiquitous)**: The API shall not apply a change on a consumer's behalf.

#### Acceptance Criteria
- **16.1**: A test consumer can read the state of a note, request its findings, plan fixes and receive a change event.
- **16.2**: The plugin passes its full test suite with no other plugin installed.
- **16.3**: Calling any API method never modifies a file.

### REQ-17: Read configuration from visible notes

**User Story**: As a vault owner, I want configuration to live in notes that sync, search and edit on mobile, so that it works on every device.

Source: derived from the contract (Configuration).

- **17.0.1 (Ubiquitous)**: The plugin shall read configuration from notes with `type: OKF Config` in the configuration folder (default `OKF Config/`), parsing their fenced code blocks.
- **17.0.2 (Unwanted Behavior)**: If a configuration block is invalid, then the plugin shall show a message naming the note and line, and shall use the remaining valid configuration.
- **17.0.3 (Ubiquitous)**: The plugin shall treat a configuration note as an ordinary note for checking, so that it stays OKF-valid.
- **17.0.4 (Ubiquitous)**: The plugin shall keep anything needed on every device in a visible note and not only in a dot-file.

#### Acceptance Criteria
- **17.1**: An `okfignore` block in an `OKF Config` note takes effect and is merged after `.okfignore`.
- **17.2**: A malformed block produces one message with the note and line, and other blocks still apply.
- **17.3**: Configuration notes appear in the report if they violate a rule.

### REQ-18: Coexist with sync, Git and other plugins

**User Story**: As a vault owner, I want the plugin to write gently, so that it does not disturb sync, Git snapshots or other plugins.

Source: derived from the original design proposal (Interaction with other things).

- **18.0.1 (Ubiquitous)**: The plugin shall write only small text edits, so that a sync layer merges them cleanly.
- **18.0.2 (Optional Feature)**: Where the sync layer reports that a collaborator has a note open, the plugin shall avoid writing to that note.
- **18.0.3 (Ubiquitous)**: The plugin shall batch writes so that a snapshot routine does not see bursts of tiny commits.
- **18.0.4 (Unwanted Behavior)**: If another plugin applied the same fix first, then the plugin shall find a content mismatch and skip, without error.

#### Acceptance Criteria
- **18.1**: A batch of 200 fixes produces no more write bursts than the configured batch count.
- **18.2**: Two plugins applying the same link fix in sequence leave the note with one correct change.
- **18.3**: The plugin makes no write to a note that the sync layer reports as open elsewhere, where that report exists.

### REQ-19: Keep data private and the plugin offline

**User Story**: As a vault owner, I want my notes never to leave my machine through this plugin, so that I can use it on private vaults.

Source: new, from the product constraints.

- **19.0.1 (Ubiquitous)**: The plugin shall make no network requests and make no AI calls.
- **19.0.2 (Ubiquitous)**: The plugin shall store no note content outside the vault and its own plugin storage.
- **19.0.3 (Ubiquitous)**: The plugin shall write no real local path, account name or host to any file it generates.

#### Acceptance Criteria
- **19.1**: Running the plugin with network access blocked changes no behaviour.
- **19.2**: A static check of the built plugin finds no network calls.
- **19.3**: Generated indexes, logs and reports contain only vault-relative paths.

### REQ-20: Be conformant, testable and open-source ready

**User Story**: As a maintainer, I want the plugin's rules pinned to the specification and covered by tests, so that it can be trusted and shared.

Source: derived from the original design proposal (Testing, Licensing and packaging) and the testing standards.

- **20.0.1 (Ubiquitous)**: The plugin shall pin the OKF spec commit and the reference validator commit it follows.
- **20.0.2 (Ubiquitous)**: The plugin shall keep the Apache-2.0 notice and credit for any code ported from the reference validator, with a NOTICE file.
- **20.0.3 (Ubiquitous)**: The plugin shall be tested with a real test framework against the reference validator's fixtures, hand-written cases for each rule, and synthetic generated vaults, and shall report coverage.
- **20.0.4 (Ubiquitous)**: The plugin shall make everything specific to one vault a setting, and shall ship only generic presets, never one person's own conventions.
- **20.0.5 (Ubiquitous)**: The plugin shall use only synthetic, made-up notes in tests and in any fixture it ships.

#### Acceptance Criteria
- **20.1**: The repository records the pinned spec and validator commits in one place.
- **20.2**: The repository contains a NOTICE file crediting the reference validator.
- **20.3**: Line coverage on new and changed code is at least 70 percent, and on rule logic and the applier at least 90 percent.
- **20.4**: A scan of the repository finds no real vault content, path or account detail.

## 3. Decisions

Decided by the maintainers:
1. **Strictness defaults.** Every strictness setting is off by default.
2. **Stamps.** Adding a `generated.by` stamp is always opt-in.
3. **Performance targets.** The bar is 100,000 notes, then 250,000. A million is a stretch goal that is measured and reported.
4. **Sub-bundle roots.** A root is recognised by an `index.md` with `okf_version`, or by listing it in the configuration (requirement 14).
5. **Release order.** Validate and report, then fixes, rename safety, indexes, bundles, the API, and scale tuning.
6. **Personal conventions.** No personal preset ships. Only generic presets do (requirement 20).
