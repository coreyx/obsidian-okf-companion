---
status: draft
---

# The memory layer: Hindsight, GBrain and brain.md

Research 2026-12-02. The goal of the layer is long-term memory with fast, efficient and accurate recall for agents working over the vault. It is optional and replaceable. Claims come from each project's own pages and repository, and nothing was run.

## Candidates

| | Hindsight | GBrain | brain.md |
|---|---|---|---|
| What it is | Agent memory server: LLM-extracted facts, observations and mental models, in banks | Markdown pages as source of truth, indexed in a database with hybrid search and a typed link graph | A per-repo "project brain": Markdown pages written through a small CLI |
| License, size | MIT, very large (about 64k stars) | MIT, large (about 34k stars), 0.x, several releases a day | Apache-2.0, small (about 700 stars), v0.4 |
| Storage | PostgreSQL with pgvector (or embedded) | Embedded Postgres (single process) or Postgres with pgvector, plus Markdown | Plain files only |
| Retrieval | Vector, BM25, graph and temporal, fused and reranked | Keyword, vector, title, typed-edge arm, fused, optional reranker, token budget | None. The agent reads an index and picks pages |
| LLM needed | Yes, for retain and reflect (any OpenAI-compatible endpoint) | Not for keyword and graph search. Optional for embeddings, facts, answers | None in the tool |
| Agent access | MCP per bank, plus CLI and SDKs | MCP over stdio and HTTP, CLI, plugins for several harnesses | CLI, plus hook and instruction wiring |
| Review and trust | Observations with evidence counts. Drafts only via other tools | Auto-extracted pages marked unverified, trust labels, evidence labels, approval gates | None. Writes are immediate |
| Windows | Supported (container, pip, embedded) | Not documented as a target | Hooks need a POSIX shell |
| OKF or Obsidian | Obsidian plugin exists. Its observation tree exports OKF-shaped Markdown | Wikilinks and frontmatter become graph edges. No OKF mention found | None found |
| Evidence quality | Vendor claims, some independent reproductions cited | Self-run benchmarks, including its own negative results. Not independently verified | No benchmarks |

## What each does well

**Hindsight:** agent-curated durable facts shared across agents and machines. It keeps the original text and chunks, supports any OpenAI-compatible LLM, runs on Windows, and has per-bank MCP endpoints. Weak spot: every ingested note costs LLM extraction, so ingesting a very large vault is slow and costly unless eligibility is limited.

**GBrain:** the closest match to "the vault is the source of truth". Pages in Markdown, link graph from the vault's own links, keyword and graph search with zero model calls, revision checks on writes (`expected_revision`), unverified markers on auto-extracted pages, and a stated scale path. Weak spots: pre-1.0 and fast-moving with a single visible maintainer, embedded-Postgres ceiling (about 30,000 ordinary pages before moving to Postgres), no documented Windows support, a conversation archive on by default that captures session text, and conflicting docs about default fact extraction. Its own benchmarks lose to a plain grep agent on very long chat histories.

**brain.md:** an idea, not a fit. It is a small per-project tool with no search and no review, so it doesn't meet the need for recall over hundreds of thousands of notes. Worth borrowing: a page is a rewritable "compiled truth" plus an append-only timeline, retirement is archive rather than delete, and a session hook injects only a capped index.

## Comparison against the goals

| Goal | Better fit | Why |
|---|---|---|
| Vault stays the single source of truth | GBrain | Pages are the data, the index is derived. Hindsight also keeps originals, but its value is in extracted facts that can drift |
| Learned, cross-agent facts | Hindsight | Observations and consolidation are its core |
| Cost at very large scale | GBrain (keyless mode) | No LLM per page. Hindsight needs selective eligibility to stay affordable |
| Runs on common desktop platforms | Hindsight | Windows is supported. GBrain's Windows story is undocumented |
| OKF provenance and review fit | Neither natively | Both need the harness to map OKF `status`, `verified` and `generated` onto their own metadata |
| Maturity and risk | Hindsight | GBrain moves very fast, with 300 or so open issues and one visible maintainer |
| Independent evidence | Neither | Benchmarks are all vendor-run |

## Recommendation

1. **Keep the memory layer optional and behind an adapter in the harness.** The adapter exposes two operations: recall facts, and find pages. Backends are interchangeable: Hindsight, GBrain, and a plain backend (OKF indexes plus grep) as the baseline.
2. **Start with Hindsight for facts.** It's the lowest-risk fit: it runs on Windows, supports local models, and has an agent-driven workflow with published guides. It stays an agent-curated fact store, and only notes that policy marks eligible (approved, not draft, not staging, not ignored) are synced.
3. **Run a bake-off before committing to a page index.** Test GBrain against the plain backend and Hindsight on a synthetic vault and a sanitised sample of real notes. Don't adopt it on vendor numbers.
4. **Don't adopt brain.md.** Borrow its patterns for page structure and hooks.
5. **The two are not mutually exclusive.** If GBrain wins the bake-off, it handles "find the page" and Hindsight handles "what do we know and how has it changed". Running both is a decision for later.

## Bake-off protocol

- **Corpus:** a generated vault with known answers, built from the three project types (creative canon, software, content pipeline), at 4,000, 50,000 and 250,000 notes. A small sanitised sample of real notes for realism.
- **Metrics:** recall at k for questions with known source notes. Correct citation of the note path. Tokens used per answer. Latency at p50 and p95. Ingestion time and LLM cost per 1,000 notes. Behaviour after edits, renames and deletes (drift). Whether drafts, deprecated and staged notes surface when they shouldn't. Provenance retained in results. Behaviour when the LLM server is asleep.
- **Rule:** adopt a backend only if it beats the plain baseline on accuracy per token at the largest size, and doesn't leak ineligible notes.

## Risks

- Vendor benchmarks are self-reported, and some were tuned on the test sets.
- Hindsight and GBrain both send note text to whichever model provider is configured. Cloud defaults must be switched off for private folders.
- Forgetting is not erasure in either (history, backups, exports).
- A million notes in one vault may exceed what both Obsidian and the memory layer handle comfortably. The scale plan keeps agent-heavy bulk areas in separate bundles.
