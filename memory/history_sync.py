"""Synchronize a history mutation snapshot with its Markdown vault file and Git."""

import os
import tempfile
from pathlib import Path

from memory.review import git_commit_with_history


def _snapshot_path(vault_path: Path, snapshot: dict) -> Path | None:
    relative_path = snapshot.get("vault_path")
    if not relative_path:
        return None
    root = Path(vault_path).resolve()
    destination = (root / relative_path).resolve()
    try:
        destination.relative_to(root)
    except ValueError as exc:
        raise ValueError("Snapshot vault_path escapes the vault directory") from exc
    return destination


def sync_history_entry(
    vault_path: Path, entry, previous_snapshot: dict | None = None
) -> tuple[str | None, str | None]:
    """Apply a history snapshot to disk and commit only its affected paths.

    SQLite remains authoritative. A file/Git synchronization problem is returned
    as a warning and does not undo the already-committed history mutation.
    """
    snapshot = entry.snapshot
    try:
        destination = _snapshot_path(vault_path, snapshot)
        previous_destination = (
            _snapshot_path(vault_path, previous_snapshot)
            if previous_snapshot
            else None
        )
    except ValueError as exc:
        return None, f"database history committed but vault synchronization failed: {exc}"

    if destination is None:
        return None, None

    affected_paths = []
    try:
        # A rollback can also undo a vault-path move. Remove the file at the
        # pre-rollback path before restoring the target snapshot at its path.
        if (
            previous_destination is not None
            and previous_destination != destination
            and previous_destination.is_file()
        ):
            previous_destination.unlink()
            affected_paths.append(previous_destination)

        if snapshot.get("deleted"):
            if destination.is_file():
                destination.unlink()
                affected_paths.append(destination)
        else:
            content = snapshot.get("content")
            if not isinstance(content, str):
                raise ValueError("Snapshot content must be text")
            if not (
                destination.is_file()
                and destination.read_text(encoding="utf-8") == content
            ):
                destination.parent.mkdir(parents=True, exist_ok=True)
                temp_name = None
                try:
                    with tempfile.NamedTemporaryFile(
                        mode="w",
                        encoding="utf-8",
                        dir=destination.parent,
                        prefix=f".{destination.name}.",
                        suffix=".history.tmp",
                        delete=False,
                    ) as temp_file:
                        temp_name = temp_file.name
                        temp_file.write(content)
                        temp_file.flush()
                        os.fsync(temp_file.fileno())
                    os.replace(temp_name, destination)
                finally:
                    if temp_name and os.path.exists(temp_name):
                        os.unlink(temp_name)
                affected_paths.append(destination)
    except (OSError, ValueError) as exc:
        return None, f"database history committed but vault synchronization failed: {exc}"

    if not affected_paths:
        return None, None

    git_sha = git_commit_with_history(
        vault_path=Path(vault_path),
        affected_paths=affected_paths,
        change_id=entry.change_id,
        memory_id=entry.memory_id,
        change_type=entry.change_type,
        memory_title=snapshot.get("title", entry.memory_id),
    )
    if git_sha is None and (Path(vault_path) / ".git").exists():
        return None, "vault synchronized but Git commit was not created; database history is preserved"
    return git_sha, None
