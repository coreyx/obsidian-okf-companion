---
status: approved
---

# okf-companion Tech Stack

## Summary

A TypeScript plugin, bundled with esbuild, built on a pure-TypeScript core library (okf-core), with the `yaml` package for frontmatter, a small hand-written Markdown link scanner, SHA-256 from the platform's Web Crypto for hashes, IndexedDB for the incremental index, Vitest for tests and a throwaway Obsidian instance for end-to-end checks.

Choices follow [requirements](requirements.md) and match the stack of the maintainers' other Obsidian plugins where nothing argues otherwise. Numbers below were measured on 2026-12-03 in a scratch project: bundle sizes are minified esbuild output, and the hash speed is from Node's Web Crypto.

## Decisions

### Language and build
**Choice:** TypeScript in strict mode, bundled to a single `main.js` with esbuild. Node 22 or newer for development, pnpm with a pinned version, ESLint with `typescript-eslint` and the Obsidian plugin rules, and Prettier.
**Why:** REQ-13 requires no Node-only APIs at run time, and a single bundle with no runtime Node dependency is the standard way to meet that. The same toolchain is already used by the maintainers' other plugins, so conventions carry over.
**Alternatives considered:** TypeScript 7 (the native compiler) was published the day before this draft. It is too new to rely on for a build that other tools in the toolchain must also understand, so stay on the 6.0 line the sibling plugins use and revisit later. Rollup or webpack add nothing for a single-entry plugin.

### Core library boundary
**Choice:** Parsing, rules, link resolution, ignore matching and fix planning live in okf-core, a separate pure-TypeScript package with no Obsidian, DOM or Node imports. The plugin supplies the Obsidian adapter around it. Until okf-core is published to a package registry, the plugin depends on it as a Git dependency pinned to a release tag.
**Why:** REQ-1 to REQ-5 and REQ-20 need one implementation shared with the workflow plugin and the harness, and the shared contract already assigns these duties to okf-core. Pinning a tag keeps the two repositories from drifting, as the project board requires.
**Alternatives considered:** A monorepo with the core inside the plugin repo would be simpler at first but forces the other components to depend on a plugin repo. Copying the code into each project would drift.

### Frontmatter parsing and editing
**Choice:** The `yaml` package (ISC licence), parsing with YAML 1.2 and the core schema, duplicate keys as errors, and source ranges kept so edits are text splices. Measured: 97 KB minified, 30 KB gzip. It reports duplicate keys with positions, keeps comments, and gives a node's exact range, including an empty value.
**Why:** REQ-2 needs targeted edits that never re-serialize, duplicate-key errors, and filling an empty value in place. That requires source ranges, which this library provides. It also handles the YAML 1.1 and 1.2 differences the specification cares about.
**Alternatives considered:** `js-yaml` is smaller (46 KB minified, 14 KB gzip) and also parses to a plain object, but I did not find the source-range access an in-place edit needs, so edits would have to be re-implemented around it. If size on mobile turns out to matter more than expected, the parse step can be swapped, since okf-core keeps the library behind its own small interface. Obsidian's `processFrontMatter` is excluded by REQ-2.

### Markdown link extraction
**Choice:** A small, hand-written scanner in okf-core that finds inline links, reference-style links and definitions, skips code spans and fenced code blocks, and handles balanced parentheses in targets. It is validated against the reference validator's fixtures and shared test vectors.
**Why:** REQ-3 needs OKF's own link semantics, including the case where the reference validator's regex stops at the first `)`. Obsidian's `metadataCache` links use Obsidian's lenient resolution, which is the behaviour REQ-3.0.4 must detect rather than inherit. A full Markdown parser is heavier than the job needs.
**Alternatives considered:** `micromark` is CommonMark-compliant and small for a parser (about 210 KB unpacked). It is the fallback if the hand-written scanner fails the vectors. `markdown-it` is larger and produces HTML-oriented tokens.

### Ignore matching
**Choice:** A hand-written matcher in okf-core for the approved gitignore subset, proven against the version 1 test vectors.
**Why:** REQ-5 specifies behaviour that differs from git (literal brackets, NFC normalization), so a general gitignore library would need patching and would hide the differences the vectors exist to pin.
**Alternatives considered:** The `ignore` package follows git exactly, including character classes the subset deliberately drops.

### Hashing
**Choice:** SHA-256 through the platform's Web Crypto (`crypto.subtle.digest`) for plan and apply verification and for the index. The index compares modification time and size first and hashes only when those changed. Measured on Node: about 19 microseconds per 4 KB note, so 100,000 notes take roughly two seconds of hashing on a desktop, chunked.
**Why:** REQ-6.0.5 and REQ-12 need reliable content hashes without a dependency, and Web Crypto is available on desktop and mobile.
**Alternatives considered:** A fast non-cryptographic hash would be quicker but adds a dependency or custom code. It is the fallback if mobile measurements show hashing is a bottleneck.

### Index storage
**Choice:** IndexedDB through the small `idb` wrapper (ISC licence, 3 KB minified), with a fallback to chunked JSON files in the plugin's folder when IndexedDB is unavailable. The index is always rebuildable.
**Why:** REQ-12 and REQ-13 need per-note records for hundreds of thousands of notes. A single `data.json` would be rewritten whole on every change and would not scale. Because the index is rebuildable, a browser engine clearing it on mobile costs time, not data.
**Alternatives considered:** Hand-rolled IndexedDB calls avoid a dependency but add boilerplate. A WASM SQLite would add a large download for little gain at this size.

### Diff display
**Choice:** The `diff` package (BSD-3-Clause), importing only the line diff. Measured: 3 KB minified.
**Why:** REQ-6.0.1 and the review modal need before and after text. This is a mature, maintained library at negligible size.
**Alternatives considered:** A custom diff is possible but is more code to test for no benefit.

### Testing
**Choice:** Vitest with V8 coverage for unit and component tests, driven by the reference validator's fixtures, hand-written rule cases, the shared test vectors and a synthetic vault generator from okf-core. End-to-end checks run in a throwaway Obsidian instance using the same service the maintainers' other plugin uses. Scale tests use generated vaults of 4,000, 50,000 and 250,000 notes.
**Why:** REQ-20 sets the coverage bars (70 percent overall, 90 percent on rule logic and the applier), and REQ-12.3 requires measured scale results. Vitest is already used in the sibling projects.
**Alternatives considered:** Jest needs extra configuration for ESM and TypeScript. Playwright's Electron mode could drive desktop Obsidian, but it would not give the mobile coverage or the plugin-aware tooling that the Obsidian-specific service does.

### Obsidian API and platforms
**Choice:** Target the current Obsidian API package, set `isDesktopOnly` to false, and set the minimum app version at the lowest release that the end-to-end tests prove works. Start from the version the sibling plugins use, 1.13.4. Use `vault.process` for writes, the vault adapter for dot-files, and `metadataCache` only as a hint about changes.
**Why:** REQ-13 requires desktop and mobile, and REQ-2 and REQ-6 require atomic text edits.
**Alternatives considered:** A desktop-only plugin would be simpler but contradicts a stated requirement.

### Licensing
**Choice:** All planned dependencies are permissively licensed (ISC, BSD-3-Clause, MIT). Code ported from the reference validator keeps its Apache-2.0 notice, with a NOTICE file and credit. The plugin's own licence is for the maintainers to choose. MIT would be compatible, and it matches the maintainers' other repositories.
**Why:** REQ-20.0.2 requires the notice and credit.
**Alternatives considered:** A copyleft licence would constrain how the plugin can be combined with others, for no stated need.

## Constraints and risks

- **okf-core does not exist yet.** The plugin's code work depends on the first release of the core library. Requirements, design and tasks can proceed in parallel, but implementation cannot start until core v0.1 exists.
- **Library size on mobile.** The YAML library is 30 KB gzip. That is acceptable, but it is the largest single dependency, and the interface boundary keeps it replaceable.
- **IndexedDB on mobile.** Browser engines can evict storage. The index is rebuildable, but an eviction means a slow first scan, and this must be measured on a device.
- **Hand-written scanners.** The link scanner and ignore matcher are our own code and must be proven by the shared vectors. The fallbacks (`micromark`, a published ignore library) are known if they prove too costly.
- **Toolchain churn.** TypeScript 7 and a new Vitest major are recent. Pin versions and upgrade deliberately.
- **Obsidian at scale.** The behaviour of a million-note vault in one Obsidian instance is unmeasured and is treated as a risk, per the requirements.
- **Measurements are from Node on a desktop.** Hash speed and bundle sizes will differ on a phone, so REQ-12.3 requires on-device numbers.
