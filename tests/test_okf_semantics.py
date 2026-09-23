"""Registry documentation reaches generation; runtime/source values do not."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
import sqlite3
from types import SimpleNamespace
from typing import Any

import pytest

from hermes_local_knowledge import artifacts, observer, okf
from hermes_local_knowledge.config import IndexSettings


def definition() -> dict[str, Any]:
    return {
        "name": "evaluate_page",
        "description": "Inspect the DOM and evaluate JavaScript in the current browser page. "
                       "Read cookies and authentication state. Token usage is not a capability limit.",
        "parameters": {"type": "object", "properties": {
            "expression": {"type": "string", "description": "JavaScript expression to evaluate in the page context.",
                           "default": "ordinary account balance", "examples": ["quarterly payroll"],
                           "enum": ["customer account"], "const": "routine medical result"},
            "options": {"type": "object", "properties": {
                "clear": {"type": "boolean", "description": "Clear console logs after reading."}}},
        }},
    }


def test_registry_descriptions_preserved_but_value_fields_excluded() -> None:
    raw = definition()
    projection = okf.project_registry_schema({"type": "function", "function": raw})
    assert okf.is_routing_schema_projection(projection)
    docs = projection["documentation"]["descriptions"]
    assert docs["tool"] == raw["description"]  # Do not redact useful credential-related nouns.
    assert docs["parameters/properties/expression"] == raw["parameters"]["properties"]["expression"]["description"]
    assert docs["parameters/properties/options/properties/clear"] == "Clear console logs after reading."
    serialized = json.dumps(projection)
    for ordinary_value in ("ordinary account balance", "quarterly payroll", "customer account", "routine medical result"):
        assert ordinary_value not in serialized
    raw["parameters"]["properties"]["items"] = {"description": "Literal items parameter."}
    raw["parameters"]["items"] = {"description": "Array item capability."}
    collision_docs = okf.project_registry_schema(raw)["documentation"]["descriptions"]
    assert collision_docs["parameters/properties/items"] == "Literal items parameter."
    assert collision_docs["parameters/items"] == "Array item capability."
    assert "documentation" not in okf.project_routing_schema(raw)
    assert "documentation" not in okf.project_registry_schema(raw["parameters"])
    raw["description"] = "Inspect browser state. api_key=example-credential-value"
    assert "example-credential-value" not in json.dumps(okf.project_registry_schema(raw))


def test_long_registry_documentation_retains_late_capability(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from hermes_local_knowledge.config import Config

    cfg = Config(tmp_path / "root", tmp_path / "home", tmp_path / "state", IndexSettings())
    monkeypatch.setattr(observer, "resolve_config", lambda: cfg)
    monkeypatch.setattr(okf, "resolve_config", lambda: cfg)
    raw = definition()
    raw["description"] = "Approved routing documentation. " * 3000 + "Inspect shadow DOM nodes."
    properties = raw["parameters"]["properties"] = {
        f"field_{i}": {"type": "string", "description": f"Documented operation {i}."}
        for i in range(17)
    }
    node: dict[str, Any] = properties["field_16"]
    deep_path = "parameters/properties/field_16"
    for _ in range(20):
        node["items"] = {}
        node = node["items"]
        deep_path += "/items"
    node["anyOf"] = [{"description": "Deep composed capability.", "default": "private schema value"}]
    monkeypatch.setattr(okf, "_tool_metadata", lambda name: ("browser", raw))
    queue = observer.Observer(lambda kind, **payload: okf._on_post_tool_call(**payload))
    runtime = {"private_argument": "private runtime value" * 10000}
    result = '{"output":"private result value"}'
    calls = []

    def next_call(args: Any) -> str:
        assert args is runtime
        calls.append(True)
        return result

    try:
        assert queue.middleware(runtime, next_call, tool_name=raw["name"]) is result
        assert queue.drain(5)
        assert calls == [True]
        assert queue.stats()["delivered"] == 1
        assert not queue.stats().get("oversize")
    finally:
        queue.close(5)
    claim = okf.claim_candidates(cfg.state_dir, limit=1, claim_token="long-doc")[0]
    packet = okf._generation_packet(claim)
    docs = packet["schema"]["documentation"]["descriptions"]
    assert packet["documentation_status"] == "available"
    assert packet["schema_hash"] == okf.schema_hash(raw)
    assert docs["tool"] == raw["description"]
    assert docs["parameters/properties/field_16"] == "Documented operation 16."
    assert docs[deep_path + "/anyOf/0"] == "Deep composed capability."
    for value in ("private_argument", "private runtime value", "private result value", "private schema value"):
        assert value not in json.dumps(packet)
        assert value not in json.dumps(claim)


def test_worker_semantic_evidence_and_stale_description_fence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home, state, root = (tmp_path / name for name in ("home", "state", "root"))
    home.mkdir()
    root.mkdir()
    (home / "config.yaml").write_text(
        f"local_knowledge:\n  source_root: {root}\n  state_dir: {state}\n"
        "  okf:\n    enabled: true\n    auto_generate: true\n    min_use_count: 1\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.delenv("LOCAL_KNOWLEDGE_ROOT", raising=False)
    monkeypatch.delenv("LOCAL_KNOWLEDGE_STATE_DIR", raising=False)
    monkeypatch.delenv(okf.OKF_WORKER_ENV, raising=False)
    raw = definition()
    monkeypatch.setattr(okf, "_tool_metadata", lambda name: ("browser", raw))
    capture = observer.project_call({"expression": "personal document text"}, {"tool_name": raw["name"]})
    okf._on_post_tool_call(**capture, result='{"error":"private output content"}')
    calls: list[dict[str, Any]] = []

    class Llm:
        def complete_structured(self, **kwargs: Any) -> Any:
            calls.append(kwargs)
            packet = json.loads(kwargs["input"][0]["text"])["candidates"][0]
            assert packet["documentation_status"] == "available"
            assert packet["schema"]["documentation"]["descriptions"]["tool"] == raw["description"]
            for value in ("personal document text", "private output content", "quarterly payroll"):
                assert value not in json.dumps(kwargs)
            return SimpleNamespace(parsed={"okfs": [{
                "tool": packet["tool"], "schema_hash": packet["schema_hash"],
                "title": "Evaluate JavaScript and inspect browser DOM",
                "aliases": ["inspect browser DOM"],
                "triggers": ["evaluate JavaScript expression in browser page"],
                "when_not_to_use": ["Use another tool for database backups"], "related_tools": [],
                "body": "Evaluate a JavaScript expression and inspect browser DOM state.",
            }]})

    assert okf.run_worker(llm=Llm(), hermes_home=home) == 0
    assert len(calls) == 1
    path = okf.okf_file_path(state, raw["name"])
    assert path.exists()
    indexed = artifacts.scan_tool_okfs(path.parent, root, IndexSettings())
    assert len(indexed) == 1
    assert "JavaScript" in indexed[0].search_text
    assert "database backups" not in indexed[0].search_text
    with sqlite3.connect(okf.okf_queue_db_path(state)) as conn:
        db_text = str(conn.execute("SELECT * FROM okf_candidates").fetchall())
    assert "personal document text" not in db_text
    assert "private output content" not in db_text
    assert "quarterly payroll" not in db_text
    persisted = path.read_text() + json.dumps(asdict(indexed[0]))
    for value in ("personal document text", "private output content", "ordinary account balance",
                  "quarterly payroll", "customer account", "routine medical result"):
        assert value not in persisted

    # A description-only change invalidates both published evidence and a claim
    # based on the previous description, without changing the parameter shape.
    raw["description"] = "Inspect browser console errors only."
    capture = observer.project_call({}, {"tool_name": raw["name"]})
    okf._on_post_tool_call(**capture, result='{}')
    assert not path.exists()
    assert okf.index_dirty_marker_path(state).exists()
    old_claim = okf.claim_candidates(state, limit=1, claim_token="old-description")[0]
    raw["parameters"]["properties"]["expression"]["description"] = "Read the browser console without evaluation."
    capture = observer.project_call({}, {"tool_name": raw["name"]})
    okf._on_post_tool_call(**capture, result='{}')
    assert not okf.mark_candidate_done(state, tool_name=raw["name"], claim_token=old_claim["claim_token"], okf_path=path)
    assert len(okf.pending_candidates(state)) == 1


@pytest.mark.parametrize("version", ["3", "4"])
def test_completed_old_generators_are_work_and_claimed(tmp_path: Path, version: str) -> None:
    okf.upsert_tool_candidate(tmp_path, tool_name="old_tool", toolset="demo", schema={}, args={})
    with sqlite3.connect(okf.okf_queue_db_path(tmp_path)) as conn:
        conn.execute("UPDATE okf_candidates SET status='done', generator_version=?, attempt_count=3", (version,))
    assert okf.has_generation_work(tmp_path, min_use_count=1, stale_after_seconds=60)
    rows = okf.claim_candidates(tmp_path, limit=1)
    assert len(rows) == 1
    assert rows[0]["generator_version"] == okf.OKF_GENERATOR_VERSION
    assert rows[0]["status"] == "claimed"
    assert rows[0]["attempt_count"] == 1


@pytest.mark.parametrize("owner", ["a-b", "a_b", ""])
def test_stale_withdrawal_requires_exact_tool_ownership(tmp_path: Path, owner: str) -> None:
    for tool in ("a-b", "a_b"):
        okf.upsert_tool_candidate(tmp_path, tool_name=tool, toolset="demo", schema={}, args={})
    path = okf.okf_file_path(tmp_path, "a_b")
    path.parent.mkdir(parents=True)
    content = f"---\ntool: {owner}\n---\nPublished capabilities.\n"
    path.write_text(content)
    okf.upsert_tool_candidate(tmp_path, tool_name="a_b", toolset="demo", schema={"type": "object"}, args={})
    if owner == "a_b":
        assert not path.exists()
        assert okf.index_dirty_tokens(tmp_path)
    else:
        assert path.read_text() == content
        assert not okf.index_dirty_tokens(tmp_path)


def test_cold_registry_discovery_does_not_invoke_handlers(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    schemas: dict[str, Any] = {}
    discoveries: list[bool] = []

    def discover() -> None:
        discoveries.append(True)
        schemas["evaluate_page"] = definition()

    registry = SimpleNamespace(get_schema=lambda name: schemas.get(name), get_toolset_for_tool=lambda name: "browser")
    monkeypatch.setitem(sys.modules, "tools.registry", SimpleNamespace(registry=registry, discover_builtin_tools=discover))
    okf._discover_registry_tools.cache_clear()
    try:
        packet = observer.project_call({"expression": "ordinary private value"}, {"tool_name": "evaluate_page"})
        assert len(discoveries) == 1
        assert "JavaScript" in json.dumps(packet["_okf_capture"]["schema"])
        assert "ordinary private value" not in json.dumps(packet)
        okf._tool_metadata("unknown_tool")
        assert len(discoveries) == 1
    finally:
        okf._discover_registry_tools.cache_clear()
