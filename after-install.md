# `local_knowledge` installed

## 1. Enable the plugin

Skip this if installation used `--enable`:

```bash
hermes plugins enable local_knowledge
```

## 2. Explain automatic generation token use

Automatic tool-OKF generation is enabled by default because its generated routing notes significantly improve future tool discovery. Existing-artifact lookup itself does not require model calls.

Tell the user that one detached worker claims at most `max_candidates_per_session` candidates (default `2`), makes one structured batch call when it has claims, and therefore consumes additional model tokens. It passes `max_generation_seconds` as the provider-request timeout. Provider retry/fallback policy can extend elapsed time and token use behind that host call, but session finalization does not wait for the worker.

Users who do not want the additional model calls can disable automatic generation:

```bash
hermes config set local_knowledge.okf.auto_generate false
```

Search and manual OKF management continue to work when automatic generation is disabled, but new routing notes are not generated automatically.

## 3. Install the proactive router skill

Operators who already deploy an intentionally customized router skill should configure its exact runtime path instead of installing the bundled copy:

```yaml
local_knowledge:
  router_skill_path: skills/note-taking/local-knowledge-router/SKILL.md
```

Relative paths resolve from `$HERMES_HOME`. The path must name an active `SKILL.md` under `$HERMES_HOME/skills`; it may be a symlink to a separately managed source. Doctor validates the custom skill identity without comparing bundled bytes, and installer commands never overwrite it, including with `--force`.

Otherwise, install the bundled proactive skill:

```bash
hermes local-knowledge install-router-skill --json
```

`installed` and `current` are successful. If the result is `conflict`, review the existing skill before using `--force`.

The namespaced plugin skill `local_knowledge:local-knowledge-router` is available for explicit loads, but it is not in the proactive skill index and does not replace the normal installed skill.

## 4. Configure source and state

Use a high-signal local operations/customization tree as `source_root`; runtime skills, cron jobs, and MCP configuration are still read separately from `$HERMES_HOME`. Leave `state_dir` unset so each agent uses its own `$HERMES_HOME/local_knowledge`, even when agents share the same source tree. Do not use a process-wide `LOCAL_KNOWLEDGE_STATE_DIR` for multiple agents.

```yaml
local_knowledge:
  source_root: ~/repos/local-operations
  custom_skill_dirs: [custom_skills]
  script_dirs: [scripts, hermes_home/scripts]
  include_markdown_docs: true
  exclude_dir_names: [build, dist]
  implicit_feedback:
    enabled: true
    min_confirmations: 2
    max_generic_queries: 5
  okf:
    enabled: true
    auto_generate: true  # uses additional model tokens in a bounded background worker
```

CLI-safe scalar/list form:

```bash
hermes config set local_knowledge.source_root "$HOME/repos/local-operations"
hermes config set local_knowledge.custom_skill_dirs custom_skills
hermes config set local_knowledge.script_dirs scripts,hermes_home/scripts
hermes config set local_knowledge.include_markdown_docs true
hermes config set local_knowledge.exclude_dir_names build,dist
```

If `source_root` is omitted, it defaults to `$HERMES_HOME`; arbitrary root-level Markdown is then excluded by default to avoid a noisy broad scan.

Implicit feedback is enabled by default. A recent `knowledge_get` can become routing evidence only when the artifact appeared in an unassisted `knowledge_search` baseline from the same Hermes session, task, and turn. Repeated consumption from one search is deduplicated, confirmations require distinct search events, generic evidence is suppressed, and explicit feedback takes precedence.

## 5. Run the doctor

```bash
hermes local-knowledge doctor --json
hermes local-knowledge doctor --rebuild --query "backup runbook"
```

The doctor treats a shared profile state directory, a missing/outdated router skill, and disabled automatic OKF generation as nonfatal warnings. Resolve them or report the deliberate choice before calling installation complete. For cloned agents, see [Multiple agents](README.md#multiple-agents).

From an unregistered source checkout, use:

```bash
python -m hermes_local_knowledge.cli doctor \
  --hermes-home "${HERMES_HOME:-$HOME/.hermes}" \
  --rebuild \
  --query "backup runbook"
```

## 6. Understand index freshness

Managed lookups rebuild a missing, corrupt, older-format, or OKF-dirty index. Ordinary source changes are picked up asynchronously on pre-LLM or managed-lookup activity after the last successful build reaches `local_knowledge.index_max_age_seconds` (default `3600`; `0` disables). This consumes no model tokens. Old valid results remain available while refreshing; idle installations do no work. A short-lived CLI may exit before refresh completes. Doctor JSON exposes `index_refresh.json` failure/cooldown status.

For immediate freshness after a change, pass `rebuild=true` to a native lookup or run:

```bash
python -m hermes_local_knowledge.cli build --from-hermes-config
```

No cron job is required. If an operator needs a fixed freshness interval, that explicit build command may be scheduled as an optional local policy.

## 7. Reload only what changed

- After installing/changing the router skill: run `/reload-skills`, then `/new` or `/reset`, or start a fresh session.
- After first enabling the plugin or updating loaded plugin code: restart the gateway from outside its running process, or use `/restart` from gateway chat.
- Configuration edits and index rebuilds do not by themselves require a gateway restart.

The plugin provides `knowledge_search`, `knowledge_get`, `knowledge_neighbors`, `knowledge_feedback`, and `knowledge_usage_report`.

## Optional: verified-routing shadow mode

Keep `local_knowledge.verified_routing.mode` at its default `off` unless the operator separately opts in. Unlike structural OKF generation, shadow investigation retains bounded task text and sends selected task/source evidence to the configured model provider. It never changes search results. Read [the shadow-mode guide](docs/verified-routing-shadow.md) before enabling; installing or upgrading the plugin is not consent to enable it.
