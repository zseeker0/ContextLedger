import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from memory.database import get_db
from memory.history import HistoryService
from memory.models import MemoryCreate, MemoryResponse, MemoryUpdate


def _row_to_memory(row) -> MemoryResponse:
    return MemoryResponse(
        id=row["id"],
        type=row["type"],
        title=row["title"],
        content=row["content"],
        source=row["source"],
        importance=row["importance"],
        tags=json.loads(row["tags"]) if row["tags"] else [],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        accessed_at=row["accessed_at"],
        access_count=row["access_count"],
        archived=bool(row["archived"]),
        vault_path=row["vault_path"],
        deleted_at=row["deleted_at"] if "deleted_at" in row.keys() else None,
        status=row["status"] if "status" in row.keys() else "approved",
        content_hash=row["content_hash"] if "content_hash" in row.keys() else None,
        source_type=row["source_type"] if "source_type" in row.keys() else "manual",
        source_uri=row["source_uri"] if "source_uri" in row.keys() else None,
        captured_at=row["captured_at"] if "captured_at" in row.keys() else None,
        confidentiality=row["confidentiality"] if "confidentiality" in row.keys() else "confidential",
    )


def _history_snapshot(row, **overrides) -> dict:
    snapshot = {
        "schema_version": 1,
        "title": row["title"],
        "content": row["content"],
        "status": row["status"] if "status" in row.keys() else "approved",
        "tags": json.loads(row["tags"]) if row["tags"] else [],
        "importance": row["importance"],
        "vault_path": row["vault_path"],
        "deleted": bool(row["deleted_at"]) if "deleted_at" in row.keys() else bool(row["archived"]),
    }
    snapshot.update(overrides)
    return snapshot


def _current_history_version(db, memory_id: str) -> int:
    row = db.execute(
        "SELECT COALESCE(MAX(version), 0) FROM memory_history WHERE memory_id=?",
        (memory_id,),
    ).fetchone()
    return int(row[0])


def create(vault_path: Path, m: MemoryCreate) -> MemoryResponse:
    db = get_db(vault_path)
    mid = str(uuid.uuid4())
    snapshot = {
        "schema_version": 1,
        "title": m.title,
        "content": m.content,
        "status": m.status,
        "tags": m.tags,
        "importance": m.importance,
        "vault_path": m.vault_path,
        "deleted": False,
    }
    HistoryService(db).create_memory(
        memory_id=mid,
        snapshot=snapshot,
        actor_type="system",
        executed_by="crud.create",
        reason="Created through the public CRUD interface",
        memory_fields={
            "type": m.type,
            "source": m.source,
            "content_hash": m.content_hash,
            "source_type": m.source_type,
            "source_uri": m.source_uri,
            "captured_at": m.captured_at,
            "confidentiality": m.confidentiality,
        },
    )
    row = db.execute("SELECT * FROM memories WHERE id=?", (mid,)).fetchone()
    return _row_to_memory(row)


def get(vault_path: Path, mid: str) -> Optional[MemoryResponse]:
    db = get_db(vault_path)
    row = db.execute("SELECT * FROM memories WHERE id=? AND archived=0", (mid,)).fetchone()
    if not row:
        return None
    db.execute(
        "UPDATE memories SET access_count=access_count+1, accessed_at=? WHERE id=?",
        (datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), mid),
    )
    db.commit()
    return _row_to_memory(row)


def update(vault_path: Path, mid: str, m: MemoryUpdate) -> Optional[MemoryResponse]:
    db = get_db(vault_path)
    existing = db.execute("SELECT * FROM memories WHERE id=? AND archived=0", (mid,)).fetchone()
    if not existing:
        return None
    if "status" in getattr(m, "model_fields_set", set()) and m.status != existing["status"]:
        HistoryService(db).change_status(
            memory_id=mid,
            new_status=m.status,
            expected_version=_current_history_version(db, mid),
            actor_type="system",
            executed_by="crud.update",
            reason="Status changed through the public CRUD interface",
        )
        existing = db.execute("SELECT * FROM memories WHERE id=? AND archived=0", (mid,)).fetchone()
        if not existing:
            return None
    fields = {}
    for field in ("type", "title", "content", "source", "importance", "vault_path"):
        val = getattr(m, field, None)
        if val is not None:
            fields[field] = val
    if m.tags is not None:
        fields["tags"] = json.dumps(m.tags)
    if not fields:
        return _row_to_memory(existing)

    snapshot = _history_snapshot(existing)
    for key, value in fields.items():
        if key in {"title", "content", "importance", "vault_path"}:
            snapshot[key] = value
        elif key == "tags":
            snapshot["tags"] = json.loads(value)
    version = _current_history_version(db, mid)
    HistoryService(db).update_memory(
        memory_id=mid,
        snapshot=snapshot,
        expected_version=version,
        actor_type="system",
        executed_by="crud.update",
        reason="Updated through the public CRUD interface",
    )
    # These legacy columns are deliberately outside the v0.2 snapshot contract.
    # Keep their existing behavior without changing the tracked history fields.
    legacy = {k: v for k, v in fields.items() if k in {"type", "source"}}
    if legacy:
        clause = ", ".join(f"{key}=?" for key in legacy)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        db.execute(
            f"UPDATE memories SET {clause}, updated_at=? WHERE id=?",
            [*legacy.values(), now, mid],
        )
        db.commit()
    return _row_to_memory(db.execute("SELECT * FROM memories WHERE id=?", (mid,)).fetchone())


def archive(vault_path: Path, mid: str) -> bool:
    db = get_db(vault_path)
    existing = db.execute("SELECT * FROM memories WHERE id=? AND archived=0", (mid,)).fetchone()
    if not existing:
        return False
    HistoryService(db).delete_memory(
        memory_id=mid,
        expected_version=_current_history_version(db, mid),
        actor_type="system",
        executed_by="crud.archive",
        reason="Archived through the public CRUD interface",
    )
    return True


def find_by_vault_path(vault_path_root: Path, vault_path: str) -> Optional[MemoryResponse]:
    db = get_db(vault_path_root)
    row = db.execute(
        "SELECT * FROM memories WHERE vault_path=? AND archived=0", (vault_path,)
    ).fetchone()
    if row:
        return _row_to_memory(row)
    return None


def find_by_content_hash(vault_path_root: Path, content_hash: str) -> Optional[dict]:
    """Find existing memory by content hash for idempotent capture."""
    db = get_db(vault_path_root)
    row = db.execute(
        "SELECT id, title, vault_path, status FROM memories WHERE content_hash=? AND archived=0",
        (content_hash,)
    ).fetchone()
    if row:
        return {"id": row["id"], "title": row["title"], "vault_path": row["vault_path"], "status": row["status"]}
    return None


def upsert_by_vault_path(vault_path_root: Path, vault_path: str, m: MemoryCreate) -> MemoryResponse:
    existing = find_by_vault_path(vault_path_root, vault_path)
    if existing:
        um = MemoryUpdate(
            type=m.type,
            title=m.title,
            content=m.content,
            source=m.source,
            importance=m.importance,
            tags=m.tags,
            vault_path=vault_path,
        )
        update(vault_path_root, existing.id, um)
        db = get_db(vault_path_root)
        # Review status changes are recorded by memory.review.transition().
        # Indexing pipeline states (captured/processed/verified-auto) are not
        # review transitions and must not be forced through the review state machine.
        db.execute(
            """UPDATE memories SET content_hash=?, source_type=?, source_uri=?,
               captured_at=?, confidentiality=? WHERE id=?""",
            (m.content_hash, m.source_type, m.source_uri,
             m.captured_at, m.confidentiality, existing.id),
        )
        db.commit()
        return _row_to_memory(db.execute("SELECT * FROM memories WHERE id=?", (existing.id,)).fetchone())
    c = m.model_copy(update={"vault_path": vault_path})
    return create(vault_path_root, c)


def replace_relationships(
    vault_path_root: Path, source_id: str, relationships: list[tuple[str, str]]
) -> int:
    db = get_db(vault_path_root)
    db.execute(
        "DELETE FROM memory_relationships WHERE source_id=? AND relationship_type IN (?, ?)",
        (source_id, "wikilink", "hub"),
    )
    count = 0
    for target_id, relationship_type in relationships:
        if target_id == source_id:
            continue
        db.execute(
            "INSERT INTO memory_relationships (id, source_id, target_id, relationship_type) VALUES (?, ?, ?, ?)",
            (str(uuid.uuid4()), source_id, target_id, relationship_type),
        )
        count += 1
    db.commit()
    return count


def get_stats(vault_path_root: Path) -> dict:
    db = get_db(vault_path_root)
    total = db.execute("SELECT COUNT(*) FROM memories WHERE archived=0").fetchone()[0]
    by_type = dict(
        db.execute("SELECT type, COUNT(*) FROM memories WHERE archived=0 GROUP BY type").fetchall()
    )
    by_source = dict(
        db.execute(
            "SELECT source, COUNT(*) FROM memories WHERE archived=0 GROUP BY source"
        ).fetchall()
    )
    rels = db.execute("SELECT COUNT(*) FROM memory_relationships").fetchone()[0]
    db_size = db.execute(
        "SELECT page_count * page_size FROM pragma_page_count, pragma_page_size"
    ).fetchone()[0]
    return {
        "total_memories": total,
        "by_type": by_type,
        "by_source": by_source,
        "total_relationships": rels,
        "db_size_bytes": db_size,
        "health": "ok",
    }
