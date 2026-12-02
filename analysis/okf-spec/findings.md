---
status: draft
---

# OKF v0.3 spec: what it says about our design

Read 2026-12-02 from the pinned spec (commit `527e81aff55992be21507e97004286789126f88c`, `SPEC.md`). The summary uses section numbers. Quotes are short, and everything else is paraphrased with the spec's MUST/SHOULD/MAY.

## What the spec settles

| Topic | Spec says | What it means for us |
|---|---|---|
| Concept | A `.md` file, not reserved, whose frontmatter has a non-empty `type` (§3.2 rule 1). Empty, null or empty-string `type` counts as absent (§11.2). | The "no type yet" state is simply an empty `type`. No placeholder word is needed. A note without `type` is not a concept, and validators SHOULD warn (rule 2). |
| Dot-paths | Names starting with `.` are not part of the bundle (§3.2 rule 4). | Dot-files are never checked as notes. A `.okfignore` is fine from OKF's view, but a sync layer may not carry it. |
| Reserved files | `index.md` and `log.md` at all levels (§3.1). A subdirectory `index.md` has no frontmatter (§8). Root `index.md` MAY have frontmatter (`okf_version`, `title`, `description`, `license`). | Generated indexes follow this. A producer regenerating the root index MUST keep its frontmatter (§8.1). |
| Extension keys | Producers MAY add keys at any level, including inside `sources` entries, `generated` and `verified` entries (§4.1). Consumers MUST NOT reject unknown keys (§11.2). Producers SHOULD name them `x-<producer>-<name>`; future OKF versions will not define `x-` keys. | All our extensions use an `x-` prefix. We use `x-okfs-*` (the suite). No registry exists. |
| Re-serializing | A producer modifying a file SHOULD NOT re-serialize values it didn't change, and MUST keep keys it doesn't know (§4, §4.1). | Confirms targeted text edits, not `processFrontMatter`. |
| `status` | Exactly `draft`, `stable`, `deprecated`. Absent means `stable`. A value outside the list is not `stable` (§5.4). | An agent's draft must say `status: draft` explicitly. Finer stages can't go in `status`, so they go in `x-okfs-stage`. |
| `generated` | `generated.by` REQUIRED (an actor). `generated.at` is the time of the last meaningful change, not marked REQUIRED (§5.2). | Provenance of the last change lives here. |
| `verified` | A list of events with `by` and `at`, both REQUIRED. A single bare mapping is accepted (§5.2). Extra keys allowed. | Review events are native OKF. We can add keys such as a content hash. |
| Trust tiers | An event is current when `verified[].at >= generated.at` (or `generated` is absent). Tier comes only from current events: none is unverified, only non-human is machine-confirmed, a current `human:` event is human-reviewed (§5.3). | Any meaningful change after a review lowers the tier automatically. Edit-after-verification detection is built in. A hash is only a backstop. |
| `stale_after` | Absolute instant. Stale means "check again", not false. An unparseable value MUST NOT be treated as fresh (§5.5). | Matches the review-due flag. |
| Timestamps | RFC 3339 date-time, or full date. Date-time without an offset is invalid (§5, §13.2). | The plugin writes offsets. A vault's own local-time `created` key is not an OKF key. |
| Actors | `<producer>/<version>` for agents and tools, or `<scheme>:<id>`. Defined schemes: `human:`, `team:`, `process:`. Other schemes are accepted and treated as non-human. There is no `agent:` scheme (§7). | Agents and judges use `<producer>/<version>`. `tool:<name>` is a valid custom scheme. A person who wrote or confirmed content MUST be `human:` (§7). |
| Links | Only `[text](target)` and reference-style links are links. "Other syntaxes, for example `[[wikilinks]]`, are not links in OKF" (§6.1). Targets are relative to the file, or root-relative with a leading `/`. Reserved characters MUST be percent-encoded. Paths are case-sensitive. Consumers MUST accept broken links. | Confirms the wikilink conflict with obsidian-skills. Parentheses aren't mentioned, but RFC 3986 reserves them, so `%28`/`%29` is the safe form. |
| Outside the bundle root | A value resolving outside the root is external and MUST NOT be read from the local file system (§6). | See "Nested bundles". |
| Unknown types and versions | Consumers MUST accept unknown types. An unknown `okf_version` SHOULD be consumed best-effort (§8.1, §11.2). | A closed type list is an optional strictness setting only. |

## Not addressed by the spec

- **Nested bundles.** Neither allowed nor forbidden. A bundle MAY be "a subdirectory in a larger repository" (§3), and a root `index.md` with frontmatter identifies a subdirectory bundle (§2). But §8.1 makes root frontmatter optional, so root identification is ambiguous.
- Whether `generated.at` is required when `generated` is present.
- Parentheses in link targets.
- How a consumer displays links that leave the bundle.

## Decisions that follow

1. **Nested bundles are a convention.** A sub-bundle is a subdirectory with its own root `index.md` carrying `okf_version`. Consumed alone, links leaving it are external by §6, which is the "separating a bundle breaks links" behaviour. Consumed as part of the whole vault, they are ordinary in-bundle links. This stays within the spec.
2. **Human edits to AI notes.** Since a person who wrote or confirmed content MUST be `human:`, a meaningful human edit sets `generated.by` to `human:<id>` and updates `generated.at`. The original producer is kept in `x-okfs-origin`, so "this began as AI-generated, by what" is never lost.
3. **Review is native.** Promotion appends a `verified` event. A later change drops the tier on its own.
4. **No new actor scheme.** The contract's `agent:` and `check:` proposals are replaced by the spec's own forms.
5. **Consequence for a closed vocabulary.** Because unknown types MUST be accepted, a type list is a strictness option in the plugin, never a conformance rule.
