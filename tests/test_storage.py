from __future__ import annotations

import pytest

from app.storage import database


def test_database_schema_and_knowledge_search(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.sqlite3")
    database.init_db()
    item_id = database.save_knowledge("MCP basics", "MCP standardizes AI tool integrations.", "https://example.com")
    assert item_id == 1
    results = database.search_knowledge("standardizes integrations")
    assert len(results) == 1
    assert results[0]["title"] == "MCP basics"


def test_approval_lifecycle(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.sqlite3")
    database.init_db()
    approval_id = database.create_approval("example__write", {"value": 1})
    assert database.list_approvals("pending")[0]["id"] == approval_id
    database.update_approval(approval_id, "approved")
    assert database.list_approvals("approved")[0]["id"] == approval_id


def test_invalid_approval_status(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.sqlite3")
    database.init_db()
    with pytest.raises(ValueError):
        database.update_approval(1, "maybe")


def test_conversation_messages_can_be_reloaded(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.sqlite3")
    database.init_db()
    database.create_conversation("conversation-1", "MCP research")
    database.save_message("conversation-1", "user", "Research MCP")
    database.save_message("conversation-1", "assistant", "MCP is a protocol.")
    assert database.get_messages("conversation-1") == [
        {"role": "user", "content": "Research MCP"},
        {"role": "assistant", "content": "MCP is a protocol."},
    ]


def test_list_limits_are_bounded(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.sqlite3")
    database.init_db()
    assert database.list_conversations(-10) == []
    assert database.list_executions(100000) == []
