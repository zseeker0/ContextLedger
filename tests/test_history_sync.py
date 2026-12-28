from types import SimpleNamespace

from memory import history_sync


def _entry(snapshot, change_type="rollback"):
    return SimpleNamespace(
        snapshot=snapshot,
        change_id="change-1",
        memory_id="memory-1",
        change_type=change_type,
    )


def test_sync_history_entry_restores_markdown_and_commits_only_that_path(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(
        history_sync,
        "git_commit_with_history",
        lambda **kwargs: calls.append(kwargs) or "abc123",
    )
    sha, warning = history_sync.sync_history_entry(
        tmp_path,
        _entry({"vault_path": "notes/item.md", "content": "# Restored", "title": "Item"}),
    )

    target = tmp_path / "notes" / "item.md"
    assert target.read_text(encoding="utf-8") == "# Restored"
    assert sha == "abc123"
    assert warning is None
    assert calls[0]["affected_paths"] == [target]
    assert calls[0]["change_id"] == "change-1"


def test_sync_history_entry_removes_tombstoned_markdown(tmp_path, monkeypatch):
    target = tmp_path / "notes" / "deleted.md"
    target.parent.mkdir()
    target.write_text("# Deleted", encoding="utf-8")
    monkeypatch.setattr(history_sync, "git_commit_with_history", lambda **kwargs: "def456")

    sha, warning = history_sync.sync_history_entry(
        tmp_path,
        _entry({"vault_path": "notes/deleted.md", "deleted": True, "title": "Deleted"}),
    )

    assert not target.exists()
    assert sha == "def456"
    assert warning is None


def test_sync_history_entry_rejects_path_traversal(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(history_sync, "git_commit_with_history", lambda **kwargs: calls.append(kwargs))
    sha, warning = history_sync.sync_history_entry(
        tmp_path,
        _entry({"vault_path": "../outside.md", "content": "# Unsafe"}),
    )

    assert sha is None
    assert "escapes" in warning
    assert calls == []



def test_sync_history_entry_removes_previous_path_when_rollback_moves_memory(tmp_path, monkeypatch):
    previous = tmp_path / "approved" / "item.md"
    previous.parent.mkdir()
    previous.write_text("# Approved", encoding="utf-8")
    calls = []
    monkeypatch.setattr(
        history_sync,
        "git_commit_with_history",
        lambda **kwargs: calls.append(kwargs) or "move-sha",
    )

    sha, warning = history_sync.sync_history_entry(
        tmp_path,
        _entry({"vault_path": "drafts/item.md", "content": "# Draft", "title": "Item"}),
        previous_snapshot={"vault_path": "approved/item.md", "content": "# Approved"},
    )

    target = tmp_path / "drafts" / "item.md"
    assert not previous.exists()
    assert target.read_text(encoding="utf-8") == "# Draft"
    assert sha == "move-sha"
    assert warning is None
    assert set(calls[0]["affected_paths"]) == {previous, target}
