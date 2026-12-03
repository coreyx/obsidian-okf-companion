---
status: draft
---

# Product: the OKF suite

A set of tools that keeps an Obsidian vault conformant with the Open Knowledge Format and makes it easy for humans and AI agents to produce, review and trust notes together, from thousands of notes to possibly millions.

## Related documents

- [Architecture](architecture.md)
- [Companion plugin design](../okf-companion/design.md)
- [Shared contract](../../analysis/shared-contract/contract.md)
- Research: [OKF spec notes](../../analysis/okf-spec/findings.md), [ecosystem](../../analysis/ecosystem/findings.md), [memory layer](../../analysis/brain-layer/findings.md)

## Problem

A person who works with many AI agents produces knowledge faster than they can organise or trust it. Notes pile up with inconsistent structure, broken links and no record of who or what wrote them. Agents can't tell finished work from drafts, canon from speculation, or current from stale. Existing tools each cover one slice: validators check format, review panels track status, agent plugins write notes, memory servers recall facts. Nothing joins format, provenance, review and recall into one workflow that scales, works on mobile, and works with the agents a person already uses.

## Who it is for

User profiles, described by what they do rather than who they are.

- **The prolific multi-project author.** Works with many AI agents and orchestrators in one personal vault. The vault holds several short and long-lived projects of different kinds, from simple to complex. Edits on desktop, reviews on mobile, and expects the vault to grow from thousands to hundreds of thousands of notes.
- **Creatives.** Creators and writers of blog articles, social media content, stories, comics, books and ebooks, film, TV, and games who need to keep their writing highly organized at scale.
- **The busy dev.** Developers of software who deal with large volumes of information in their research and documentation efforts.
- **Marketers.** People and teams who plan and write campaigns, web pages, newsletters and social posts across several products or brands, and need messaging, claims and assets to stay consistent and traceable to their sources.
- **The small team on a shared vault.** A few people who share selected folders, need to know who or what wrote each note, and need an agreed path from draft to official.
- **The canon keeper.** Maintains a long-lived universe, product or brand bible that several titles or campaigns depend on, and needs changes to it checked against everything that relies on it.
- **The agent builder.** Writes or configures agents that read and write the vault, and needs a clear contract, guardrails and a way to see what an agent changed.
- **The knowledge-tool integrator.** Runs OKF-aware tools (validators, servers, memory layers) over a vault and needs it to stay conformant without manual upkeep.

Everything specific to one vault is a setting, never built in.

## Value proposition

1. **Effortless compliance.** The vault stays OKF-valid without the person managing it.
2. **Trust at a glance.** Every note shows who or what produced it and where it stands, and AI-generated content is never anonymous.
3. **Workflows that fit the work.** Each project picks how strict to be, from write-freely to formal canon review, without changing tools.
4. **Agents that behave.** Any agent gets a clear contract and can work directly in the vault, in a staging area, or through a guarded gateway.
5. **Scale.** Review by exception, incremental checks, and bulk work off the interactive path.
6. **Fast recall, optionally.** A replaceable memory layer gives agents quick, accurate recall without owning the data.

## Goals

- Keep the vault conformant to OKF v0.3 with live checks and reviewed, reversible fixes.
- Record provenance (who or what, which model, when) on every note an actor touches, and never lose the original producer.
- Make review a first-class state: per-note status, per-folder policy, a queue that surfaces only what needs a person.
- Support multiple IPs and projects at once, including shared canon that several titles depend on.
- Work on desktop and mobile with no Node-only APIs in the plugins.
- Stay independent of any one memory system, agent harness or sync service.

## Non-goals

- Replacing Obsidian, a sync service, a Git host, or an agent.
- Being a general AI chat plugin or an in-vault agent.
- Enforcing permissions inside Obsidian. Plugins declare and audit. A harness and sync roles enforce.
- Owning the spec workflow. Software specs keep their own approval process, which the suite only displays.
- Making unreviewed AI output canonical. Canon always needs a human approval.

## Key journeys

1. **Capture and clean-up.** A person writes a rough note. The plugin suggests a type and description, fixes structure and links on request, and shows what changed before applying it.
2. **Agent drafts, human promotes.** An agent writes into a staging area or marks drafts in place. The queue shows what needs review. The user compares source and continuity checks, approves, and the note becomes official with a recorded review.
3. **Shared canon across titles.** A universe bible is used by a film, a comic and a game. Changing a canon note flags the dependents for a continuity check.
4. **Mobile review.** On a phone the user sees the queue, approves or rejects, and everything syncs back.
5. **Agent onboarding.** A new agent reads the generated vault skill and produces valid, attributed notes first time.
6. **Scale.** The vault grows so large that checking every note in one pass is impractical. Live checks only look at what changed, and the command-line tool audits the rest in bulk.

## Principles

- Files are the interface.
- Provenance is never optional.
- Detect everywhere, enforce at the gateway.
- Each component works alone.
- A person reviews exceptions, not everything.

## Product shape

| Component | What it is |
|---|---|
| **okf-core** | A shared TypeScript library: parsing, rules, link resolution, ignore matching, configuration schemas, fixtures. No Obsidian dependency. |
| **okf-companion** | Obsidian plugin for OKF compliance and scale: checks, reviewed fixes, rename safety, index and log generation, ignore handling, bundles. |
| **okf-flow** | Obsidian plugin for workflow and provenance: profiles, review policies, status markers, review panel, queue, staging and promotion, checks UI, agent skill. |
| **okf-harness** | External gateway for agents: proposals, permissions, checkpoints, operation log, budgets, judge calls, memory adapters. Separate project. |
| **Command-line tools** | Existing tools for bulk audits and repair, to be rebuilt on okf-core. |

The names are tentative.

## Constraints

- OKF v0.3 conformance (pinned spec commit) and its reference validator's rule set, ported with credit.
- No Node-only APIs in the plugins (mobile). Pure-JS matchers and parsers.
- Works alongside a CRDT sync service, a Git snapshot routine and a local-first setup.
- Private data stays private. AI calls are opt-in per folder, keys in Obsidian's secret storage, and nothing leaves the machine unless the user has allowed that folder.

## Success measures

- A newly written note from any listed agent passes the checks first time.
- No note an agent produced is missing provenance.
- Live checks stay responsive on a vault of 100,000 notes, and the queue stays usable at that size.
- A reviewer can clear a typical day's queue on a phone.
- An ineligible note (draft, staging, ignored) never reaches a memory layer or a collaborator.

## Open questions

- Final names for the components and the extension-key prefix.
- Whether a single "suite" install is wanted in addition to the separate plugins.
- Which memory backends ship first (see [memory layer](../../analysis/brain-layer/findings.md)).
