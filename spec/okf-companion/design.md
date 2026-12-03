---
status: approved
---

# okf-companion Design

## Summary

okf-companion is an Obsidian plugin built as a thin adapter around okf-core. The adapter feeds vault events and file contents into a time-sliced scheduler. The scheduler runs okf-core's checks over only the notes that changed and stores one result per note in a persistent index. The interface reads results from the index: a report view, a status bar, and a fix review modal. Fixes are planned by okf-core as text edits, approved by the user, and applied by a small applier that verifies each note's hash and writes through `vault.process`. Nothing in the interactive path scans the whole vault.

This design builds on the approved [requirements](requirements.md) and [tech stack](tech.md). It replaces the earlier proposal that the requirements were drafted from. The surrounding context is in the [product definition](../okf-suite/product.md), the [suite architecture](../okf-suite/architecture.md) and the [shared contract](../../analysis/shared-contract/contract.md).

**Scope.** The plugin owns OKF validity and scale. It does not own review policy, status markers, staging, judge calls, permissions or memory. It works without okf-flow and knows nothing about policy.

## Architecture

```mermaid
flowchart LR
    subgraph Obsidian["Obsidian"]
        Vault["Vault API and adapter"]
        Cache["metadataCache"]
        Events["Vault and workspace events"]
    end
    subgraph Plugin["okf-companion"]
        Port["VaultPort adapter"]
        Queue["Event queue (settle and debounce)"]
        Sched["Scheduler (time slices)"]
        Config["Config loader"]
        Index["Index store"]
        Applier["Applier"]
        Oplog["Operation log"]
        Gen["Index and log generator"]
        API["API v0"]
        UI["Views, status bar, commands, settings"]
    end
    subgraph Core["okf-core (pure TypeScript)"]
        Parse["Frontmatter and link parsing"]
        Rules["Rules"]
        Ignore["Ignore matcher"]
        Planner["Fix planner"]
        Bundles["Bundle resolver"]
    end
    Events --> Queue --> Sched
    Vault --> Port
    Port --> Sched
    Config --> Sched
    Sched --> Parse --> Rules
    Ignore --> Sched
    Rules --> Index
    Index --> UI
    Index --> API
    Rules --> Planner --> UI
    UI --> Applier --> Port
    Applier --> Oplog
    Gen --> Applier
    Bundles --> Index
    Cache -. hint only .-> Queue
```

### Layers

- **VaultPort** is the plugin's only route to files. It lists markdown files, reads a note, stats a note, applies an edit through `vault.process`, and reads and writes dot-files and the plugin's folder through the adapter. okf-core never sees an Obsidian type, and tests replace the port with an in-memory vault.
- **Event queue** receives create, modify, delete and rename events, file-open and layout-ready. It never writes. It de-duplicates by path and releases a path to the scheduler after a settle period (about one second of quiet for renames and moves, a configured debounce for saves).
- **Scheduler** runs work in time slices, yielding to the interface between slices, with a concurrency cap. The slice length and batch sizes are smaller on mobile. A job can be cancelled, which stops it within one slice and leaves the index consistent.
- **Config loader** resolves one `Config` object from the plugin settings, `.okfignore`, and the `OKF Config` notes. It re-resolves when those sources change.
- **Index store** persists one record per note, folder roll-up counters, and the reverse-link map. It is rebuildable at any time.
- **Applier** is the only component that writes notes. The index and log generator, the fix flow and the wikilink converter all go through it.
- **Operation log** records enough about each applied batch to reverse it.
- **UI** reads from the index. Opening a view never triggers a scan.

### okf-core responsibilities

Parsing frontmatter and links, the rule set, ignore matching, fix planning, bundle recognition and dependency lists. The plugin never re-implements these. If the plugin needs a new behaviour in them, the change goes to okf-core.

## Key design decisions

### 1. One port for all file access
**What:** every read and write passes through `VaultPort`.
**Why:** REQ-13 forbids Node APIs, and REQ-20 needs fast tests. A port makes the same code run against Obsidian, an in-memory vault for unit tests, and the synthetic generator for scale tests.
**Alternatives:** calling `app.vault` directly across the plugin is shorter but untestable at scale and couples okf-core consumers to Obsidian types.

### 2. The index decides what to re-check
**What:** the index record for a note holds path, size, modification time, content hash (computed lazily), last findings, outbound link targets, bundle, and a rule-set version. A note is re-checked when its size or modification time changed, then its hash is compared and only a real content change causes work. A change to the rule set, the pinned spec version or the resolved configuration invalidates the records it affects.
**Why:** REQ-12.0.2 and 12.2 require no full scan at startup and re-checking only the changed note and its dependants.
**Alternatives:** hashing everything at startup is accurate but costs seconds at 100,000 notes and more on a phone. Trusting modification time alone is fast but misses sync tools that preserve it, which is why a hash settles doubt.

### 3. A reverse-link map for dependants
**What:** the index stores, per target path, the set of notes that link to it. When a note changes, its dependants (notes linking to it, and notes whose links resolve to it) are re-checked for link findings only, not for every rule.
**Why:** link findings depend on other notes. A rename or deletion changes results elsewhere (REQ-3, REQ-8.0.4, REQ-12.2).
**Alternatives:** recomputing links on demand needs a scan. Storing the reverse map in memory only is simple but is lost at restart and costly at a million notes, so it lives in the store.

### 4. Findings are stored per note, summarised by roll-ups
**What:** each record has its findings. The store also keeps per-folder counters by severity and by rule, updated incrementally when a record changes. The report view reads roll-ups first and fetches a folder's notes only when it is expanded, a page at a time.
**Why:** REQ-10.0.3 and acceptance criterion 10.2 need folder-level groups without building a full list.
**Alternatives:** computing the summary on open is simple but linear in vault size.

### 5. Writes are text edits applied under a hash check
**What:** okf-core's planner returns each fix as edits against the text it was planned from: start offset, end offset, replacement, and the hash of the whole note. The applier merges non-overlapping edits for one note into a single `vault.process` call. Inside the callback it recomputes the hash of the current text. If it differs, it returns the text unchanged and reports a conflict. Otherwise it applies the edits and checks that re-parsing the result yields exactly the intended change before returning it.
**Why:** REQ-2.0.3, 2.0.5 and 6.0.5 require minimal edits, a verified result, and conflict detection. `vault.process` is atomic read-modify-write, so the check and the write cannot be separated by another writer.
**Alternatives:** `processFrontMatter` re-serializes and is excluded. Reading, checking and then writing with separate calls leaves a gap in which another plugin or the sync layer can write.

### 6. Undo stores reversible spans, not whole notes
**What:** each applied note records its path, the hash before and after, and the replaced spans (the offsets and the original text of each span). Undo recomputes the note's hash and reverses the spans only if it equals the recorded "after" hash. The log has a configured size and age bound.
**Why:** REQ-7 needs undo without keeping every note in the log. Spans are small.
**Alternatives:** storing whole before-text is simpler but large. Relying on Git history alone is a backstop, not a feature.

### 7. Rename and move: observe, settle, then check
**What:** rename and move events only enqueue the new and old paths. After the settle period, or on the next metadata change for that note, the scheduler re-checks the note and its dependants. Link repair is planned like any fix and needs approval.
**Why:** REQ-8 and the known hazard that Obsidian rewrites links at cached offsets right after a rename, so writing during the event can corrupt the file.
**Alternatives:** fixing links inside the event is faster for the user but unsafe.

### 8. Configuration reloads, including dot-files
**What:** the config loader reads `.okfignore` through the adapter, and `OKF Config` notes through the vault. Dot-files raise no vault events, so the loader re-checks the dot-file's modification time at startup, when the window regains focus, and on a "reload configuration" command. A change to resolved configuration invalidates affected index records.
**Why:** REQ-5 and REQ-17 need the ignore sources and config notes to take effect without restart. The behaviour of vault events for dot-files is unverified, so the design does not depend on it.
**Alternatives:** watching only vault events would miss dot-file edits.

### 9. Ignored paths are skipped but stay resolvable
**What:** the ignore matcher is applied when the scheduler enumerates and when an event enters the queue. Ignored paths are still in the path set that link resolution uses, but have no findings and no fix plans. The report states how many were ignored.
**Why:** REQ-5.0.4 and 5.0.6, and the link requirement that a link to an ignored file is not broken.
**Alternatives:** removing ignored paths from the vault view would turn their links into false broken links.

### 10. Index and log generation reuse the applier
**What:** the generator produces an edit set for `index.md` or `log.md` and hands it to the applier. In additive mode it computes the set of missing entries from the index and inserts them without touching prose. In rebuild mode it replaces the listing region.
**Why:** REQ-15 needs idempotent, hash-checked writes that never run inside an event.
**Alternatives:** writing the files directly would skip conflict detection.

### 11. A small, read-mostly API
**What:** the plugin exposes an object with `apiVersion: 0` for other plugins. It returns note state and findings, checks a note, plans fixes and emits change events. It has no method that writes.
**Why:** REQ-16. A consumer applies changes through its own flow, or asks the user to apply a plan in the companion.
**Alternatives:** an API that applies changes would let two plugins race on the same note.

### 12. Offline by construction
**What:** the plugin's code contains no network call, and a lint rule and a bundle check forbid them.
**Why:** REQ-19.
**Alternatives:** relying on convention is weaker.

## Data model

```mermaid
erDiagram
    NOTE_RECORD ||--o{ FINDING : has
    NOTE_RECORD ||--o{ LINK_REF : "links out to"
    NOTE_RECORD }o--|| BUNDLE : "belongs to"
    FOLDER_ROLLUP ||--o{ NOTE_RECORD : summarises
    PLAN ||--|{ PLANNED_CHANGE : contains
    PLANNED_CHANGE ||--|{ EDIT : "is made of"
    APPLIED_BATCH ||--|{ APPLIED_NOTE : contains
    APPLIED_NOTE ||--|{ SPAN : records
    NOTE_RECORD {
        string path
        int size
        int mtime
        string hash
        string ruleSetVersion
        string bundleId
        bool ignored
    }
    FINDING {
        string code
        string severity
        int line
        string message
        string fixId
    }
    LINK_REF {
        string target
        string resolvedPath
        bool strictOk
    }
    PLANNED_CHANGE {
        string path
        string ruleCode
        string baseHash
        bool byHand
    }
    EDIT {
        int start
        int end
        string replacement
    }
    APPLIED_NOTE {
        string path
        string hashBefore
        string hashAfter
    }
    SPAN {
        int start
        string originalText
        string insertedText
    }
```

- **Index store:** note records, the reverse-link map (target path to linking paths), folder roll-ups, and the run history (time, scope, counts). IndexedDB object stores, with a chunked JSON fallback. Keyed by path.
- **Plans** live in memory while the review modal is open. They are not persisted, because a stale plan is worse than a new one.
- **Operation log** is persisted in plugin storage with a size and age bound.
- **Settings** use Obsidian's plugin data file. They hold no secrets and no index data.

## Interfaces

These are the boundaries other parts depend on. Names are illustrative, and the final signatures come with the tasks.

```ts
/** The plugin's only route to files. */
interface VaultPort {
  listMarkdown(): AsyncIterable<{ path: string; size: number; mtime: number }>;
  read(path: string): Promise<string>;
  /** Atomic read-modify-write. The callback receives current text and returns new text. */
  process(path: string, edit: (text: string) => string): Promise<void>;
  readDotFile(path: string): Promise<string | null>;
  statDotFile(path: string): Promise<{ mtime: number } | null>;
}

/** Results of checking one note. */
interface NoteCheck {
  path: string;
  hash: string;
  findings: Finding[];
  links: LinkRef[];
}

interface Finding {
  code: string;            // for example "W120"
  severity: "error" | "warning" | "info";
  line: number;
  message: string;
  fixId?: string;          // present when a fix exists
  byHand?: boolean;        // ambiguous: never applied automatically
}

/** One planned change to one note, as text edits against a known hash. */
interface PlannedChange {
  path: string;
  baseHash: string;
  ruleCode: string;
  edits: { start: number; end: number; replacement: string }[];
  byHand: boolean;
}

/** The versioned API exposed to other plugins. Read and plan only. */
interface OkfCompanionApi {
  readonly apiVersion: 0;
  getNoteState(path: string): Promise<NoteState | null>;
  checkNote(path: string): Promise<NoteCheck>;
  planFixes(scope: { paths?: string[]; folder?: string }): Promise<PlannedChange[]>;
  onChange(listener: (e: { path: string; state: NoteState }) => void): () => void;
}
```

**Commands** (REQ-11): validate vault, validate note, plan fixes for note or vault, generate index (folder or all), add log entry, convert wikilinks, show bundle dependencies, reload configuration, and cancel scan. **Ribbon:** one button for the vault check. **Settings:** the groups listed in REQ-11.0.3.

## Error handling and edge cases

| Case | Handling | Requirement |
|---|---|---|
| Malformed or duplicate-key frontmatter | Reported as an error. No fix is offered. | 2.1 |
| CRLF notes | The edit layer reads the note's line ending and uses it for inserted text. | 2.5 |
| Several candidates for a link | The finding is marked `byHand`. It is excluded from "apply all". | 3.3, 6.2 |
| Note changed between plan and apply | The hash check fails inside `process`. The note is skipped and listed as a conflict. | 6.3 |
| Edit would not parse to the intended change | The edit is rejected before any write. | 2.4 |
| Another plugin applied the same fix first | The hash differs. The note is skipped without error. | 18.2 |
| Rename during a scan or while a note is queued | The old path is dropped from the queue, and the new path is queued. | 8.2 |
| Invalid line in `.okfignore` or a config block | Message with source and line. The other lines still apply. | 5.4, 17.2 |
| Index missing, corrupt or from a different rule-set version | The affected records are discarded and rebuilt incrementally. No note is changed. | 12.4 |
| IndexedDB unavailable or evicted | The chunked JSON fallback is used, or the index is rebuilt. | 12.4, 13.2 |
| User cancels a scan | The scheduler stops within one slice. Partial results already stored are valid. | 9.3 |
| Typing in a note triggers checks | The debounce collapses them. At most one check per period. | 9.4 |
| Very large folders in the report | Roll-ups are shown first. Notes are fetched a page at a time. | 10.2 |
| A collaborator has a note open | Where the sync layer reports it, the applier skips the note and lists it. | 18.3 |
| Index or log region markers missing | Additive mode appends a new section. Rebuild mode asks before replacing. | 15.1, 15.2 |
| Undo after the note changed | The note is left alone and listed as not undone. | 7.2 |
| Unknown key, type or a broken link | Never an error. | 1.3, 3.6 |
| Network access blocked | No behaviour change, because none is used. | 19.1 |

## Traceability

| Requirement | Where it is designed |
|---|---|
| REQ-1 rule checks | Architecture (okf-core), decision 2 |
| REQ-2 frontmatter edits | Decision 5, error table |
| REQ-3 links | Decisions 3 and 7, okf-core |
| REQ-4 provenance fields | okf-core rules, decision 5 for stamp fixes |
| REQ-5 ignore | Decisions 8 and 9 |
| REQ-6 plan, review, apply | Decision 5, interfaces |
| REQ-7 undo | Decision 6, data model |
| REQ-8 rename and move | Decision 7, event queue |
| REQ-9 automatic checks | Event queue, scheduler, commands |
| REQ-10 report and status | Decision 4, UI |
| REQ-11 commands and settings | Interfaces, UI |
| REQ-12 scale | Decisions 2, 3 and 4, scheduler |
| REQ-13 desktop and mobile | Decision 1, scheduler, index fallback |
| REQ-14 bundles | Bundle resolver in okf-core, index field `bundleId` |
| REQ-15 index and log | Decision 10 |
| REQ-16 API | Decision 11, interfaces |
| REQ-17 configuration notes | Decision 8, config loader |
| REQ-18 coexistence | Decision 5, error table |
| REQ-19 offline | Decision 12 |
| REQ-20 conformance and testing | Decision 1, tech stack testing section |

Every requirement has a design home. Two points are explicitly deferred to okf-core's own design and are not decided here: the exact rule codes and messages, and the bundle root rules beyond requirement 14.0.1.

## Delivery order

The requirements record the release order. As design milestones: (1) validate note and vault, the report view and the status bar, with ignore; (2) plan, review and apply fixes, with undo; (3) rename safety and link repair; (4) index and log generation; (5) bundles; (6) the API; (7) scale tuning against the 250,000-note vault.

## Visual design application

No `design-system.md` or `art-bible.md` exists for this product, and the plugin uses Obsidian's own interface conventions and components, so there is nothing to reuse or adapt. The report view, fix review modal and settings follow Obsidian's built-in styles. This section is omitted for that reason.
