"""Offline real-AIAgent smoke for an explicitly supplied unmodified host checkout.

Run with Python -S; arguments: official-source dependency-site-packages private-home.
Use an unmodified official Hermes release (see docs/observer-transport.md).
This script blocks socket connections and child processes, not a general sandbox.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any


def main() -> None:
    official, site, home = (Path(arg).resolve() for arg in sys.argv[1:])
    repo = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(official), str(repo), str(site)]
    home.mkdir(parents=True, exist_ok=True)
    os.environ.update(HOME=str(home), HERMES_HOME=str(home), XDG_CACHE_HOME=str(home / "cache"),
                      TERMINAL_CWD=str(home), HERMES_TOOL_RESULT_STORAGE_DIR=str(home / "results"))
    source = home / "source"
    (source / "docs").mkdir(parents=True, exist_ok=True)
    (source / "docs/atlas.md").write_text("# Atlas restore runbook\n" + ("Restore Atlas backup. " * 40 + "\n") * 1500)
    skill = home / "skills/atlas-proof/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: atlas-proof\ndescription: Atlas restore runbook\n---\n" + "Atlas restore. " * 90000)
    (home / "config.yaml").write_text(
        f"plugins:\n  enabled: []\nfile_read_max_chars: 2000000\nlocal_knowledge:\n  source_root: {source}\n"
        "  okf:\n    auto_generate: false\n  verified_routing:\n    mode: shadow\n"
    )

    def guard(event: str, args: tuple[Any, ...]) -> None:
        if event in {"socket.connect", "socket.getaddrinfo", "subprocess.Popen", "os.system"}:
            raise RuntimeError("offline smoke forbids network/process launch")

    sys.addaudithook(guard)
    from hermes_cli.plugins import PluginContext, PluginManifest, get_plugin_manager  # type: ignore[import-not-found,import-untyped]
    from hermes_local_knowledge import __version__, plugin
    from run_agent import AIAgent  # type: ignore[import-not-found,import-untyped]

    class Context(PluginContext):
        observer: Any = None

        def register_middleware(self, name: str, callback: Any) -> Any:
            self.observer = callback.__self__
            return super().register_middleware(name, callback)

    ctx = Context(PluginManifest(name="local_knowledge", version=__version__, source="user", path=str(repo)), get_plugin_manager())
    plugin.register(ctx)
    delivered: list[dict[str, Any]] = []
    projected_sizes: dict[str, int] = {}

    def capture(args: Any, next_call: Any, **metadata: Any) -> Any:
        def downstream(values: Any) -> Any:
            result = next_call(values)
            if metadata.get("tool_name") in {"read_file", "skill_view"}:
                projected_sizes.setdefault(metadata["tool_name"], len(result))
            return result
        return downstream(args)

    # A second public middleware measures raw handler output before host spillover.
    PluginContext.register_middleware(ctx, "tool_execution", capture)
    consume = ctx.observer.consume

    def record(kind: str, **payload: Any) -> None:
        if kind == "post":
            delivered.append({key: payload.get(key) for key in (
                "tool_name", "session_id", "task_id", "turn_id", "api_request_id", "tool_call_id")})
        consume(kind, **payload)

    ctx.observer.consume = record
    agent = AIAgent(model="synthetic-offline", api_key="synthetic-not-a-key", provider="custom",
                    base_url="http://127.0.0.1:9/v1", api_mode="chat_completions",
                    enabled_toolsets=["local_knowledge", "file", "skills"], session_id="offline-session",
                    skip_memory=True, skip_context_files=True, skip_background_review=True,
                    quiet_mode=True, tool_progress_mode="off", checkpoints_enabled=False)
    agent._current_turn_id = "offline-turn"
    agent._current_api_request_id = "offline-api"
    ids = dict(session_id=agent.session_id, task_id="offline-task", turn_id="offline-turn", api_request_id="offline-api")
    get_plugin_manager().invoke_hook("pre_llm_call", **ids, user_message="Locate the Atlas restore runbook.", conversation_history=[])
    try:
        for index, name in enumerate(("knowledge_search", "tool_call")):
            query = {"query": "Atlas restore runbook", "limit": 3}
            args = {"calls": [{"name": "knowledge_search", "arguments": query}]} if name == "tool_call" else query
            call = SimpleNamespace(id=f"call-{index}", type="function", function=SimpleNamespace(name=name, arguments=json.dumps(args)))
            messages: list[Any] = []
            agent._execute_tool_calls(SimpleNamespace(tool_calls=[call], content=None), messages, ids["task_id"])
            assert json.loads(messages[-1]["content"])["success"] is True
        # Distinct requests exercise parallel dispatch without triggering the host's repeat-call guard.
        calls = [SimpleNamespace(id=f"parallel-{i}", type="function", function=SimpleNamespace(
            name="knowledge_search", arguments=json.dumps({"query": "Atlas restore runbook", "limit": i + 1})))
            for i in range(6)]
        messages = []
        agent._execute_tool_calls(SimpleNamespace(tool_calls=calls, content=None), messages, ids["task_id"])
        assert len(messages) == 6
        assert all(json.loads(message["content"])["success"] is True for message in messages)
        assert ctx.observer.drain(20)
        expected = [{"tool_name": "knowledge_search", **ids, "tool_call_id": call}
                    for call in ["call-0", "call-1", *[f"parallel-{i}" for i in range(6)]]]
        assert sorted(delivered, key=lambda item: item["tool_call_id"]) == sorted(expected, key=lambda item: item["tool_call_id"])
        from hermes_local_knowledge import refresh
        from hermes_local_knowledge.config import resolve_config
        from hermes_local_knowledge.service import LocalKnowledgeService
        import sqlite3
        import time

        cfg = resolve_config()

        def execute(name: str, args: dict[str, Any], call_id: str) -> str:
            call = SimpleNamespace(id=call_id, type="function", function=SimpleNamespace(
                name=name, arguments=json.dumps(args)))
            messages: list[Any] = []
            agent._execute_tool_calls(SimpleNamespace(tool_calls=[call], content=None), messages, ids["task_id"])
            assert ctx.observer.drain(20)
            return str(messages[-1]["content"])

        # Real official file/skill handlers, real implicit/OKF database consumers.
        for tool, tool_args, artifact_type in (
            ("read_file", {"path": str(source / "docs/atlas.md")}, "runbook"),
            ("skill_view", {"name": "atlas-proof"}, "skill"),
        ):
            agent._current_api_request_id = tool + "-search"
            execute("knowledge_search", {"query": "Atlas restore runbook", "artifact_type": artifact_type}, tool + "-search")
            agent._current_api_request_id = tool + "-consume"
            execute(tool, tool_args, tool + "-consume")
            assert projected_sizes[tool] > 1048576
        with sqlite3.connect(cfg.state_dir / "usage.sqlite") as connection:
            consumed = connection.execute("SELECT consumer_tool FROM implicit_feedback ORDER BY consumer_tool").fetchall()
        assert consumed == [("read_file",), ("skill_view",)]
        with sqlite3.connect(cfg.state_dir / "okf_queue.sqlite") as connection:
            outcomes = connection.execute(
                "SELECT tool_name, use_count, success_count, error_count FROM okf_candidates "
                "WHERE tool_name IN ('read_file', 'skill_view') ORDER BY tool_name").fetchall()
        assert outcomes == [("read_file", 1, 1, 0), ("skill_view", 1, 1, 0)]

        # Exercise both actual execute_code host dispatch seams, without launching
        # a sandbox or changing host internals. Neither seam supplies four IDs.
        from tools.code_execution_rpc import _default_dispatch  # type: ignore[import-not-found,import-untyped]
        from tools.code_kernel import CellAuthority  # type: ignore[import-not-found,import-untyped]

        authority = CellAuthority(ids["task_id"])
        for offset, dispatch in enumerate((_default_dispatch(ids["task_id"]), authority.dispatch), 2):
            # Large-result projection is covered above; these reads isolate attribution.
            raw = dispatch("read_file", {"path": str(source / "docs/atlas.md"), "offset": offset, "limit": 1})
            result = json.loads(raw)
            assert not result.get("error") and isinstance(result.get("content"), str)
        authority.retire()
        assert ctx.observer.drain(20)
        assert ctx.observer.stats()["attribution_skipped"] == 2
        report = LocalKnowledgeService(cfg).usage_report(days=7, limit=5)
        counts = report["observer_diagnostics"]["counts"]
        assert counts["attribution_skipped"] == 2
        assert counts["tool_observed"] == 14
        assert counts["outcome_success"] == 14
        assert counts["attributed"] == 12
        assert report["observer_diagnostics"]["coverage"] == "observed_callbacks_only"
        for key in ("session_id", "turn_id", "api_request_id", "tool_call_id"):
            assert ctx.observer.stats()["missing_" + key] == 2
            assert all(not item[key] for item in delivered[-2:])
        with sqlite3.connect(cfg.state_dir / "usage.sqlite") as connection:
            assert connection.execute("SELECT count(*) FROM implicit_feedback").fetchone()[0] == 2
        with sqlite3.connect(cfg.state_dir / "okf_queue.sqlite") as connection:
            assert connection.execute(
                "SELECT use_count, success_count, error_count FROM okf_candidates WHERE tool_name='read_file'"
            ).fetchone() == (3, 3, 0)
        (source / "docs/new.md").write_text("# Zebracobalt repair\nNew source discovered by age refresh.\n")
        with sqlite3.connect(cfg.state_dir / "index.sqlite") as connection:
            connection.execute("UPDATE metadata SET value='2000-01-01T00:00:00Z' WHERE key='built_at'")
        get_plugin_manager().invoke_hook("pre_llm_call", **ids, conversation_history=[])
        deadline = time.monotonic() + 15
        while refresh.status(cfg).get("state") != "succeeded" and time.monotonic() < deadline:
            time.sleep(0.01)
        assert refresh.status(cfg).get("state") == "succeeded"
        assert LocalKnowledgeService(cfg).search("zebracobalt", limit=3)[0]
        prefixes = ("hermes_cli", "agent", "tools", "model_tools", "hermes_constants", "run_agent", "hermes_local_knowledge")
        sources = {name: str(Path(filename).resolve()) for name, module in sys.modules.items()
                   if name.startswith(prefixes) and isinstance(filename := getattr(module, "__file__", None), str)}
        assert all(path.startswith((str(official) + "/", str(repo) + "/")) for path in sources.values())
        print(json.dumps({"deliveries": delivered, "queue": ctx.observer.stats(), "modules_checked": len(sources),
                          "implicit_consumers": consumed, "attributed_okf_outcomes": outcomes,
                          "unattributed_read_file_uses": 2, "raw_result_sizes": projected_sizes,
                          "observer_diagnostics": report["observer_diagnostics"]}))
    finally:
        assert ctx.observer.close(20)
        agent.close()


if __name__ == "__main__":
    main()
