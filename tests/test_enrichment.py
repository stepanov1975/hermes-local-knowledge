from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from hermes_local_knowledge import index, shadow
from hermes_local_knowledge.config import Config, IndexSettings, VerifiedRoutingSettings
from hermes_local_knowledge.shadow_sources import SectionEvidence


@pytest.fixture
def cfg(tmp_path: Path) -> Config:
    root, home, state = (tmp_path / s for s in ("root", "home", "state"))
    (root / "scripts").mkdir(parents=True)
    (root / "docs").mkdir()
    home.mkdir()
    (root / "scripts" / "dispatch.py").write_text(
        '# Dispatch operations\n# Computes checksum reconciliation for archived invoices.\n'
        'raise RuntimeError("THIS MUST NEVER EXECUTE")\n')
    (root / "docs" / "manual.md").write_text(
        '# Operations manual\n' + 'Routine maintenance notes.\n' * 2000 +
        '# Recovery appendix\nReconstruct the chain of parent snapshots before replaying deltas.\n')
    (root / "docs" / "misleading.md").write_text('# Printer maintenance\nReplace toner.\n')
    cfg = Config(root, home, state, IndexSettings(enrichment_enabled=True),
                 verified_routing=VerifiedRoutingSettings(mode="enrichment"))
    index.build_index(root, state, home, cfg.index_settings)
    return cfg


class Model:
    def __init__(self, bad: str = "") -> None:
        self.bad = bad
        self.calls = 0

    def complete_structured(self, **kw: Any) -> Any:
        self.calls += 1
        packet = json.loads(kw['input'][0]['text'])
        if kw['purpose'].endswith('verifier'):
            return SimpleNamespace(parsed={'verdict': 'unresolved' if self.bad == 'semantic' else 'verified'})
        trace = packet['trace']
        reads = [t['result'] for t in trace if t['action']['action'] == 'read']
        if not reads:
            answer = {'action': 'read', 'id': 'script:scripts-dispatch-py', 'start_line': 2, 'count': 1}
        elif len(reads) == 1:
            answer = {'action': 'read', 'id': 'runbook:docs-manual', 'start_line': 2003, 'count': 1}
        else:
            claims = []
            for page, capability in zip(reads, ['Invoice integrity reconciliation', 'Incremental snapshot ancestry recovery']):
                cite = {k: page[k] for k in ('id', 'locator', 'sha256')}
                cite.update(start_line=page['lines'][0][0], end_line=page['lines'][0][0])
                if self.bad == 'unread':
                    cite.update(start_line=1, end_line=1)
                if self.bad == 'hash':
                    cite['sha256'] = 'fabricated'
                claims.append(dict(id=page['id'], capability=capability, aliases=[],
                                   applicability='Archived data maintenance', exclusions='Printer toner', citations=[cite]))
            answer = {'action': 'propose', 'claims': claims}
        return SimpleNamespace(parsed=answer)


def run(cfg: Config, bad: str = '') -> dict[str, Any]:
    captured = shadow.observe(cfg, user_request='Locate data integrity and snapshot recovery capabilities.',
                             query='data recovery', artifact_type='', session_id='s', task_id='t', turn_id='u',
                             baseline_ids=['runbook:docs-misleading'])
    assert captured['status'] == 'observed'
    shadow.finish_session(cfg, 's')
    return shadow.run_batch(cfg, llm=Model(bad))


def test_worker_build_search_and_source_invalidation(cfg: Config) -> None:
    assert not index.search_index(cfg.state_dir / 'index.sqlite', '"invoice integrity reconciliation"')
    assert run(cfg)['verified'] == 1
    assert tuple((cfg.state_dir / 'okf_index_dirty').iterdir())
    index.build_index(cfg.source_root, cfg.state_dir, cfg.hermes_home, cfg.index_settings)
    for query, target in [('"invoice integrity reconciliation"', 'script:scripts-dispatch-py'),
                          ('"incremental snapshot ancestry recovery"', 'runbook:docs-manual')]:
        assert index.search_index(cfg.state_dir / 'index.sqlite', query)[0]['id'] == target
    # Exclusions never become positive terms on original artifacts.
    assert all(r['id'] not in {'script:scripts-dispatch-py', 'runbook:docs-manual'}
               for r in index.search_index(cfg.state_dir / 'index.sqlite', '"printer toner"'))
    with shadow._connect(cfg) as conn:
        result = json.loads(conn.execute('SELECT result FROM cases').fetchone()[0])
    assert len(result['claims']) == 2
    assert 'Replace toner' not in json.dumps(result)
    (cfg.source_root / 'scripts' / 'dispatch.py').write_text('# No longer handles invoices\n')
    index.build_index(cfg.source_root, cfg.state_dir, cfg.hermes_home, cfg.index_settings)
    assert not index.search_index(cfg.state_dir / 'index.sqlite', '"invoice integrity reconciliation"')
    with shadow._connect(cfg) as conn:
        assert conn.execute('SELECT status FROM cases').fetchone()[0] == 'pending'


@pytest.mark.parametrize('bad', ['unread', 'hash', 'semantic'])
def test_no_fabricated_evidence_published(cfg: Config, bad: str) -> None:
    assert run(cfg, bad)['verified'] == 0
    index.build_index(cfg.source_root, cfg.state_dir, cfg.hermes_home, cfg.index_settings)
    assert not index.search_index(cfg.state_dir / 'index.sqlite', '"invoice integrity reconciliation"')


def test_navigation_and_mode_isolation(cfg: Config) -> None:
    e = SectionEvidence(cfg)
    page = e.act({'action': 'overview', 'id': 'runbook:docs-manual', 'count': 1})
    late = e.act({'action': 'overview', 'id': page['id'], 'start_line': page['next_line']})
    assert late['lines'][0][0] == 2002
    found = e.act({'action': 'find', 'id': page['id'], 'query': 'parent snapshots'})
    assert found['lines'][0][0] == 2003
    assert e.act({'action': 'list'})['candidates']
    assert 'neighbors' in e.act({'action': 'neighbors', 'id': page['id']})
    assert run(cfg)['verified'] == 1
    index.build_index(cfg.source_root, cfg.state_dir, cfg.hermes_home,
                      replace(cfg.index_settings, enrichment_enabled=False))
    assert not index.search_index(cfg.state_dir / 'index.sqlite', '"invoice integrity reconciliation"')


@pytest.mark.parametrize("action", ["read", "find", "overview"])
def test_multiline_secrets_redacted_before_page_selection(cfg: Config, action: str) -> None:
    text = ("# Intro\napi_token: |\n  YAML_PRIVATE_ONE\n  YAML_PRIVATE_TWO\n"
            "# Public heading\n-----BEGIN " "PRIVATE KEY-----\nPEM_PRIVATE_ONE\n"
            "PEM_PRIVATE_TWO\n-----END PRIVATE KEY-----\n# Final heading\n")
    (cfg.source_root / "docs" / "manual.md").write_text(text)
    evidence = SectionEvidence(cfg)
    page = evidence.act({"action": action, "id": "runbook:docs-manual",
                         "start_line": 3, "query": "PRIVATE", "count": 100})
    assert "YAML_PRIVATE" not in json.dumps(page)
    assert "PEM_PRIVATE" not in json.dumps(page)
    assert page["total_lines"] == 10
    final = evidence.act({"action": "read", "id": page["id"], "start_line": 10})
    assert final["lines"] == [(10, "# Final heading")]
    middle = evidence.act({"action": "read", "id": page["id"], "start_line": 7, "count": 1})
    assert middle["lines"] == [(7, "<redacted>")]


@pytest.mark.parametrize("quote", ['"""', "'''"])
@pytest.mark.parametrize("action", ["read", "find", "overview"])
def test_python_credential_pages_keep_source_lines(cfg: Config, quote: str, action: str) -> None:
    text = (f'# Intro\nAPI_TOKEN = {quote}\n# SYNTHETIC_PRIVATE_ONE\n'
            f'SYNTHETIC_PRIVATE_TWO\n{quote}\n# Public capability\n'
            f'HELP = {quote}\nPublic usage instructions\n{quote}\n')
    (cfg.source_root / "scripts" / "dispatch.py").write_text(text)
    evidence = SectionEvidence(cfg)
    page = evidence.act({"action": action, "id": "script:scripts-dispatch-py",
                         "start_line": 3, "query": "SYNTHETIC_PRIVATE", "count": 100})
    assert "SYNTHETIC_PRIVATE" not in json.dumps(page)
    assert page["total_lines"] == len(text.splitlines())
    middle = evidence.act({"action": "read", "id": page["id"], "start_line": 4, "count": 1})
    assert middle["lines"] == [(4, "<redacted>")]
    public = evidence.act({"action": "read", "id": page["id"], "start_line": 6, "count": 4})
    assert public["lines"] == list(enumerate(text.splitlines()[5:], 6))


@pytest.mark.parametrize("quote", ['"""', "'''"])
def test_python_credential_verifier_packet_is_sanitized(cfg: Config, quote: str) -> None:
    (cfg.source_root / "scripts" / "dispatch.py").write_text(
        f'API_TOKEN = {quote}\nSYNTHETIC_PRIVATE_ONE\nSYNTHETIC_PRIVATE_TWO\n'
        f'{quote}\n# Computes invoice checksums.\n')

    class SanitizedModel:
        verified_packet = False

        def complete_structured(self, **kw: Any) -> Any:
            packet = json.loads(kw["input"][0]["text"])
            assert "SYNTHETIC_PRIVATE" not in json.dumps(packet)
            if kw["purpose"].endswith("verifier"):
                assert packet["pages"][0]["lines"] == [[3, "<redacted>"]]
                assert packet["pages"][1]["lines"] == [[5, "# Computes invoice checksums."]]
                self.verified_packet = True
                return SimpleNamespace(parsed={"verdict": "verified"})
            reads = [step["result"] for step in packet["trace"]
                     if step["action"]["action"] == "read"]
            if len(reads) < 2:
                return SimpleNamespace(parsed={"action": "read", "id": "script:scripts-dispatch-py",
                                               "start_line": 3 if not reads else 5, "count": 1})
            citation = {k: reads[-1][k] for k in ("id", "locator", "sha256")}
            citation.update(start_line=5, end_line=5)
            return SimpleNamespace(parsed={"action": "propose", "claims": [
                dict(id=reads[-1]["id"], capability="Invoice checksum computation", aliases=[],
                     applicability="Invoice maintenance", exclusions="", citations=[citation])]})

    model = SanitizedModel()
    assert shadow.observe(cfg, user_request="Locate invoice checksum capabilities.", query="invoice",
                          artifact_type="", session_id="s", task_id="t", turn_id="u",
                          baseline_ids=["script:scripts-dispatch-py"])["status"] == "observed"
    shadow.finish_session(cfg, "s")
    assert shadow.run_batch(cfg, llm=model)["verified"] == 1
    assert model.verified_packet


def test_unavailable_source_does_not_end_navigation(cfg: Config) -> None:
    evidence = SectionEvidence(cfg)
    assert evidence.act({"action": "read", "id": "mcp_server:unavailable"})["status"] == "unavailable"
    page = evidence.act({"action": "read", "id": "script:scripts-dispatch-py"})
    assert page["lines"]
    assert len(evidence.trace) == 2


def test_incomplete_resumes_navigation_on_later_observation(cfg: Config) -> None:
    class Paused(Model):
        def complete_structured(self, **kw: Any) -> Any:
            if self.calls:
                return SimpleNamespace(parsed={"action": "incomplete"})
            return super().complete_structured(**kw)

    shadow.observe(cfg, user_request='Locate data integrity and snapshot recovery capabilities.',
                   query='data recovery', artifact_type='', session_id='s', task_id='t', turn_id='u',
                   baseline_ids=['runbook:docs-misleading'])
    shadow.finish_session(cfg, 's')
    assert shadow.run_batch(cfg, llm=Paused())['verified'] == 0
    with shadow._connect(cfg) as conn:
        row = conn.execute('SELECT status,result FROM cases').fetchone()
        assert row['status'] == 'incomplete'
        assert json.loads(row['result'])['pending_actions'][-1]['action'] == 'read'
    assert run(cfg)['verified'] == 1


def test_deleted_dependency_invalidates_and_requeues(cfg: Config) -> None:
    assert run(cfg)['verified'] == 1
    (cfg.source_root / 'docs' / 'manual.md').unlink()
    index.build_index(cfg.source_root, cfg.state_dir, cfg.hermes_home, cfg.index_settings)
    assert not index.search_index(cfg.state_dir / 'index.sqlite', '"incremental snapshot ancestry recovery"')
    with shadow._connect(cfg) as conn:
        assert conn.execute('SELECT status,reason FROM cases').fetchone()[:] == ('pending', 'stale_enrichment')


def test_profile_namespace_does_not_consume_other_profiles_claims(cfg: Config) -> None:
    assert run(cfg)['verified'] == 1
    other = cfg.hermes_home.parent / 'other-profile'
    other.mkdir()
    index.build_index(cfg.source_root, cfg.state_dir, other, cfg.index_settings)
    assert not index.search_index(cfg.state_dir / 'index.sqlite', '"invoice integrity reconciliation"')
