# Changelog

All notable changes to this project are documented in this file.

## [0.5.9] - 2026-12-25

### Compatibility

- Verify Local Knowledge on stock Hermes Agent 1.1.1 in its default in-process plugin mode and pin the CI install-scanner check to that release. Existing legacy-host behavior is unchanged.

[0.5.9]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.8...v0.5.9

## [0.5.8] - 2026-12-11

### Fixed

- Stop recommending an absolute state path during setup so cloned agents can share the source tree while building independent indexes automatically.
- Warn in `doctor` when other profile configs resolve to the same writable state directory. Existing overrides and data are not changed.

[0.5.8]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.7...v0.5.8

## [0.5.7] - 2026-12-09

### Fixed

- Declare the existing tool-execution middleware so Hermes Agent 1.0.0 accepts the plugin during validation. Older hosts still use the best-effort post-tool hook when middleware is unavailable.
- Restore implicit feedback from local `skill_view` loads on Hermes 1.0.0 using the source directory and path returned by the host. Linked-file replies without an exact source path are not credited.

[0.5.7]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.6...v0.5.7

## [0.5.6] - 2026-11-13

### Added

- Include the isolated development lab in the release's Git source: frozen corpus and benchmark preparation, native search evaluation, recoverable experiments, independent-review evidence, protected retention, and optional hourly controls with quiet notifications.

### Fixed

- Reconcile conclusively proven prelaunch failures without replaying model calls or treating arbitrary missing receipts as safety evidence.
- Reject campaign/check-tools directory overlap before initialization writes and preserve literal filenames when deleting candidate Git index entries.
- Retain already-received model responses before honoring a disk pause, keeping completed inference receipts recoverable without allowing further dispatch.
- Read both `mcp_servers` and legacy `mcp.servers` frozen configurations, preserving complete dotted server names.

### Operational notes

- This tag includes all lab work merged after v0.5.5. The wheel and Python source distribution remain the standard plugin package; operate the optional lab from a Git source checkout.
- Installing or upgrading does not start a campaign, install a schedule, enable unattended work, or deploy a lab candidate. Model-backed lab work requires explicit operation and consumes provider tokens. No new ranking gain or model-backed pilot result is claimed.
- Plugin search behavior, defaults, and runtime dependencies are unchanged from v0.5.5.

[0.5.6]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.5...v0.5.6

## [0.5.5] - 2026-11-13

### Changed

- Permit Ruff 0.17 in the test extra and update the pinned release/security tools to pip 26.3, Semgrep 1.184.0 and zizmor 1.32.0. Runtime behavior and dependencies are unchanged; existing scanner-only audit exceptions remain scoped to the security manifest.

[0.5.5]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.4...v0.5.5

## [0.5.4] - 2026-11-13

### Fixed

- Launch detached OKF, routing supervisor and routing workers through the matching Hermes installation's bootstrap-aware runtime command on managed hosts. Older Python/venv installations retain their existing launch path; a broken managed launcher is reported rather than silently retried with raw Python.
- Update the release build's pinned setuptools to 84.2.1, fixing the dependency-audit failure caused by the former 84.0.0 pin.
- Document five approved, scanner-manifest-only audit exceptions for Semgrep's pinned MCP/OpenTelemetry dependencies: the affected optional MCP/tracing paths are not used by this CI scan. Other advisories and all project/release manifests remain strict; the scanner dependencies themselves are not patched.

### Included from the beta series

- Off-by-default cached applicability veto for explicit learned promotions, with source freshness and scope binding. Upgrading does not enable veto or shadow mode; background preparation can consume model tokens when opted in.
- Best-effort observer coverage diagnostics and bounded metadata-only handling of large file/skill results, without retaining arbitrary tool bodies.
- Live evaluation progress and private failure diagnostics for operator-run evaluation commands.

[0.5.4]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.3...v0.5.4

## [0.5.4b2] - 2026-10-05

### Added

- Concise usage-report observer diagnostics: privacy-safe durable aggregates by source root, report window and package version distinguish accepted/processed receipts, context skips, unknown results and overlapping failure reasons. Coverage remains explicitly best-effort and limited to callbacks supplied by the host.

### Fixed

- Admit legitimate multi-megabyte file/skill content to the existing bounded metadata-only projection, without retaining raw bodies or relaxing complete-envelope validation, same-turn attribution or search deduplication.

[0.5.4b2]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.4b1...v0.5.4b2

## [0.5.4b1] - 2026-10-04

### Added

- Off-by-default `verified_routing.mode: veto` (`off`/`shadow` unchanged): cancel only actual explicit feedback promotions using fresh, exact source-only applicability receipts, restoring the complete unassisted page without positive AI routing.
- Bind original host scope through public middleware, selected feedback, effective query/filter/limit, lookup context, namespaces, metadata and source hashes/age; absent scope or unusable evidence retains incumbent behavior and stale receipts are requeued.
- Persist truthful `applicability_vetoed` usage with attempted identities and routing high-waters. Already-first/implicit routes and direct caller-owned indexes remain unchanged.

### Fixed

- Keep promotion-review cases outside the legacy shadow-route reuse scan limit, so newer promotion receipts cannot hide eligible replacement routes.
- Exclude baseline-restoring applicability vetoes from route-change totals while retaining their separate outcome telemetry.
- Validate cached source identities and citations against one current read per receipt, preserving stale/invalid evidence rejection without duplicate synchronous file reads.
- Exercise real native/deferred middleware fixtures on both the public PyPI Hermes host and newer profile-scoped official hosts without weakening concurrency or reset assertions.

### Operational notes

- Opt-in background preparation sends bounded private task/source evidence to the configured model provider and consumes additional tokens. No model/network call runs in search; this candidate makes no claim of real-world ranking gains or savings.
- Installation/upgrade do not enable vetoes. Roll back to `off`, or `shadow` for diagnostics without result changes. Production veto enablement requires a separate opt-in.

[0.5.4b1]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.3...v0.5.4b1

## [0.5.3] - 2026-10-03

Stable release of the 0.5.3 beta series. Runtime behavior is unchanged from
0.5.3b5; installation and upgrade do not enable verified-routing shadow mode.

### Added

- Opt-in verified-routing shadow capture, bounded source investigation and private applicability/reuse diagnostics. Shadow remains off by default, never changes search results or promotes routes, and has not demonstrated production savings or ranking improvements.
- Default one-hour, activity-driven background index refresh with nonblocking healthy reads, existing cross-process publication locks and bounded failure cooldown. No model calls or idle scheduler; explicit rebuild remains available.

### Changed

- Use supported tool-execution middleware on unmodified official Hermes v2026.9.14 and newer, retaining the explicitly best-effort legacy hook fallback on older hosts.
- Preserve bounded structural observations and exact supported file/skill/get consumption without retaining arbitrary tool bodies; expose incomplete identity and capture diagnostics rather than inventing attribution.
- Investigate selected scripts and large Markdown through bounded, hash-bound source excerpts, preserving complete baseline useful-evidence requirements and explicit partial-coverage limits.
- Retain the reviewed build and security-tool dependency maintenance after 0.5.3b5; runtime dependencies remain Python standard library only.

### Operational notes

- Existing automatic tool-OKF generation remains enabled by default and may consume additional model tokens. Shadow investigations require separate opt-in and also consume model tokens; upgrading does not opt users in.
- Background maintenance and bounded observers retain documented overload, shutdown and short-lived-process limits; no exactly-once capture or fixed freshness deadline is promised.

[0.5.3]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.20...v0.5.3

## [0.5.3b5] - 2026-10-03

### Fixed

- Treat shadow search candidates as leads, not a mandatory reading list: preserve every baseline ID and metadata-based irrelevant judgments while unknown or unread useful coverage still vetoes acceptance.
- Inspect selected scripts and large Markdown files through exact bounded source-line excerpts, full-file hashes, and explicit partial useful-evidence scope; never execute sources or claim excerpt inspection is complete content coverage.
- Expose source availability/type/size advice before selection and retain bounded structural read/action/abstention diagnostics without source or model prose.
- Admit individually fitting current stored-route receipts before packing applicability evidence, so a costly shortlist union cannot starve a cheaper route; acquisition keeps its independent allowance.
- Add write-time diagnostics migration and defensive read-only aggregation of malformed/legacy receipts. Shadow remains off by default and never changes live results or promotes a route.

## [0.5.3b4] - 2026-09-21

### Fixed

- Preserve bounded structural observations for oversized, malformed or unclassified results without counting unknown outcomes as successes or errors.
- Recover exact file/skill consumption from complete, validated large content envelopes within fixed scan/decoder budgets; never retain their bodies or infer success from a truncated prefix.
- Diagnose missing host identity fields and skip unattributable implicit/shadow evidence without inventing IDs. Official execute-code nested dispatch remains explicitly degraded; no host patch is required.
- Report privacy-safe projection categories while retaining complete schema hashing, queue/receipt bounds and original tool results/exceptions.

## [0.5.3b3] - 2026-09-20

### Added

- Default one-hour, activity-driven background index refresh using successful-build metadata, frozen profile configuration and existing cross-process publication locks. Set `index_max_age_seconds: 0` to disable. No model calls or idle timer.
- Nonblocking healthy managed reads, lock-protected freshness rechecks, and a five-minute failure cooldown with doctor receipt/log diagnostics. Explicit rebuild and repair behavior remain synchronous.
- Document daemon-thread/short-lived CLI limits; no Hermes core changes or scheduler required.

## [0.5.3b2] - 2026-09-20

### Changed

- Capture tool observations through supported middleware on unmodified official Hermes, using bounded serial plugin bookkeeping without serializing tools or registering duplicate post-tool hooks.
- Preserve implicit file/skill/get consumption, OKF structural schema/argument shape and opt-in shadow identity while discarding arbitrary raw tool bodies.
- Order accepted lifecycle work behind admitted in-flight tools; freeze profile configuration and suppress same-identity replays within a bounded process-local window.
- Document observable overload/error/shutdown losses and the legacy inline-hook fallback; no durable or exactly-once delivery claim.
- Verify offline official-host AIAgent direct, deferred and parallel-batch execution in addition to consumer/lifecycle tests.

## [0.5.3b1] - 2026-09-19

Beta consolidating the unpublished local 0.5.0–0.5.2 changes. Verified-routing
shadow mode remains off by default, does not promote routes or alter live search
results, and has not demonstrated production savings or ranking improvements.

### Added

- Opt-in verified-routing shadow capture with exact task attribution, bounded private recurrence state, and a detached source-investigation/independent-verification worker using host-owned model access.
- Source identity/hash and age checks for shadow reuse, durable work ownership and interrupted-call handling, and operator `routing-report` / `routing-worker` commands.
- Explicit storage/provider-disclosure documentation and isolated lifecycle coverage. Shadow mode is off by default and never changes live search results or promotes generated routes.

### Changed

- Added optional bounded immediate-lookup fields to native search, retaining the original user request separately and labeling lookup context as assistant-supplied, not authority or execution permission. No transcript window is captured.
- Versioned shadow verification to require complete baseline-page useful-evidence coverage, including direct inventories and supporting trackers. Exact reuse now binds the lookup context, ordered baseline and current indexed-metadata fingerprint; legacy verifications cannot bypass the new gate.
- Added one bounded detached-worker source-applicability check before acquisition. Paraphrases and changed answer quantities may produce asynchronous `would_reuse` evidence when the same current sources cover them, without changing normal results or claiming savings. Rejected candidates cannot exhaust acquisition's evidence allowance.
- Exposed bounded attempted-search history to the investigator, including searches admitting no new candidates, so it can abstain instead of repeatedly searching the same insufficient sources.
- Documented privacy, source/output-token limits, additive queue migration and synthetic-test limitations; shadow remains off by default with no interactive model calls.

### Fixed

- Wake opt-in shadow processing after each eligible turn, retaining teardown as a fallback; no model work runs inline.
- Progress beyond one batch, including cheap legacy rejections, through a finite detached supervisor capped at 15 minutes and 16 child launches. Independent cross-process coordination prevents duplicate wakes from multiplying the allowance.
- Recover interrupted child claims after lease expiry without another message while the supervisor survives, preserving ambiguous-call closure and fencing. Supervisor death, reboot and exhausted allowances still require a later eligible wake or manual invocation; no cron or daemon is installed.
- Read indentless YAML lists emitted by host configuration saves in explicit-profile workers instead of silently discarding the configuration section.
- Support canonical beta versions in version ordering, release notes and artifact names; publish and repair betas as prereleases, never latest.

[0.5.3b5]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.3b4...v0.5.3b5
[0.5.3b4]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.3b3...v0.5.3b4
[0.5.3b3]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.3b2...v0.5.3b3
[0.5.3b2]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.5.3b1...v0.5.3b2
[0.5.3b1]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.20...v0.5.3b1

## [0.4.20] - 2026-09-08

### Fixed

- Extract Python script summaries from the module docstring rather than unrelated multiline string boundaries.
- Honor inline YAML mappings for standalone/profile configuration, including explicit feature disable flags.
- Avoid attributing relative file reads to an indexed artifact without a confirmed absolute path.
- Include runtime skill support documents when the source root is the Hermes home.
- Preserve single-quoted phrase semantics in feedback-assisted routing.
- Validate recovered OKF files against the exact claimed tool and schema, and tolerate concurrent first-use queue initialization.
- Include verified query-level and zero-result search corrections in both evaluation loaders.

[0.4.20]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.19...v0.4.20

## [0.4.19] - 2026-09-07

### Fixed

- Detected eligible work in pre-lease OKF queues and created the missing worker lease table on the next write, restoring automatic generation and tool-candidate recording after upgrades while preserving existing candidates.

[0.4.19]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.18...v0.4.19

## [0.4.18] - 2026-08-31

### Changed

- Simplified internal ownership for index building, CLI telemetry, frontmatter parsing, lexical policy, and SQL artifact priority while preserving existing index publication, routing, privacy, and telemetry behavior.

[0.4.18]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.17...v0.4.18

## [0.4.17] - 2026-08-31

### Fixed

- Made release artifact smoke tests load each installed wheel and source distribution from an isolated empty working directory and verify every loaded package module comes from that environment's `site-packages`.
- Made source distributions intentionally omit repository tests and release/evaluation tooling, with a positive-payload archive validator and negative controls that reject regressions.
- Kept the raw usage-report schema identical before and after an empty telemetry database is initialized, including top-level `avg_latency_ms: null`.

[0.4.17]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.16...v0.4.17

## [0.4.16] - 2026-08-31

### Changed

- Enabled implicit consumption feedback by default for private Hermes installations while preserving its same-turn attribution, confirmation, generic-query, and explicit-feedback safeguards.
- Enabled automatic tool-OKF generation by default because generated routing notes significantly improve future tool discovery. Installation guidance now warns that the bounded background worker consumes additional model tokens and documents how to disable it.

[0.4.16]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.15...v0.4.16

## [0.4.15] - 2026-08-31

### Fixed

- Prevented Hermes' default plugin security scan from falsely blocking the standard Git install or disabling the plugin after an update because of synthetic test values, release-policy prose, and a GitHub Actions temporary-path lookup. The intentional bounded OKF worker subprocess remains visible as an informational finding.

[0.4.15]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.14...v0.4.15

## [0.4.14] - 2026-08-30

### Changed

- Updated generated tool-routing notes to Open Knowledge Format v0.2 metadata and made the existing bounded worker opportunistically convert generator-v3 notes without a model call, preserving their routing content and original generation timestamp while falling back to normal regeneration when lossless conversion is not possible.

[0.4.14]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.13...v0.4.14

## [0.4.13] - 2026-08-27

### Changed

- Made all five native tools return concise model-facing payloads: routine lookups now omit index diagnostics, trigger vocabularies, ranks, null fields, echoed arguments, and internal paths while preserving actionable warnings, rebuild state, feedback handles, and graph-edge evidence. Usage telemetry remains rich internally, and the usage-report tool now projects it to current search quality, feedback, errors, and repair candidates.

[0.4.13]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.12...v0.4.13

## [0.4.12] - 2026-08-22

### Added

- Expanded artifact-type intent with query-terminal, single-noun promotion for runbooks, skills, docs/references, and memory documents. At most one fully matching family moves forward, only when the exact target carries a complete configured entity label in its own identity fields and another term supplies the operation/topic. Eligibility is resolved across one complete index snapshot and applied as a stable move; body-only, sibling-derived, ambiguous, topic-only, mixed, underspecified, and conversational noun uses retain baseline ranking exactly. Added a lower-bound implicit consumed-rank diagnostic based on valid linked unassisted search baselines.

### Changed

- Made the bounded discovery hint direct local Hermes/homelab questions to `knowledge_search` before broad file search while reminding callers to verify live state.

[0.4.12]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.11...v0.4.12

## [0.4.11] - 2026-08-21

### Fixed

- Preferred Hermes' context-local active profile over the process-wide `HERMES_HOME` fallback, keeping profile configuration, indexes, usage telemetry, and learned feedback isolated when multiple profile managers coexist in one process.

[0.4.11]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.10...v0.4.11

## [0.4.10] - 2026-08-21

### Added

- Added a current-version live native-search quality cohort and explicit operational/history cohorts to `knowledge_usage_report`, keeping aggregate operational totals while separating probes, hourly doctor runs, other CLI/native activity, and historical searches; implicit feedback is also broken down by consuming tool.
- Added strict same-turn implicit-consumption adapters for successful later-request `skill_view` and `read_file` calls whose canonical source path resolves to exactly one caller-visible baseline artifact in the same current index snapshot; same-request parallel calls remain ineligible.

[0.4.10]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.9...v0.4.10

## [0.4.9] - 2026-08-17

### Changed

- Registered the static `knowledge_search` discovery hint as a bounded, cache-safe system-prompt section on supported Hermes hosts, while retaining the deduplicated `pre_llm_call` injection as a backward-compatible fallback.
- Kept the `pre_llm_call` hook dedicated to implicit-feedback context binding when system-prompt sections are available, so the static hint survives compression and remains present for multimodal turns without repeated user-message injection.

[0.4.9]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.8...v0.4.9

## [0.4.8] - 2026-08-17

### Added

- Added a concise, availability-gated `pre_llm_call` hint that tells the model to use `knowledge_search` for local tools and information while preserving the existing implicit-feedback turn binding and avoiding duplicate hints in conversation history.

### Fixed

- Tightened the shared tool and hint availability check so configured source and Hermes-home paths must be directories rather than merely existing paths.

[0.4.8]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.7...v0.4.8

## [0.4.7] - 2026-08-14

### Changed

- Consolidated replay state-key ownership in frozen cases and shared persisted implicit-evidence validation between live routing and historical replay.
- Reused immutable replay index files with hard links, with a private-copy fallback on filesystems without hard-link support.

### Fixed

- Kept unrelated and malformed post-tool hook calls inside the fail-open boundary without resolving implicit-feedback configuration.
- Centralized root-scoped implicit-feedback high-water/schema handling so routing records one consistent replay boundary.

[0.4.7]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.6...v0.4.7

## [0.4.6] - 2026-08-14

### Added

- Added opt-in implicit routing feedback when an artifact is consumed from a recent same-turn baseline search. Confirmations are deduplicated per search event, require distinct searches, and stop promoting artifacts mature across too many query shapes; route-assisted-only results do not create evidence, explicit feedback remains authoritative, and implicit evidence stays outside evaluation labels. The idea originated with [@xXLODXx](https://github.com/xXLODXx)'s proposal and initial implementation in [PR #27](https://github.com/stepanov1975/hermes-local-knowledge/pull/27), including its confirmation and generic-artifact gate design.
- Added deterministic historical replay for implicit-routing state. Managed search telemetry records a root-scoped implicit high-water and effective settings; exact replay requires bounded same-turn baseline provenance to validate, while legacy or incomplete rows remain non-exact and disabled searches do not depend on unused implicit state.

[0.4.6]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.5...v0.4.6

## [0.4.5] - 2026-08-07

### Changed

- Expanded the supported Ruff test-tool range through 0.16 while explicitly preserving the pre-0.16 default lint rule set.

[0.4.5]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.4...v0.4.5

## [0.4.4] - 2026-08-07

### Added

- Added `local_knowledge.router_skill_path` for operators who intentionally deploy a customized proactive router skill instead of the bundled copy. Relative paths resolve from the active Hermes home.

### Changed

- The doctor validates an explicitly configured custom skill's enrolled runtime path and `local-knowledge-router` frontmatter identity without requiring byte equality with the bundled skill.
- `install-router-skill` now treats a valid configured custom skill as authoritative and skips bundled installation even with `--force`.

### Fixed

- Release automation now renders the complete version-specific changelog notes into GitHub releases, detects and repairs missing or changed notes without rebuilding complete assets, and verifies the final body on every run.

[0.4.4]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.3...v0.4.4

## [0.4.3] - 2026-08-07

### Added

- Added provenance-rich search telemetry that records the complete bounded result page, the unassisted baseline page, feedback-route outcome, root-scoped feedback high-water, index hash and format, plugin version, and resolved execution context needed for replay.
- Added verified event-linked feedback and explicit correction resolutions. Feedback links now validate the source root, successful tool call, query, returned artifact, expected target, parent/child relationship, and unique accepted resolution in one transaction.
- Added a private, read-only historical comparison harness that freezes telemetry and source/runtime/OKF inputs, builds each Git ref independently, and replays both raw index operations and managed production searches without mutating live usage data.
- Added quality-tier metrics and provenance for explicit resolutions, verified events, and direct or legacy feedback, together with per-case replay evidence summaries.

### Changed

- Extended the usage schema additively while retaining migrated rows as fixed-capture diagnostic evidence instead of overstating them as exact historical observations.
- Classified replay evidence as event-time reproduction, exact-input counterfactual, fixed-capture legacy, unavailable, mismatched, or errored. Exact claims now require reconstructable root-scoped feedback state, matching corpus and execution identity, and reproduction of recorded output and route provenance.
- Historical acceptance now distinguishes rejection, supported improvement, and unchanged or insufficient evidence. Direct or legacy-only labels cannot by themselves prove an improvement.
- Kept evaluation leakage-free by measuring unassisted ranking while evaluating feedback-assisted production behavior in a separate replay lane.

### Fixed

- Preserved quality-only queries and their outcomes through case materialization, per-ref execution, metric calculation, and private diagnostics.
- Corrected explicit-resolution handling for omitted parent targets, conflicting declared targets, duplicate resolution edges, empty legacy queries, and root-mismatched or malformed feedback.
- Made replay-bound validation root-scoped and propagated preparation-time availability so missing historical feedback cannot be classified as exact merely because another root owns the same numeric ID.
- Aligned the correction-route acceptance oracle with production query matching, quote handling, scoring, artifact-type eligibility, and later query-wide or target-specific vetoes.

[0.4.3]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.2...v0.4.3

## [0.4.2] - 2026-08-05

### Added

- Added a bounded deterministic search prior learned only from explicit useful feedback for the configured live source root. A matching accepted artifact is promoted only when it still appears in current index results.
- Added one concise, artifact-type-scoped retry when an accepted route is absent from the initial results; the remembered artifact must be rediscovered by that live retry before promotion.

### Changed

- Kept read-only evaluation on the unassisted index ranking so feedback labels do not train and score the same replay.

### Fixed

- Made newer matching rejections veto older overlap routes and prevented a retry from expanding to a longer accepted query.
- Enforced retry length using non-deduplicated query tokens so repeated words cannot bypass the no-longer-than-current contract.
- Mapped artifact-ID prefixes such as `mcp:` and `cron:` to their actual artifact types before the typed verification retry.
- Scoped feedback assistance to the source root stored in the current index, encoded read-only feedback database URIs, and bounded locked-database fallback with a root/order lookup index and short timeout.

[0.4.2]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.4.0...v0.4.2

## [0.4.0] - 2026-07-27

### Changed

- Consolidated configuration, artifact collection, format-4 persistence/search, telemetry, evaluation, service orchestration, OKF generation, plugin registration, and CLI behavior into their final owner modules, with `indexer` retained as a thin eight-export compatibility facade.
- Advanced the persisted index to format 4, retained `index_build.lock` as the v0.3.12-compatible file gate, and added `index_build.sqlite` for new-process transaction locking. SQLite and JSONL are validated and hash-bound so failed publication rolls back and crash-split pairs rebuild.
- Simplified automatic OKF execution to one fixed lease with no heartbeat or renewal, one structured batch call when claims exist, and token/lease-fenced validation and publication.
- Kept current v0.3.12 OKF queue data readable through selected-claim schema normalization without adding a general historical migration ladder.

### Removed

- Deleted all eleven superseded compatibility and layering modules after their documented product behavior moved to the final owners.

[0.4.0]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.3.12...v0.4.0

## [0.3.12] - 2026-07-26

### Changed

- Advanced the persisted index format to version 3 so indexes created before MCP argument redaction rebuild automatically instead of retaining old summaries and FTS rows.

### Fixed

- Redacted obvious credential values, including URL userinfo, from structured MCP process arguments before they enter summaries, routing fields, related paths, or the search index, while preserving useful commands, routing-safe URLs, paths, and locator metadata.
- Preserved literal phrase order, duplicates, and stopwords in quoted searches; kept strict phrase matches ahead of phrase-blind identity and relaxed fallback results.
- Recognized portable POSIX, home, Windows drive, and UNC paths without extracting local-looking paths embedded in HTTP URLs, trimmed trailing prose punctuation before relationship resolution, and encoded read-only SQLite URIs for paths containing spaces, `#`, or `?`.
- Prevented normalized OKF output-name collisions from replacing a routing note owned by a different tool while retaining same-tool regeneration.

## [0.3.11] - 2026-07-26

### Fixed

- Moved automatic tool OKF model generation out of the synchronous `on_session_finalize` callback. Session finalization now performs only a queue check and detached worker launch, so `/new`, `/reset`, session expiry, and CLI exit no longer wait for the model call.
- Kept generation on Hermes' host-owned `ctx.llm` path by running the bounded deterministic generator through a fresh `hermes local-knowledge okf-worker` plugin CLI process rather than a general agent with terminal or file tools.
- Added a durable SQLite generation lease that is renewed while the host LLM call runs. Each publication prevalidates a worker-unique temporary file and uses a short SQLite write transaction that revalidates the lease and claim before replacing, validating again, and completing the canonical artifact. Automatic and manual claim paths use the same transaction-fenced stale reconciliation, which completes valid canonical output left by hard process death before applying the retry cap. The synchronous launcher uses a read-only, timeout-bounded queue check, and a worker recursion guard prevents recursive launches.

## [0.3.10] - 2026-07-25

### Added

- Added a native Windows CI job on `windows-latest` with Python 3.12.
- Made automated releases wait for both the existing Linux test matrix and the Windows test job.
- Added cross-platform regression coverage for inter-process index-build locking and SQLite publication while a concurrent reader is active.

### Fixed

- Closed OKF queue SQLite connections deterministically after commit or rollback. Python's SQLite context manager does not close the connection by itself, which left database files locked on Windows.
- Reworked lock regression probes to exercise the plugin's native POSIX or Windows locking implementation instead of assuming `fcntl` is available.
- Explicitly closed SQLite setup connections in race tests so the tests model only the intended concurrent-reader behavior.

## [0.3.9] - 2026-07-24

### Added

- Added an automated release workflow that runs only after CI succeeds on `main`, builds and checks fresh wheel and source distributions, installation-smokes both artifacts, verifies the Hermes plugin entry point, and publishes the matching version tag and GitHub release.
- Added idempotent handling for reruns and repair of incomplete releases while verifying that existing tags point to the exact tested commit.

### Changed

- Advanced the persisted index format to version 2 and classified indexes as missing, corrupt, older, current, or newer.
- Missing, corrupt, and older indexes are rebuilt automatically; newer-format indexes are now rejected with expected and observed version details instead of being overwritten by an older runtime.
- Kept generated OKF body prose positive-purpose-only and excluded negative boundary language from positive routing evidence.

### Fixed

- Prevented `when_not_to_use`-style negative OKF prose from making an unrelated artifact searchable for the excluded domain ([#18]).
- Added bounded retries for SQLite index publication when short-lived Windows readers temporarily prevent `os.replace`, while preserving the previous usable index if retries are exhausted ([#19]).
- Prevented older plugin runtimes from downgrading indexes created by newer index formats across native tools and config-backed CLI lookups ([#20]).

[0.3.12]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.3.11...v0.3.12
[0.3.11]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.3.10...v0.3.11
[0.3.10]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.3.9...v0.3.10
[0.3.9]: https://github.com/stepanov1975/hermes-local-knowledge/compare/v0.3.8...v0.3.9
[#18]: https://github.com/stepanov1975/hermes-local-knowledge/issues/18
[#19]: https://github.com/stepanov1975/hermes-local-knowledge/issues/19
[#20]: https://github.com/stepanov1975/hermes-local-knowledge/issues/20
