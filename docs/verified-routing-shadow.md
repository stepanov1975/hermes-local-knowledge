# Verified routing: opt-in shadow mode

This feature measures whether independently investigated routes are worth reusing.
It never changes search ranking, tool results, feedback ratings, or indexed artifacts.
It is **disabled by default**, independently of tool-OKF generation and implicit feedback.

## Enablement and provider boundary

Review the storage and token-use notice before opting in:

```yaml
local_knowledge:
  verified_routing:
    mode: shadow  # default: off; no promotion mode exists
    max_cases_per_worker: 1  # range 1–2
    max_model_calls_per_case: 12  # range 4–24, investigator + verifier combined
    max_worker_seconds: 300  # range 30–1200
    max_age_days: 30  # range 1–90
```

An invalid mode resolves to `off`. Off means this feature does not retain requests,
create its database/log, launch workers, or call a model. Other existing plugin
features remain controlled by their own settings.

**Private data:** opting in retains bounded original user-request text separately
from the model-generated search query, exact attribution, baseline artifact IDs,
recurrence counters, source identity/hash/citation evidence, and investigation
outcomes in local state. The queue is capped at 500 cases; once full, new cases
are skipped rather than silently evicting evidence. State is namespaced by resolved
profile home and source root even if profiles share a `state_dir`. This is not the structural-only tool-OKF queue. No full
conversation histories, tool outputs, credentials, or private evaluation labels
are intentionally captured. Nothing generated here is added to the search index
or published. Keep state outside version control.

**Provider disclosure:** the worker sends captured task text and selected current
operational Markdown source content to the profile's configured Hermes model
provider. This is additional model usage. It is not local-only inference unless
your configured provider is local. Bounded task text can still contain sensitive
information: this is not a general-purpose secret redactor. Do not opt in for
conversations or operational source trees that must not reach that provider.

## Lifecycle

1. The pre-LLM hook temporarily binds original request text to the exact profile,
   session, task, and turn. A bounded cross-thread map supports current Hermes
   hosts whose hooks execute in copied contexts.
2. A successful native `knowledge_search` post-tool event supplies exact IDs and
   its usage event. Capture checks those against the recorded baseline. Missing
   attribution or task context means abstention; the search response is untouched.
3. End-of-turn marks captured work ready. Session teardown does only a short work
   check and detached launch; it does not wait for model work.
4. One worker claims a bounded batch and uses Hermes' supported LLM interface for
   read-only source investigation and a fresh independent verification context.
   It can search beyond the original shortlist, but cannot execute operational
   tools or edit source files. Unsupported sources and insufficient evidence
   remain unresolved.
5. Later identical normalized task/query/filter combinations record whether a
   fresh verified route **would** be reusable. The caller still receives ordinary
   results. Changed/missing source identities or hashes and expired verification
   yield a shadow fallback and can request refresh after turn completion.

The model-call limit bounds plugin invocations. The time budget prevents starting
further calls after its deadline and supplies request timeouts, but host/provider
retry and fallback policy can extend actual elapsed time and token use. Late work
cannot publish after losing its lease. Interrupted in-flight work must remain
explicitly ambiguous rather than being automatically charged again indefinitely.

No daemon or cron job is installed. Work not reached by one bounded batch waits
for a later eligible teardown or a manual worker invocation. Ending a turn and
tearing down the conversation are different host events; a long-running chat
may not automatically run a worker after every user message.

## Operator commands

```bash
hermes local-knowledge routing-report --hermes-home /path/to/profile --json
hermes local-knowledge routing-worker --hermes-home /path/to/profile
```

The worker command uses host-owned model access and only operates in shadow mode.
It is not a standalone inference client. The standalone Python CLI also supports
`routing-report`. Reports expose counters and statuses, not request/source prose
by default. Inspect private state locally when adjudicating an individual case.

Disabling `mode` stops new capture and launches. It does not delete evidence or
kill an already running process. Avoid changing configuration during validation;
wait for the bounded worker to exit before treating the test snapshot as frozen.

## What this does not prove

Capture requires the in-process host lifecycle to supply exact pre-LLM and
post-tool identifiers. Stateless tool calls, subprocess/remote MCP calls and
alternate runtimes that omit either hook remain unattributed and are skipped.
This does not establish support for every Hermes execution path. Missing context
or a mismatched host receipt is skipped before durable capture; those adapter-level
abstentions are not counted in `routing-report`. An empty report alone does not
prove that capture hooks ran successfully.

- Exact normalization preserves punctuation, ordering, and task distinctions.
  It is **not semantic paraphrase deduplication**.
- `ai_verified` records provenance, not a human gold label or permission to act.
- Opening a source is not evidence that the operational task succeeded.
- Unchanged hashes can still belong to superseded documents; age-based refresh
  reduces that risk but does not establish current external system state.
- A `would_reuse` counter demonstrates recurrence and freshness, not better search
  quality or saved production tokens. This mode does not skip ordinary searches.

Start with an isolated profile and synthetic operational sources. Inspect capture,
completion, recurrence, source drift and cost evidence before proposing any live
promotion integration. Installation, enabling shadow mode, and restarting a
running gateway are separate operator steps.
