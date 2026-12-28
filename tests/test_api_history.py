"""Tests for the history REST API endpoints."""

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_VAULT = Path(tempfile.mkdtemp())
os.environ["MEMORY_VAULT"] = str(TEST_VAULT)

from memory.api.server import VAULT_PATH, app  # noqa: E402
from memory.database import get_db, init_db  # noqa: E402
from memory.history import HistoryService  # noqa: E402

init_db(VAULT_PATH)


def _make_snapshot(title="Test", content="Content", status="approved"):
    return {
        "schema_version": 1,
        "title": title,
        "content": content,
        "status": status,
        "tags": ["test"],
        "importance": 3,
        "vault_path": "notes/test.md",
        "deleted": False,
    }


@pytest.fixture(autouse=True)
def clear_db():
    yield
    db = get_db(VAULT_PATH)
    db.execute("DELETE FROM memory_history")
    db.execute("DELETE FROM memory_relationships")
    db.execute("DELETE FROM memories")
    db.commit()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def service():
    db = get_db(VAULT_PATH)
    return HistoryService(db)


def test_list_history(client, service):
    service.create_memory(
        memory_id="mem-1",
        snapshot=_make_snapshot(),
        actor_type="human",
        executed_by="zserverai",
        initiated_by="zserverai",
    )

    response = client.get("/v1/memories/mem-1/history")
    assert response.status_code == 200
    data = response.json()
    assert "entries" in data
    assert len(data["entries"]) == 1


def test_diff_history(client, service):
    service.create_memory(
        memory_id="mem-1",
        snapshot=_make_snapshot(title="V1"),
        actor_type="human",
        executed_by="zserverai",
        initiated_by="zserverai",
    )

    service.update_memory(
        memory_id="mem-1",
        snapshot=_make_snapshot(title="V2"),
        expected_version=1,
        actor_type="human",
        executed_by="zserverai",
        initiated_by="zserverai",
    )

    response = client.get("/v1/memories/mem-1/history/diff?a=1&b=2")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0


def test_rollback_history(client, service):
    service.create_memory(
        memory_id="mem-1",
        snapshot=_make_snapshot(title="V1"),
        actor_type="human",
        executed_by="zserverai",
        initiated_by="zserverai",
    )

    response = client.post(
        "/v1/memories/mem-1/history/rollback",
        json={
            "target_version": 1,
            "expected_version": 1,
            "actor_type": "human",
            "executed_by": "zserverai",
            "initiated_by": "zserverai",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["changed"] is True


def test_history_routes_require_configured_bearer_token(client, service, monkeypatch, tmp_path):
    from memory import config

    token_file = tmp_path / "api-token"
    token_file.write_text("test-secret", encoding="utf-8")
    monkeypatch.setattr(config, "TOKEN_PATH", token_file)

    service.create_memory(
        memory_id="auth-memory",
        snapshot=_make_snapshot(),
        actor_type="human",
        executed_by="test",
        initiated_by="test",
    )
    routes = [
        ("GET", "/v1/memories/auth-memory/history", None),
        ("GET", "/v1/memories/auth-memory/history/diff?a=1&b=1", None),
        (
            "POST",
            "/v1/memories/auth-memory/history/rollback",
            {
                "target_version": 1,
                "expected_version": 1,
                "actor_type": "human",
                "executed_by": "test",
                "initiated_by": "test",
            },
        ),
    ]
    for method, url, body in routes:
        response = client.request(method, url, json=body)
        assert response.status_code == 401

    headers = {"Authorization": "Bearer test-secret"}
    response = client.get(routes[0][1], headers=headers)
    assert response.status_code == 200


def test_list_history_total_is_not_page_length(client, service):
    service.create_memory(
        memory_id="paged-memory",
        snapshot=_make_snapshot(title="V1"),
        actor_type="system",
        executed_by="test",
    )
    service.update_memory(
        memory_id="paged-memory",
        snapshot=_make_snapshot(title="V2"),
        expected_version=1,
        actor_type="system",
        executed_by="test",
    )
    response = client.get("/v1/memories/paged-memory/history?limit=1&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert len(data["entries"]) == 1
    assert data["total"] == 2
