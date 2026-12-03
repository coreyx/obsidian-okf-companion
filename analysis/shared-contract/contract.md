---
status: draft
---

# Shared contract: core library, plugins, harness and command-line tools

Draft 2026-12-02, revised after reading the OKF v0.3 spec ([spec notes](../okf-spec/findings.md)). It defines what the components agree on, so each can be built separately and still work together. Everything is a proposal until the maintainers approve it. Items marked **[verify]** still depend on something not yet tested.

## Principles

1. **Files are the interface.** Components don't call each other directly. They read and write the same vault files, and each works alone.
2. **Stay OKF-valid.** Extensions are extra keys with the `x-okfs-` prefix (spec §4.1). Unknown keys are preserved, and nothing is re-serialized beyond the intended change.
3. **Mobile and sync safe.** Anything needed on every device lives in a visible Markdown note, not only in a dot-file. Edits are small targeted text edits, never whole-file rewrites.
4. **Provenance everywhere.** Every note an actor creates or changes carries who and what produced it, and the original producer is never lost.
5. **Detect versus enforce.** The plugins declare policy and audit. The harness and sync-layer roles enforce it. A plugin never claims to prevent an external write.
6. **Scale by increments.** Nothing in normal use requires a full scan.

## Components and ownership

| Concern | okf-core (library) | okf-companion (plugin) | okf-flow (plugin) | okf-harness (external) | CLI |
|---|---|---|---|---|---|
| Parse notes, resolve links, rules, fix planning | Owns | Uses | Uses | Uses | Uses |
| Live checks, fixes, rename safety, index and log | | Owns | | | Bulk runs |
| Status, review, promotion UI, queue, markers | | | Owns | | |
| Policies and profiles (authoring) | Schema | | Owns | Reads | Reads |
| Agent write path, proposals, permissions | | | | Owns | |
| Checks and judge calls | Record type | | UI, opt-in suggestions | Runs | |
| Agent skill | Template | | Generates | Reads | |
| Memory layer adapters | | | | Owns | |

## Actors and provenance

- **Forms (spec §7):** `human:<id>` for a person (MUST be used for content a person wrote or confirmed), `<producer>/<version>` for agents, tools and judges (for example `claude-code/<version>`), `tool:<name>` (the existing convention, valid as a custom scheme), `team:<name>` and `process:<name>`. Custom schemes are accepted by consumers and treated as non-human. No new scheme is introduced.
- **Humans:** from the sync layer's signed-in user when available, otherwise a per-device setting.
- **`generated`:** `generated.by` is the actor of the last meaningful change, and `generated.at` the offset-aware time of it. A meaningful human edit to an AI note sets `generated.by` to `human:<id>` and updates `generated.at`.
- **`x-okfs-origin`:** `{by, at}` of the first producer, written once and never overwritten. "This began as AI output, from what" is always answerable.
- **`x-okfs-model` (under `generated`):** the model that produced the change, when known.
- **Detection:** a note that looks agent-written but lacks `generated.by` is flagged. Attribution is by convention, so only the harness can make it reliable.

## Status, stage and review

- **`status`** keeps OKF's exact values `draft`, `stable`, `deprecated`. Absent means `stable`, so an agent's draft MUST write `status: draft` explicitly.
- **`x-okfs-stage`** holds the finer lifecycle a profile defines (for example idea, draft, in review, canon; or script, shoot, edit, published). Each profile maps stages onto the three OKF values.
- **Review** is native OKF: `verified` events, and the trust tiers computed from current events (`verified[].at >= generated.at`). A later meaningful change lowers the tier by itself. A content hash recorded in the event (`x-okfs-hash`) is a backstop for edits that don't touch `generated.at`.
- **Staleness:** `stale_after`, as in OKF.
- **Promotion** sets `status` and `x-okfs-stage`, appends a `verified` event, and in staging mode moves the note.

## Review policies

| Policy | Agent notes arrive as | Promotion |
|---|---|---|
| `yolo` | Final, with `generated.by` | None |
| `flag` | Final, marked unreviewed | Review when wanted |
| `draft` | `status: draft` | Human approves |
| `canon` | `status: draft`, sources required | One human approval after recorded checks |

A policy applies to a folder and is inherited by subfolders unless overridden.

## Check-result record

Each check on a note records:

- `check`: `source`, `continuity`, or a custom name
- `by`: the actor that ran it, in the actor forms above (a judge model is `<producer>/<version>`)
- `at`: when
- `result`: `pass`, `fail` or `uncertain`
- `confidence` and `threshold`, when the judge supplies them
- `subject_hash`: hash of the note at check time, so a stale result is recognisable
- `note`: short free text

The latest result per check goes in the note as `x-okfs-checks`, and the full history goes in an append-only log outside the note files. Under `canon`, a check can be required, advisory or off. No check verdict promotes a note. A human approval does.

## Configuration

All configuration lives in **visible Markdown notes**, each with `type: OKF Config`, in one folder (default `OKF Config/`). Each holds fenced code blocks that the tools parse. This keeps config OKF-valid, synced (Markdown always syncs), searchable, editable on mobile, and versioned with the vault. A dot-file (`.okfignore`) at the vault root is also read when present. Only the root dot-file and the config notes are read: no nested ignore files for now. Ignore rules are joined in a fixed order: the `.okfignore` lines first, then the fenced blocks (language `okfignore`) of every `type: OKF Config` note in `OKF Config/`, in path order and then block order. The last matching rule wins, as in git, so a config note overrides the dot-file. Other fenced blocks in a note are ignored by the ignore reader. *(Approved.)*

### Ignore (paths left out of checks and fixes)

- One meaning only: matching paths are not checked and not fixed. They still exist, so links to them still resolve.
- Ignored paths are not checked, fixed or counted, but stay in the link index, so links to them still resolve.
- Syntax: a gitignore subset, matching git exactly where it matches at all *(approved)*:
  - UTF-8, one pattern per line, LF or CRLF. Only unescaped trailing **spaces** are trimmed, as in git. A trailing tab is kept. A backslash followed by any other character means that character itself, so `\ ` keeps a trailing space. Blank lines and `#` lines are skipped. `\#` and `\!` at the start are literal.
  - `Archive/**` ignores what is inside the folder but not the folder itself, so `!Archive/Keep.md` brings that file back. `Archive/` ignores the folder itself, so `!` can't bring anything inside it back.
  - A leading `!` negates. As in git, a file can't be brought back if its parent folder is ignored.
  - A trailing `/` matches folders only. A pattern with `/` at the start or in the middle is anchored to the vault root. Without one, it matches a name at any depth.
  - `*` and `?` don't cross `/`. `**` works as a leading `**/`, a trailing `/**`, or a middle `/**/` (zero or more folders), and acts like `*` elsewhere.
  - **Divergence from git:** `[` and `]` are literal, with no character classes, because bracketed folder names are common in Obsidian vaults. Escapes `\*`, `\?`, `\\`, `\[`, `\]` are accepted.
  - Matching is case-sensitive on every OS, on decoded vault-relative POSIX paths.
  - Dot-paths are always outside the bundle (§3.2). No rule includes or excludes them.
  - An invalid line is reported with its source and line number and then skipped. It never fails the whole file.
- **The contract is a shared JSON file of test vectors, not shared code.** The approved version 1 file is [`okfignore/okfignore-test-vectors.v1.json`](okfignore/okfignore-test-vectors.v1.json) (50 match cases and 4 error cases, SHA-256 `1a6e7dd4c0ecf076dfff59f8de8fef3260ac283ed762ff4584018150d5944e37`), with its generator and git cross-check, [`okfignore_vectors.py`](okfignore/okfignore_vectors.py). Each case carries `text` or `blocks` (the patterns), `path`, `is_dir`, `expect` (`included`, `ignored` or `outside`) and `git_compatible`. Cases cover every rule above plus CRLF, trailing spaces, negation under an ignored folder, literal brackets, case, a dot-path, config-note-after-dot-file order, and NFC and NFD forms. The file is copied byte for byte (see `.gitattributes`). okf-core will vendor the same bytes, and the command-line tools keep a pinned copy. Each implementation must pass it, so the TypeScript and Python matchers behave identically.
- Results report how many paths were ignored.
- It says nothing about permissions.

### Policy (permissions and review rules)

- **Profiles:** a named bundle of type vocabulary, stage lifecycle, review policy, staging mode, enabled checks, and eligibility for external indexing and for sharing.
- **Folder to profile mapping**, with inheritance and override.
- **Permissions** by path pattern and actor pattern, with verbs `read`, `write`, `propose`, `promote`, `delete`. Default for agents is deny.
- Enforced by the harness and, for collaborators, by sync-layer roles. The plugins audit and flag violations.

## Staging

Two modes per profile: in place (status only), or a staging area exclusive to agents. In both, file-level status is authoritative. In staging mode:

- the plugin flags a note whose folder and status disagree
- official notes must not link into staging
- staging is checked leniently but still needs provenance
- staging is excluded from external indexing and from collaborators by default
- a proposed edit to an official note lives in staging as a revision naming the note it replaces, and promotion shows a diff

## Agent skill

The flow plugin generates a vault-specific Agent Skill from the configuration (name, trigger description, short core, details in `references/`), layered on obsidian-skills. It overrides conflicting advice: OKF links are only `[text](target)` (wikilinks are not links in OKF), parentheses are percent-encoded, never write `generated.by` as another actor, respect the folder's policy, and don't rewrite a note a person may have open. It is regenerated when settings change.

## Proposals and operation log

- **Proposal:** target path, base content hash, proposed content or diff, proposing actor, time, and the policy that applied. If the target's hash differs at apply time, the proposal is refused or re-diffed.
- **Operation log:** append-only, one line per action, no note content, kept outside the note files.
- **Loop guards:** per-actor budgets and re-entry limits live in the harness.

## Bundles

- The vault root is a bundle. A sub-bundle is a subdirectory with its own root `index.md` carrying `okf_version`. The spec doesn't address nesting, so this is a convention.
- Seen alone, a link leaving a sub-bundle is external (spec §6). Seen from the whole vault, it is an ordinary link. The plugin lists such links as the sub-bundle's declared dependencies.
- A portable bundle makes an undeclared outbound link a warning. Separating a bundle reports outbound links (what it needs) and inbound links (what would break).
- A shared canon bundle can be depended on by several title bundles. A change to it flags dependents for a continuity check.

## Closed and open items

Closed by decision: the ignore subset and the test-vector approach are approved. Both matchers NFC-normalize paths and patterns before matching, covered by the `nfd-path-nfc-pattern` and `nfc-path-nfd-pattern` cases (not git-compatible, since git does not normalize). The command-line tools stay Python with no code dependency on okf-core, sharing the formats and the vectors.

Closed by the spec: type placeholder (an empty `type` is "not set"), extension naming, actor forms, trust tiers and edit-after-verification, status values, wikilinks are not OKF links.

Still **[verify]**:
1. The sync layer: whether Markdown config notes and `x-` frontmatter pass through untouched (expected), whether dot-files sync, and how a whole-vault share containing sub-shares behaves.
2. Per-edit attribution in the sync layer, or only the signed-in user.
3. Scale behaviour at hundreds of thousands to a million notes, in Obsidian itself and in repository snapshots.
4. A judge model's accuracy on a real vault's notes, by testing on a labelled sample.
5. Root identification of a sub-bundle without a root `index.md` (the spec is ambiguous).

## Out of scope here

The harness's tool set and approval flow, the MCP bridge, orchestration of many agents, and the memory layer (see [brain-layer findings](../brain-layer/findings.md)). Those belong to the harness project.
