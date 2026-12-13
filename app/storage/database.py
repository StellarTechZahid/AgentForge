from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any
from app.core.config import DB_PATH


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(conversation_id) REFERENCES conversations(id)
        );
        CREATE TABLE IF NOT EXISTS executions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            tool_name TEXT,
            server_name TEXT,
            status TEXT NOT NULL,
            duration_ms INTEGER DEFAULT 0,
            detail TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS knowledge (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            source_url TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS approvals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tool_name TEXT NOT NULL,
            arguments TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL
        );
        """)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_conversation(conversation_id: str, title: str) -> None:
    with connect() as conn:
        conn.execute("INSERT OR IGNORE INTO conversations(id,title,created_at) VALUES(?,?,?)",
                     (conversation_id, title[:100], now_iso()))


def save_message(conversation_id: str, role: str, content: str) -> None:
    with connect() as conn:
        conn.execute("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                     (conversation_id, role, content, now_iso()))


def get_messages(conversation_id: str) -> list[dict[str, str]]:
    with connect() as conn:
        rows = conn.execute("SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id",
                            (conversation_id,)).fetchall()
    return [dict(row) for row in rows]


def list_conversations(limit: int = 30) -> list[dict[str, Any]]:
    limit = max(1, min(int(limit), 200))
    with connect() as conn:
        rows = conn.execute("SELECT id,title,created_at FROM conversations ORDER BY created_at DESC LIMIT ?",
                            (limit,)).fetchall()
    return [dict(row) for row in rows]


def log_execution(provider: str, model: str, status: str, tool_name: str | None = None,
                  server_name: str | None = None, duration_ms: int = 0,
                  detail: str = "", conversation_id: str | None = None) -> None:
    with connect() as conn:
        conn.execute("""INSERT INTO executions(conversation_id,provider,model,tool_name,server_name,
                      status,duration_ms,detail,created_at) VALUES(?,?,?,?,?,?,?,?,?)""",
                     (conversation_id, provider, model, tool_name, server_name, status,
                      duration_ms, detail[:4000], now_iso()))


def list_executions(limit: int = 100) -> list[dict[str, Any]]:
    limit = max(1, min(int(limit), 500))
    with connect() as conn:
        rows = conn.execute("SELECT * FROM executions ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


def save_knowledge(title: str, content: str, source_url: str | None = None) -> int:
    with connect() as conn:
        cur = conn.execute("INSERT INTO knowledge(title,content,source_url,created_at) VALUES(?,?,?,?)",
                            (title[:300], content, source_url, now_iso()))
        return int(cur.lastrowid)


def search_knowledge(query: str, limit: int = 8) -> list[dict[str, Any]]:
    # Lightweight keyword search for the local-first release. Replace with pgvector for scale.
    terms = [t.strip() for t in query.split() if len(t.strip()) > 2][:8]
    if not terms:
        return []
    where = " OR ".join(["title LIKE ? OR content LIKE ?"] * len(terms))
    params: list[Any] = []
    for term in terms:
        params.extend([f"%{term}%", f"%{term}%"])
    params.append(limit)
    with connect() as conn:
        rows = conn.execute(f"SELECT id,title,content,source_url,created_at FROM knowledge WHERE {where} ORDER BY id DESC LIMIT ?",
                            params).fetchall()
    return [dict(row) for row in rows]


def create_approval(tool_name: str, arguments: dict[str, Any]) -> int:
    with connect() as conn:
        cur = conn.execute("INSERT INTO approvals(tool_name,arguments,status,created_at) VALUES(?,?,?,?)",
                           (tool_name, json.dumps(arguments), "pending", now_iso()))
        return int(cur.lastrowid)


def list_approvals(status: str | None = None) -> list[dict[str, Any]]:
    with connect() as conn:
        if status:
            rows = conn.execute("SELECT * FROM approvals WHERE status=? ORDER BY id DESC", (status,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM approvals ORDER BY id DESC").fetchall()
    return [dict(row) for row in rows]


def update_approval(approval_id: int, status: str) -> None:
    if status not in {"approved", "rejected"}:
        raise ValueError("Invalid approval status")
    with connect() as conn:
        conn.execute("UPDATE approvals SET status=? WHERE id=?", (status, approval_id))
