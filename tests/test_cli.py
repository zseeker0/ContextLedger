"""Tests for the CLI dispatch."""

import argparse
import tempfile
from pathlib import Path

import pytest

from memory.cli import cmd_doctor, cmd_health, cmd_history, cmd_index, cmd_init, cmd_process, cmd_search
from memory.database import _local
from memory.vault import init_vault

# ── Helpers ──────────────────────────────────────────────────────────────


def _vault():
    _local.conn = None
    tmp = tempfile.TemporaryDirectory()
    vp = Path(tmp.name) / "test-vault"
    init_vault(vp)
    return vp, tmp


def _ns(**kwargs):
    return argparse.Namespace(**kwargs)


@pytest.fixture(autouse=True)
def reset_db():
    _local.conn = None
    yield
    if _local.conn is not None:
        _local.conn.close()
        _local.conn = None


# ── init ─────────────────────────────────────────────────────────────────


def test_cmd_init_creates_vault():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "new-vault"
        args = _ns(path=str(p), vault=None)
        cmd_init(args)
        assert (p / "_index.md").exists()
        assert (p / "data/memory.db").exists()


def test_cmd_init_default_path(monkeypatch):
    with tempfile.TemporaryDirectory() as tmp:
        monkeypatch.setattr("memory.config.CONFIG_DIR", Path(tmp))
        args = _ns(path=None, vault=None)
        cmd_init(args)
        vault_path = Path(tmp) / "vault"
        assert vault_path.exists()


def test_cmd_init_existing_raises():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "_index.md").write_text("")
        args = _ns(path=str(p), vault=None)
        with pytest.raises(SystemExit):
            cmd_init(args)


# ── health ───────────────────────────────────────────────────────────────


def test_cmd_health(capsys):
    vp, tmp = _vault()
    args = _ns(vault=vp)
    (vp / "04-Knowledge/test.md").write_text("# Test Note\n[[other]]")
    cmd_health(args)
    captured = capsys.readouterr().out
    assert "Notes:" in captured
    assert "Connected:" in captured
    tmp.cleanup()


# ── doctor ───────────────────────────────────────────────────────────────


def test_cmd_doctor_no_vault(capsys):
    args = _ns(vault=Path("/nonexistent/vault/path"))
    with pytest.raises(SystemExit):
        cmd_doctor(args)


def test_cmd_doctor_ok(capsys):
    vp, tmp = _vault()
    args = _ns(vault=vp)
    cmd_doctor(args)
    captured = capsys.readouterr().out
    assert "No issues found" in captured
    tmp.cleanup()


# ── index (dry-run) ──────────────────────────────────────────────────────


def test_cmd_index_dry_run(capsys):
    vp, tmp = _vault()
    (vp / "04-Knowledge/test.md").write_text("---\ntags: [test]\n---\n# Test Note\nHello.")
    args = _ns(vault=vp, apply=False, dry_run=True)
    cmd_index(args)
    captured = capsys.readouterr().out
    assert "Files:" in captured
    assert "Not in DB:" in captured
    tmp.cleanup()


# ── process (dry-run) ────────────────────────────────────────────────────


def test_cmd_process_dry_run(capsys):
    vp, tmp = _vault()
    (vp / "raw" / "test-source.md").write_text(
        "# Test Source\nContent about RAG and memory systems."
    )
    args = _ns(vault=vp, force=False, dry_run=True, limit=0)
    cmd_process(args)
    captured = capsys.readouterr().out
    assert "Processed:" in captured or "No raw sources to process." in captured
    tmp.cleanup()


# ── search ───────────────────────────────────────────────────────────────


def test_cmd_search_empty(capsys):
    vp, tmp = _vault()
    args = _ns(vault=vp, query="nothing", limit=10)
    cmd_search(args)
    captured = capsys.readouterr().out
    assert "Found 0 results" in captured
    tmp.cleanup()


# ── history ──────────────────────────────────────────────────────────────


def _make_snapshot(title="Test", content="Body", status="draft", tags=None, vault_path="test.md"):
    return {
        "schema_version": 1,
        "title": title,
        "content": content,
        "status": status,
        "tags": tags or [],
        "importance": 1,
        "vault_path": vault_path,
        "deleted": False,
    }


def _create_mem(vp):
    from memory.database import get_db
    from memory.history import HistoryService

    db = get_db(vp)
    svc = HistoryService(db)
    svc.create_memory(
        memory_id="mem-1",
        snapshot=_make_snapshot(),
        actor_type="human",
        executed_by="zserverai",
        initiated_by="zserverai",
    )
    return svc


def test_history_list(capsys):
    vp, tmp = _vault()
    _create_mem(vp)
    args = _ns(
        vault=vp,
        history_cmd="list",
        memory_id="mem-1",
        limit=50,
        offset=0,
        json=False,
    )
    result = cmd_history(args)
    assert result == 0
    captured = capsys.readouterr().out
    assert "Version" in captured
    tmp.cleanup()


def test_history_list_json(capsys):
    vp, tmp = _vault()
    _create_mem(vp)
    args = _ns(
        vault=vp,
        history_cmd="list",
        memory_id="mem-1",
        limit=50,
        offset=0,
        json=True,
    )
    result = cmd_history(args)
    assert result == 0
    import json as _json
    data = _json.loads(capsys.readouterr().out)
    assert data["total"] == 1
    assert data["entries"][0]["memory_id"] == "mem-1"
    tmp.cleanup()


def test_history_diff(capsys):
    vp, tmp = _vault()
    svc = _create_mem(vp)
    svc.update_memory(
        memory_id="mem-1",
        snapshot=_make_snapshot(title="V2"),
        expected_version=1,
        actor_type="human",
        executed_by="zserverai",
        initiated_by="zserverai",
    )
    args = _ns(
        vault=vp,
        history_cmd="diff",
        memory_id="mem-1",
        version_a=1,
        version_b=2,
        json=False,
    )
    result = cmd_history(args)
    assert result == 0
    captured = capsys.readouterr().out
    assert "title" in captured
    tmp.cleanup()


def test_history_diff_json(capsys):
    vp, tmp = _vault()
    svc = _create_mem(vp)
    svc.update_memory(
        memory_id="mem-1",
        snapshot=_make_snapshot(title="V2"),
        expected_version=1,
        actor_type="human",
        executed_by="zserverai",
        initiated_by="zserverai",
    )
    args = _ns(
        vault=vp,
        history_cmd="diff",
        memory_id="mem-1",
        version_a=1,
        version_b=2,
        json=True,
    )
    result = cmd_history(args)
    assert result == 0
    import json as _json
    diffs = _json.loads(capsys.readouterr().out)
    assert any(d["field"] == "title" for d in diffs)
    tmp.cleanup()


def test_history_rollback(capsys, monkeypatch):
    vp, tmp = _vault()
    svc = _create_mem(vp)
    svc.update_memory(
        memory_id="mem-1",
        snapshot=_make_snapshot(title="V2"),
        expected_version=1,
        actor_type="human",
        executed_by="zserverai",
        initiated_by="zserverai",
    )
    args = _ns(
        vault=vp,
        history_cmd="rollback",
        memory_id="mem-1",
        target_version=1,
        expected_version=2,
        actor_type="human",
        executed_by="zserverai",
        initiated_by="zserverai",
        reason="revert",
        yes=True,
        json=False,
    )
    result = cmd_history(args)
    assert result == 0
    captured = capsys.readouterr().out
    assert "Rollback complete" in captured
    tmp.cleanup()


def test_history_rollback_json(capsys):
    vp, tmp = _vault()
    svc = _create_mem(vp)
    svc.update_memory(
        memory_id="mem-1",
        snapshot=_make_snapshot(title="V2"),
        expected_version=1,
        actor_type="human",
        executed_by="zserverai",
        initiated_by="zserverai",
    )
    args = _ns(
        vault=vp,
        history_cmd="rollback",
        memory_id="mem-1",
        target_version=1,
        expected_version=2,
        actor_type="human",
        executed_by="zserverai",
        initiated_by="zserverai",
        reason="revert",
        yes=True,
        json=True,
    )
    result = cmd_history(args)
    assert result == 0
    import json as _json
    data = _json.loads(capsys.readouterr().out)
    assert data["changed"] is True
    assert data["entry"]["version"] == 3
    tmp.cleanup()


def test_history_no_cmd(capsys):
    vp, tmp = _vault()
    args = _ns(vault=vp, history_cmd=None)
    result = cmd_history(args)
    assert result == 1
    tmp.cleanup()


def test_restore_vault_snapshot_writes_markdown_atomically(tmp_path):
    from memory.cli import _restore_vault_snapshot

    restored = _restore_vault_snapshot(
        tmp_path,
        {
            "vault_path": "notes/example.md",
            "content": "---\\ntitle: Original\\nstatus: approved\\n---\\n\\n# Original\\n",
        },
    )
    assert restored == tmp_path / "notes/example.md"
    assert restored.read_text(encoding="utf-8").startswith("---\\ntitle: Original")
    assert not list(restored.parent.glob("*.rollback.tmp"))


def test_restore_vault_snapshot_rejects_path_traversal(tmp_path):
    from memory.cli import _restore_vault_snapshot

    with pytest.raises(ValueError, match="escapes"):
        _restore_vault_snapshot(
            tmp_path,
            {"vault_path": "../outside.md", "content": "# Unsafe"},
        )



def test_remove_vault_snapshot_deletes_tombstoned_markdown(tmp_path):
    from memory.cli import _remove_vault_snapshot

    target = tmp_path / "notes" / "deleted.md"
    target.parent.mkdir()
    target.write_text("# Deleted", encoding="utf-8")

    removed = _remove_vault_snapshot(
        tmp_path,
        {"vault_path": "notes/deleted.md", "deleted": True},
    )
    assert removed == target
    assert not target.exists()


def test_remove_vault_snapshot_rejects_path_traversal(tmp_path):
    from memory.cli import _remove_vault_snapshot

    with pytest.raises(ValueError, match="escapes"):
        _remove_vault_snapshot(
            tmp_path,
            {"vault_path": "../outside.md", "deleted": True},
        )



def test_cmd_search_can_find_verified_auto_notes(capsys):
    from memory.indexer import index_vault

    vp, tmp = _vault()
    generated = vp / "wiki" / "generated" / "sqlite-search.md"
    generated.parent.mkdir(parents=True, exist_ok=True)
    generated.write_text(
        "---\ntitle: SQLite Search\nstatus: verified-auto\n---\n\n"
        "# SQLite Search\nGenerated notes use SQLite FTS5.\n",
        encoding="utf-8",
    )
    index_vault(vp, apply=True)

    args = _ns(vault=vp, query="SQLite", limit=10, status="verified-auto")
    cmd_search(args)

    captured = capsys.readouterr().out
    assert "Found 1 results" in captured
    assert "SQLite Search" in captured
    tmp.cleanup()


def test_cmd_search_keeps_approved_as_default(capsys):
    vp, tmp = _vault()
    generated = vp / "wiki" / "generated" / "unapproved.md"
    generated.parent.mkdir(parents=True, exist_ok=True)
    generated.write_text(
        "---\ntitle: Unapproved Note\nstatus: verified-auto\n---\n\n"
        "# Unapproved Note\nSQLite content.\n",
        encoding="utf-8",
    )
    from memory.indexer import index_vault

    index_vault(vp, apply=True)
    args = _ns(vault=vp, query="SQLite", limit=10)
    cmd_search(args)

    assert "Found 0 results" in capsys.readouterr().out
    tmp.cleanup()



def test_history_check_reports_vault_drift(capsys):
    vp, tmp = _vault()
    note = vp / "04-Knowledge" / "tracked.md"
    note.write_text("# Original", encoding="utf-8")
    _create_mem(vp)
    # The helper memory snapshot in this test points at test.md; create that exact path.
    tracked = vp / "test.md"
    tracked.write_text("Body", encoding="utf-8")
    tracked.write_text("Edited", encoding="utf-8")
    args = _ns(vault=vp, memory_id="mem-1", json=False)
    from memory.cli import _cmd_history_check

    assert _cmd_history_check(args, vp) == 1
    assert "modified" in capsys.readouterr().out
    tmp.cleanup()


def test_cmd_process_indexes_and_commits_changed_vault_paths(monkeypatch, capsys):
    vp, tmp = _vault()
    raw = vp / "raw"
    raw.mkdir(exist_ok=True)
    (raw / "customer-source.md").write_text(
        "# Customer Source\\n\\nThis source discusses Python automation, memory systems, and retrieval workflows with enough detail for a summary.",
        encoding="utf-8",
    )
    calls = []
    monkeypatch.setattr(
        "memory.cli.git_commit_with_history",
        lambda **kwargs: calls.append(kwargs) or "commit-sha",
    )
    args = _ns(vault=vp, force=False, dry_run=False, limit=0)
    cmd_process(args)
    output = capsys.readouterr().out
    assert "Vault files indexed" in output
    assert calls
    paths = {path.relative_to(vp).as_posix() for path in calls[0]["affected_paths"]}
    assert "raw/customer-source.md" in paths
    assert any(path.startswith("wiki/generated/") for path in paths)
    tmp.cleanup()


def test_cmd_index_commits_changed_indexed_files(monkeypatch, capsys):
    vp, tmp = _vault()
    note = vp / "04-Knowledge" / "index-me.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text("# Index Me\\n\\nA useful note about local-first memory.", encoding="utf-8")
    calls = []
    monkeypatch.setattr(
        "memory.cli.git_commit_with_history",
        lambda **kwargs: calls.append(kwargs) or "commit-sha",
    )
    args = _ns(vault=vp, apply=True, dry_run=False)
    cmd_index(args)
    output = capsys.readouterr().out
    assert "Git commits created: 1" in output
    assert len(calls) == 1
    assert calls[0]["change_type"] == "index"
    assert calls[0]["affected_paths"] == [note]
    assert calls[0]["memory_id"]
    assert calls[0]["change_id"]
    tmp.cleanup()


def test_cmd_index_dry_run_does_not_commit(monkeypatch, capsys):
    vp, tmp = _vault()
    note = vp / "04-Knowledge" / "index-me.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text("# Index Me\\n\\nA useful note.", encoding="utf-8")
    calls = []
    monkeypatch.setattr(
        "memory.cli.git_commit_with_history",
        lambda **kwargs: calls.append(kwargs) or "commit-sha",
    )
    args = _ns(vault=vp, apply=False, dry_run=True)
    cmd_index(args)
    capsys.readouterr()
    assert calls == []
    tmp.cleanup()
