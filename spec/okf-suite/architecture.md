---
status: draft
---

# OKF suite: architecture

Draft 2026-12-02. Defines how the components fit together, and the order to build them. Component designs are in their own documents. The files and fields that connect them are in the [shared contract](../../analysis/shared-contract/contract.md).

## Related documents

- [Product](product.md)
- [Companion plugin design](../okf-companion/design.md)

## Should the workflow be a separate plugin? Yes.

okf-companion's job is OKF itself: is the vault conformant, and can it be repaired safely. Review policy, staging, promotion, status visuals, judges and the agent skill are workflow and provenance concerns, and they change more often and on a different cadence. Splitting gives:

- A companion that stays small, focused and publishable to the community on its own.
- A flow plugin that can ship profiles and policies without touching the checks.
- Clean ownership: the companion owns **what is valid**, flow owns **what state a note is in and who may change it**.
- Independence: each works without the other. Flow degrades to a lighter mode without the companion's API, and the companion has no knowledge of policy.

The seam is the file format plus a small versioned API from the companion (read-only index, check a note, plan fixes, change events). Both depend on okf-core for parsing and rules, so there is one implementation of "what the notes say".

## Topology

```mermaid
flowchart TB
    subgraph Devices["Devices"]
        Obs["Obsidian: okf-companion + okf-flow"]
        Mob["Mobile Obsidian: same plugins"]
    end
    Vault[("Vault: OKF notes and config notes")]
    Sync["Sync layer (CRDT, with collaborators on selected folders)"]
    Git["Git snapshots (single committer)"]
    subgraph Ext["Outside Obsidian"]
        Agents["Agents and orchestrators"]
        Harness["okf-harness"]
        Judge["Judge tiers: cheap hosted or local, reasoning model"]
        Mem["Memory adapters: facts, page index, plain"]
        CLI["Command-line tools (bulk audit and repair)"]
    end
    Core["okf-core (shared library)"]

    Obs --- Vault
    Mob --- Vault
    Vault --- Sync
    Vault --- Git
    Agents -->|write directly| Vault
    Agents -->|guarded path| Harness
    Harness -->|proposals, approved writes| Vault
    Harness --> Judge
    Harness --> Mem
    Mem -.->|recall, citing note paths| Agents
    CLI --- Vault
    Core -.-> Obs
    Core -.-> Harness
    Core -.-> CLI
```

## Data flow: an agent note from creation to memory

1. **Create.** An agent writes a note, directly into the vault (in place or in a staging area) or through the harness. It stamps `generated.by`, `x-okfs-origin` and `status: draft` per the agent skill.
2. **Check.** The companion validates it live (structure, links, types). The harness may run source and continuity checks through the judge tiers and record the results.
3. **Queue.** Flow places it in the needs-attention queue according to the folder's profile. Under `yolo` it skips review. Under `canon` it can't skip.
4. **Review.** A person reads it with the check results, approves or rejects. Approval appends a `verified` event, sets `status` and stage, and, in staging mode, moves it. A later change lowers the trust tier automatically.
5. **Eligibility.** Only notes that policy marks eligible (approved, not draft, not staged, not ignored) are offered to a memory adapter or to collaborators.
6. **Recall.** Agents query the memory layer through the harness, receive results with note paths, and open the notes.

## Ownership of state

| State | Lives in | Written by |
|---|---|---|
| Note content and provenance | The note's frontmatter and body | Anyone (humans, agents, plugins), by targeted edits |
| Configuration (ignore, policy, profiles) | Visible `OKF Config` notes | The vault's maintainers, through flow's editor or by hand |
| Check results, latest per check | `x-okfs-checks` in the note | The harness or flow |
| Check history, proposals, operation log | Append-only log outside the note files | The harness |
| Scan index | Plugin storage, derived and rebuildable | okf-companion |
| Memory layer data | Its own database, derived from eligible notes | The memory adapter |
| History and rollback | Git snapshots (vault) and checkpoints (harness) | Git routine, harness |

Anything outside the vault is a derived or auxiliary copy and can be rebuilt from the vault.

## Scale strategy

- **Incremental by default.** An index of path, content hash, modification time and last result means only changed notes are re-checked. Obsidian's metadata cache supplies parsed frontmatter and links so the plugin doesn't re-read files.
- **Review by exception.** The queue ranks and groups work (by project, by problem, by policy), and policies decide how much needs a person.
- **Bulk off the interactive path.** The command-line tool performs full audits and mass repairs. The plugin shows their results.
- **Segregate bulk.** Agent-heavy, high-volume areas can be separate sub-bundles, ignored by live checks by default. Their notes enter the main flow only when promoted.
- **Measure early.** A synthetic vault generator builds test vaults at 4,000, 50,000 and 250,000 notes. A million-note vault in one Obsidian instance is untested and is treated as a risk, not a given.
- **Batching.** Writes happen in small batches, so sync and Git snapshots absorb them without bursts of conflicts.

## Security and privacy

- Plugins declare permissions and audit. The harness enforces for agents. Sync-layer roles enforce for collaborators.
- Judge and AI calls are opt-in per folder. The destination is shown before text is sent. Ignored and canon-private paths are never sent.
- Keys use Obsidian's secret storage in the plugins, and the host's secret mechanism in the harness.
- A hosted judge or memory service only ever sees notes the policy marks eligible and the user has allowed for that folder.

## Failure modes

| Failure | Behaviour |
|---|---|
| Model server asleep or unreachable | The harness wakes it if configured, waits and retries. Queued checks stay "pending". A retain or check that might have landed is checked before retrying |
| Sync conflict on a note | The sync layer's three-way merge applies. The plugins avoid whole-file rewrites to keep conflicts rare |
| An agent writes outside its permission | Detected by the companion and flow (attribution plus policy). Enforced only if it went through the harness |
| Memory layer down or replaced | Agents fall back to the plain backend (OKF indexes plus search). Nothing in the vault depends on it |
| A proposal's target changed | The proposal is refused or re-diffed (hash check) |

## Build order

1. **okf-core**: parser, rule set (a port of the reference validator), link resolver, ignore matcher, config schemas, test-vault generator. Everything else depends on it.
2. **okf-companion MVP**: checks, status bar, report view, plan-review-apply fixes, ignore, rename safety.
3. **Contract and agent skill v0**: the files and fields, so agents can already produce valid attributed notes.
4. **okf-flow MVP**: provenance stamping, status markers, review panel, queue, `draft` and `flag` policies.
5. **okf-harness MVP**: proposals, permissions, operation log, checkpoints. Then judge tiers and `canon` checks.
6. **Memory adapters and the bake-off.**
7. **Scale work**: index tuning, sub-bundle handling, command-line integration, 250,000-note tests.

Steps 1 to 4 are plugin work that can start immediately. Step 5 can start in parallel.

## Decisions taken (recommended defaults)

| Decision | Choice |
|---|---|
| Split | okf-core, okf-companion, okf-flow, okf-harness, plus existing CLI |
| Names | Tentative; extension-key prefix `x-okfs-` |
| Config location | Visible `OKF Config` notes, plus optional dot-file |
| Agent path | Files first, then the Obsidian CLI, then an optional MCP bridge |
| Memory layer | Optional. Adapter in the harness. Hindsight first for facts, bake-off for a page index |
| Judge | Cheap tier for triage, reasoning tier for source and continuity, human approval always required for canon |
| Licence | Apache-2.0 for code ported from the reference validator, with a NOTICE. Others to be chosen by the maintainers |

## Open items

- Verification list in the contract.
- Final names, and whether to offer one combined install.
- The ignore pattern subset, agreed with the command-line tools.
- Whether the sync layer carries the visible config notes and `x-` keys untouched (expected, to be tested).
