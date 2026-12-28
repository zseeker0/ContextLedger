from pathlib import Path

from memory.database import _local, get_db
from memory.history import HistoryService
from memory.drift import check_drift
from memory.vault import init_vault


def setup_function():
    _local.conn = None


def teardown_function():
    if _local.conn is not None:
        _local.conn.close()
        _local.conn = None


def _tracked(vault: Path, relative="04-Knowledge/item.md", content="# Original", deleted=False):
    path = vault / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if not deleted:
        path.write_text(content, encoding="utf-8")
    snapshot = {
        "schema_version": 1,
        "title": "Item",
        "content": content,
        "status": "approved",
        "tags": [],
        "importance": 3,
        "vault_path": relative,
        "deleted": deleted,
    }
    HistoryService(get_db(vault)).create_memory(
        memory_id="memory-1",
        snapshot=snapshot,
        actor_type="system",
        executed_by="test",
    )
    return path


def test_check_drift_reports_clean_file(tmp_path):
    vault = tmp_path / "vault"
    init_vault(vault)
    _tracked(vault)
    assert check_drift(vault)[0]["status"] == "clean"


def test_check_drift_reports_modified_file(tmp_path):
    vault = tmp_path / "vault"
    init_vault(vault)
    path = _tracked(vault)
    path.write_text("# Edited outside ContextLedger", encoding="utf-8")
    result = check_drift(vault)[0]
    assert result["status"] == "modified"
    assert "differs" in result["message"]


def test_check_drift_reports_missing_file(tmp_path):
    vault = tmp_path / "vault"
    init_vault(vault)
    _tracked(vault).unlink()
    assert check_drift(vault)[0]["status"] == "missing"


def test_check_drift_treats_deleted_file_as_clean_when_absent(tmp_path):
    vault = tmp_path / "vault"
    init_vault(vault)
    _tracked(vault, deleted=True)
    assert check_drift(vault)[0]["status"] == "clean"


def test_check_drift_flags_file_present_after_delete(tmp_path):
    vault = tmp_path / "vault"
    init_vault(vault)
    path = _tracked(vault)
    service = HistoryService(get_db(vault))
    service.delete_memory(
        "memory-1", expected_version=1, actor_type="system", executed_by="test"
    )
    assert path.exists()
    assert check_drift(vault)[0]["status"] == "deleted_file_present"


def test_check_drift_rejects_path_traversal(tmp_path):
    vault = tmp_path / "vault"
    init_vault(vault)
    _tracked(vault, relative="../outside.md")
    assert check_drift(vault)[0]["status"] == "unsafe_path"


def test_check_drift_can_filter_memory_id(tmp_path):
    vault = tmp_path / "vault"
    init_vault(vault)
    _tracked(vault)
    assert len(check_drift(vault, "memory-1")) == 1
    assert check_drift(vault, "not-found") == []
