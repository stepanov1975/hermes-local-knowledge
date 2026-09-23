from __future__ import annotations

import concurrent.futures
from contextlib import closing
from dataclasses import replace
import os
from pathlib import Path
import shutil
import sqlite3
import threading
from unittest.mock import patch

import pytest

from hermes_local_knowledge import index
from hermes_local_knowledge.config import Config, IndexSettings
from hermes_local_knowledge.service import LocalKnowledgeService


@pytest.fixture
def service(tmp_path: Path) -> LocalKnowledgeService:
    root = tmp_path / "source"
    root.mkdir()
    (root / "alpha.md").write_text("# Alpha operations\nRouting reference.")
    cfg = Config(root, tmp_path / "home", tmp_path / "state", IndexSettings(),
                 index_max_age_seconds=0)
    result = LocalKnowledgeService(cfg)
    result.rebuild()
    return result


def test_unchanged_searches_validate_once_across_services(service):
    with patch.object(index, "_validate_sqlite", wraps=index._validate_sqlite) as validate:
        expected = service.search("alpha", limit=5)[0]
        assert expected
        for _ in range(3):
            assert LocalKnowledgeService(service.config).search("alpha", limit=5)[0] == expected
        service.get(expected[0]["id"])
        service.neighbors(expected[0]["id"])
        assert validate.call_count == 1
        # Explicit diagnostic validation remains authoritative even when warm.
        assert index.index_format_state(service.db_path) == ("current", index.INDEX_FORMAT_VERSION)
        assert validate.call_count == 2


@pytest.mark.parametrize("name", ["index.sqlite", "index.jsonl"])
def test_replacement_same_size_mtime_revalidates(service, name):
    service.ensure_index()
    path = service.config.state_dir / name
    replacement = path.with_suffix(".replacement")
    shutil.copy2(path, replacement)
    replacement.replace(path)
    with patch.object(index, "_validate_sqlite", wraps=index._validate_sqlite) as validate:
        assert not service.ensure_index()[1]["rebuilt"]
        assert validate.call_count == 1


@pytest.mark.parametrize("damage", ["sqlite", "jsonl", "missing_sqlite", "missing_jsonl", "older", "metadata"])
def test_warm_damage_is_repaired(service, damage):
    service.ensure_index()
    db = service.db_path
    companion = db.with_name("index.jsonl")
    if damage == "sqlite":
        db.write_bytes(b"not a database")
    elif damage == "jsonl":
        original = companion.stat()
        data = companion.read_bytes()
        companion.write_bytes(b"!" + data[1:])
        os.utime(companion, ns=(original.st_atime_ns, original.st_mtime_ns))
    elif damage.startswith("missing"):
        (db if damage == "missing_sqlite" else companion).unlink()
    else:
        with closing(sqlite3.connect(db)) as connection, connection:
            connection.execute("PRAGMA user_version=1" if damage == "older" else
                               "UPDATE metadata SET value='999' WHERE key='artifact_count'")
    assert service.ensure_index()[1]["rebuilt"]
    assert index.index_format_state(db)[0] == "current"
    assert service.search("alpha", limit=5)[0]


def test_warm_newer_format_is_refused(service):
    service.ensure_index()
    with closing(sqlite3.connect(service.db_path)) as connection:
        connection.execute(f"PRAGMA user_version={index.INDEX_FORMAT_VERSION + 1}")
    with pytest.raises(index.NewerIndexFormatError):
        service.ensure_index()
    assert index.index_format_version(service.db_path) == index.INDEX_FORMAT_VERSION + 1


def test_failed_validation_is_not_cached(service):
    with patch.object(index, "_validate_sqlite", side_effect=ValueError("invalid")) as validate:
        assert index._managed_index_needs_rebuild(service.db_path)
        first = validate.call_count
        assert index._managed_index_needs_rebuild(service.db_path)
        assert validate.call_count > first
    assert not index._managed_index_needs_rebuild(service.db_path)


@pytest.mark.parametrize("forced", [False, True])
def test_dirty_and_forced_rebuild_invalidate(service, forced):
    service.ensure_index()
    if forced:
        service.rebuild()
    else:
        marker = service.config.state_dir / "okf_index_dirty" / "test-token"
        marker.parent.mkdir()
        marker.touch()
        assert service.ensure_index()[1]["rebuilt"]
        assert not marker.exists()
    with patch.object(index, "_validate_sqlite", wraps=index._validate_sqlite) as validate:
        service.ensure_index()
        assert validate.call_count == 1


@pytest.mark.parametrize("method", ["search", "get", "neighbors"])
def test_query_read_failure_invalidates(service, method):
    service.ensure_index()
    attr = {"search": "_search_index_fn", "get": "_get_artifact_fn", "neighbors": "_get_neighbors_fn"}[method]
    with patch.object(service, attr, side_effect=sqlite3.OperationalError("read failed")):
        with pytest.raises(sqlite3.OperationalError):
            getattr(service, method)("alpha", **({"limit": 5} if method == "search" else {}))
    with patch.object(index, "_validate_sqlite", wraps=index._validate_sqlite) as validate:
        service.ensure_index()
        assert validate.call_count == 1


def test_read_metadata_failure_invalidates(service):
    service.ensure_index()
    with patch.object(service, "_index_metadata_fn", return_value={"index_metadata_error": "read failed"}):
        service.ensure_index()
    with patch.object(index, "_validate_sqlite", wraps=index._validate_sqlite) as validate:
        service.ensure_index()
        assert validate.call_count == 1


def test_journal_presence_bypasses_reuse(service):
    service.ensure_index()
    journal = Path(f"{service.db_path}-journal")
    journal.touch()
    with patch.object(index, "_validate_sqlite", wraps=index._validate_sqlite) as validate:
        service.ensure_index()
        service.ensure_index()
        assert validate.call_count == 2
    journal.unlink()


def test_symlinked_database_keeps_managed_companion(service, tmp_path):
    database = tmp_path / "stored.sqlite"
    service.db_path.replace(database)
    service.db_path.symlink_to(database)
    with patch.object(index, "_validate_sqlite", wraps=index._validate_sqlite) as validate:
        assert not service.ensure_index()[1]["rebuilt"]
        assert not service.ensure_index()[1]["rebuilt"]
        assert validate.call_count == 1
    with closing(sqlite3.connect(database)) as writer:
        writer.execute("PRAGMA journal_mode=WAL")
        with patch.object(index, "_validate_sqlite", wraps=index._validate_sqlite) as validate:
            service.ensure_index()
            service.ensure_index()
            assert validate.call_count == 2


def test_wal_updates_are_never_reused(service):
    service.ensure_index()
    with closing(sqlite3.connect(service.db_path)) as writer:
        writer.execute("PRAGMA journal_mode=WAL")
        # Warm a valid WAL-backed pair, then corrupt only the committed WAL.
        assert not index._managed_index_needs_rebuild(service.db_path)
        before = service.db_path.stat()
        writer.execute("UPDATE metadata SET value='999' WHERE key='artifact_count'")
        writer.commit()
        after = service.db_path.stat()
        assert (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns)
        assert index._managed_index_needs_rebuild(service.db_path)
    assert service.ensure_index()[1]["rebuilt"]


def test_separate_profile_paths_do_not_share_validation(service, tmp_path):
    service.ensure_index()
    other = LocalKnowledgeService(replace(service.config, state_dir=tmp_path / "other"))
    shutil.copytree(service.config.state_dir, other.config.state_dir)
    with closing(sqlite3.connect(other.db_path)) as connection, connection:
        connection.execute("UPDATE metadata SET value='999' WHERE key='edge_count'")
    assert other.ensure_index()[1]["rebuilt"]
    assert not service.ensure_index()[1]["rebuilt"]


def test_generation_changed_during_validation_is_not_cached(service):
    validated, published = threading.Event(), threading.Event()
    original = index._validate_sqlite

    def validate(*args, **kwargs):
        original(*args, **kwargs)
        validated.set()
        assert published.wait(5)

    with patch.object(index, "_validate_sqlite", side_effect=validate):
        with concurrent.futures.ThreadPoolExecutor() as executor:
            pending = executor.submit(index._managed_index_needs_rebuild, service.db_path)
            assert validated.wait(5)
            companion = service.db_path.with_name("index.jsonl")
            replacement = companion.with_suffix(".new")
            replacement.write_text("different generation")
            replacement.replace(companion)
            published.set()
            assert not pending.result(timeout=5)
    # This read must classify the new split, not reuse the prior successful check.
    assert index._managed_index_needs_rebuild(service.db_path)
