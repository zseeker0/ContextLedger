"""Read-only checks for divergence between vault files and recorded memory history."""

import json
from pathlib import Path

from memory.database import get_db


def check_drift(vault_path: Path, memory_id: str | None = None) -> list[dict]:
    """Compare each latest history snapshot with its vault file without changing either."""
    root = Path(vault_path).resolve()
    db = get_db(root)
    query = """
        SELECT h.memory_id, h.version, h.snapshot
        FROM memory_history AS h
        JOIN (
            SELECT memory_id, MAX(version) AS version
            FROM memory_history
            GROUP BY memory_id
        ) AS latest
          ON latest.memory_id = h.memory_id AND latest.version = h.version
    """
    params = ()
    if memory_id:
        query += " WHERE h.memory_id = ?"
        params = (memory_id,)
    query += " ORDER BY h.memory_id"

    results = []
    for row in db.execute(query, params).fetchall():
        snapshot = json.loads(row["snapshot"])
        relative = snapshot.get("vault_path")
        item = {
            "memory_id": row["memory_id"],
            "version": row["version"],
            "vault_path": relative,
        }
        if not isinstance(relative, str) or not relative.strip():
            item.update(status="invalid_path", message="History snapshot has no valid vault path.")
            results.append(item)
            continue

        destination = (root / relative).resolve()
        try:
            destination.relative_to(root)
        except ValueError:
            item.update(status="unsafe_path", message="History path resolves outside the vault.")
            results.append(item)
            continue

        deleted = snapshot.get("deleted") is True
        if not destination.exists():
            item.update(
                status="clean" if deleted else "missing",
                message="Deleted file is absent as expected." if deleted else "Tracked file is missing.",
            )
        elif not destination.is_file():
            item.update(status="not_a_file", message="Tracked path exists but is not a file.")
        elif deleted:
            item.update(status="deleted_file_present", message="History marks this memory deleted, but the file exists.")
        else:
            try:
                actual = destination.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                item.update(status="unreadable", message=f"Could not read tracked file: {exc}")
            else:
                expected = snapshot.get("content")
                if actual == expected:
                    item.update(status="clean", message="Vault file matches the latest recorded snapshot.")
                else:
                    item.update(status="modified", message="Vault file differs from the latest recorded snapshot.")
        results.append(item)
    return results
