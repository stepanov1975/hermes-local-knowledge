# Agent instructions for `hermes-local-knowledge`

These instructions apply to the whole repository.

## Sole product goal: fast search with the most relevant results at the top

The only goal of Local Knowledge is **fast search responses with high-quality, relevant results ranked at the top**. There are no other product goals. All implementation choices and evaluations must serve this goal.

- Use all means necessary to provide the best-quality knowledge search results. Indexing, enrichment, agentic investigation, learned routing, and other techniques are means, not goals or fixed architectural limits.
- Token-use minimization, fewer model calls, shorter agentic investigations, and faster indexing are **not goals**. Do not sacrifice result quality or artifact coverage to optimize them. Search-response latency is the speed requirement; background preparation and investigation time are not substitutes for that metric.
- Agentic investigation exists so an agent can reason about which artifacts need review, what evidence to inspect, and when it has enough evidence. Search candidates are leads, not a mandatory reading list. Large documents, scripts, and complicated artifacts are important investigation targets, not grounds for exclusion.
- Judge changes by the relevance of the highest-ranked results and search-response latency. Skipped investigations, lower token counts, shorter indexing runs, and passing implementation tests do not establish product improvement.
- Existing implementation limits and architectural choices are revisable means. When they obstruct this goal, identify and change them rather than redefining the goal to fit them. This section governs product tradeoffs throughout this repository; safety, authorization, and credential handling remain operational constraints, not competing product goals.

## Before editing

1. Read `README.md`, `CONTRIBUTING.md`, and `memory.md`.
2. Check `git status --short --branch`; preserve unrelated dirty work.
3. Keep changes focused. Runtime dependencies remain Python standard library only unless a documented product need justifies otherwise.
4. Never commit generated/local state or secrets.

## Official Hermes compatibility

- This is a public, independently distributed plugin. It must work with unmodified official Hermes releases within its documented supported version range.
- Do not require local Hermes core patches, forks, monkey-patching host internals, or deployment-specific behavior for plugin functionality or correctness. Use supported public extension APIs; document and verify any minimum Hermes version.
- When a host limitation prevents an optional feature, use a plugin-owned alternative or explicit, observable degradation. Do not claim complete event capture when the host may omit callbacks, or make a host modification the required solution.
- Verify compatibility on an unmodified official Hermes version, not only the maintainer's customized installation.

## Documented public boundaries

- Package version is synchronized in `plugin.yaml`, `pyproject.toml`, and `hermes_local_knowledge/__init__.py`.
- The Python plugin entry point is `local_knowledge = hermes_local_knowledge.plugin`; `plugin.register` is the registration boundary.
- Registration provides exactly five native tools (`knowledge_search`, `knowledge_get`, `knowledge_neighbors`, `knowledge_feedback`, `knowledge_usage_report`) and three hooks (`pre_llm_call`, `on_session_end`, `on_session_finalize`) plus public `tool_execution` middleware on supported hosts. Older hosts without middleware use the explicitly best-effort fourth hook, `post_tool_call`, instead; do not register both capture paths.
- `indexer.__all__` is exactly: `Artifact`, `Edge`, `IndexSettings`, `build_index`, `search_index`, `get_artifact`, `get_neighbors`, `main`.
- `python -m hermes_local_knowledge.cli` is the primary standalone CLI. `python -m hermes_local_knowledge.indexer` is the preserved compatibility entry point. `hermes local-knowledge` is the smaller install/doctor surface; its worker command is host-internal.
- Preserve documented configuration aliases and defaults. Do not preserve undocumented private call shapes merely because a test once patched them.
- The three router-skill copies are an intentional packaging/install exception to DRY and must remain byte-identical with one equality assertion in `tests/test_public_contract.py`.

## Current owners

- `config.py`: configuration models and resolution.
- `implicit.py`: default-enabled search-result consumption feedback.
- `artifacts.py`: whole-artifact models, collection, privacy-safe metadata, graph edges.
- `index.py`: format-4 persistence, cross-version/SQLite build locks, rebuild classification, deterministic retrieval.
- `telemetry.py`: usage/feedback persistence and reports.
- `routing.py`: bounded explicit and implicit feedback-assisted routing.
- `evaluation.py`: read-only feedback replay and metrics.
- `service.py`: managed index and telemetry lifecycle for one resolved config.
- `okf.py`: safe OKF queue, hooks, worker, validation, fenced publication.
- `plugin.py`: Hermes tools/hooks/skill/CLI registration.
- `cli.py`: standalone and Hermes CLI adapters.
- `indexer.py`: thin compatibility facade.
- `__init__.py`: package version.

## Product, ranking, and privacy invariants

- Route to whole artifacts; do not introduce chunk RAG without an explicit design change.
- FTS is the primary broad-recall path. Deterministic identity/metadata retrieval is complementary, not a replacement.
- Unquoted search ranks a bounded union of strict, relaxed FTS and identity candidates by shared lexical, identity, coverage and entity evidence. Operational and terminal type intent are limited bonuses, never hard ordering tiers. Exact IDs and explicit type filters remain hard constraints; pure quoted phrases remain strict, mixed quoted queries retain strict-first phrase-preserving fallback.
- Do not prepend parents or discard support siblings. Owners remain available through relationships; soft family penalties diversify comparable results without leaving pages underfilled. Deterministic ID ties and limit-independent candidate breadth preserve unquoted result prefixes. The former terminal stable-move/unchanged-unrelated-order policy is retired.
- Parent-equivalent evaluation only relates a `skill_support_doc` to its owning skill; graph neighbors are not evaluation equivalence.
- Script search text uses routing-safe metadata, never arbitrary body literals.
- Environment names may be routing signals. Environment values, MCP credential values, raw tool arguments/output, transcripts, OCR/private document text, and secret-like schema values must not enter indexed or generated artifacts.
- Keep native model-facing tool responses concise: expose only routing decisions, actionable lookup state, feedback handles, and improvement evidence. Preserve rich index/configuration diagnostics in internal telemetry and CLI/operator surfaces rather than routine agent context.
- `$HERMES_HOME/skills/.archive` is excluded from active routing.
- Feedback/evaluation data stays local. Keep public docs/tests free of raw telemetry and private content.
- Feedback-assisted routing is current-index-root-only and bounded to the latest significant explicit query/artifact rating. Among accepted current ratings, only `useful` is positive; legacy persisted `great` rows remain positive compatibility input. A newer rejection for the route or matching current query vetoes an older overlapping positive. Promote an artifact only when the current index returns it, with at most one no-longer-than-current artifact-type retry. Explicit caller-owned indexes remain unassisted.
- Default-enabled implicit routing uses recent same-turn baseline search-result consumption, deduplicates one search/artifact pair, and requires confirmations from distinct search events. Route-assisted-only results are not evidence. Mature evidence from too many query shapes is treated as generic. Explicit routes take precedence, and implicit evidence never becomes an evaluation label or unbounded historical replay input.
- Read-only evaluation measures the unassisted index ranking. Do not train on and score the same feedback replay.

## State and concurrency invariants

Generated state includes `index_refresh.json`, `index.sqlite`, `index.jsonl`, `usage.sqlite`, `okf_queue.sqlite`, `okfs/tools/*.md`, `okf_worker.log`, the v0.3.12-compatible file gate `index_build.lock`, the SQLite transaction lock `index_build.sqlite`, and `okf_index_dirty/`. Do not commit it.

- Managed lookups rebuild missing, corrupt, older-format, or OKF-dirty indexes. Ordinary source changes are picked up by age-based background refresh during activity (one hour by default); idle profiles do not refresh. Preserve explicit `rebuild=true` and CLI builds for immediate freshness. No external schedule is required.
- Reject newer index formats before publication. Build and validate temporary SQLite/JSONL outputs before publishing them as a recoverable, hash-bound pair under both build locks.
- OKF automatic generation is enabled by default and must be disclosed as consuming additional model tokens. The finalizer only checks and launches; the detached worker uses one fixed lease, one structured batch call when claims exist, and claim/lease-fenced validation/publication.
- Version 0.4.0 supports the current v0.3.12 queue shape through selected-claim normalization, not a general migration ladder.

## Release policy

A version bump is required when release-relevant paths differ from the base, including:

- `__init__.py`, `plugin.yaml`, `pyproject.toml`, `after-install.md`;
- `hermes_local_knowledge/**`, `examples/**`, and `skills/**`.

Documentation-only edits normally do not require a bump unless accompanied by a release-relevant path.

## Verification

Focused public/plugin contract check:

```bash
PYTHONDONTWRITEBYTECODE=1 python -m pytest \
  tests/test_public_contract.py tests/test_plugin.py \
  -q -p no:cacheprovider
```

Full gate:

```bash
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider
python -m ruff check .
python -m mypy
python scripts/check_version_policy.py --base-ref origin/main
git diff --check
```

For ranking/index changes, also run a configured build, read-only evaluation, and doctor smoke. For release/package changes, build and installation-smoke both wheel and sdist.

## Repository safety

Keep `.env*`, databases, JSONL indexes, logs, caches, builds, virtualenvs, mutation workspaces, and local state out of commits. This is a public repository: never add credentials, private document contents, raw session transcripts, or identifying telemetry rows.

## Agent skills

### Issue tracker

Track issues and specs in GitHub Issues for
`stepanov1975/hermes-local-knowledge`.
See `docs/agents/issue-tracker.md`.

### Triage labels

Use the default five triage-state labels.
See `docs/agents/triage-labels.md`.

### Domain docs

Use a single root context with root-level ADRs.
See `docs/agents/domain.md`.
