"""Database setup with SQLite + FTS5 — Full schema"""
import sqlite3
import os
import json
import time
from pathlib import Path
from typing import Optional

DB_DIR = Path(__file__).parent.parent / "data"
DB_PATH = DB_DIR / "desktop.db"


def get_db_path() -> str:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    return str(DB_PATH)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA cache_size=-8000")  # 8MB cache
    return conn


def check_fts5() -> bool:
    """Check if FTS5 is available."""
    conn = get_connection()
    try:
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS _fts_test USING fts5(content TEXT)")
        conn.execute("DROP TABLE IF EXISTS _fts_test")
        return True
    except Exception:
        return False
    finally:
        conn.close()


def init_database():
    """Initialize all tables with full schema."""
    conn = get_connection()
    cursor = conn.cursor()

    # ========== 聊天 ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL DEFAULT '新对话',
            model TEXT,
            system_prompt TEXT,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
            content TEXT NOT NULL,
            tokens INTEGER DEFAULT 0,
            created_at REAL NOT NULL,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        )
    """)

    # ========== 记忆 ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS episodic_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_time REAL NOT NULL,
            summary TEXT NOT NULL,
            details TEXT,
            importance REAL DEFAULT 0.5,
            tags TEXT DEFAULT '[]',
            created_at REAL NOT NULL,
            accessed_at REAL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS semantic_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            value TEXT NOT NULL,
            category TEXT DEFAULT 'general',
            confidence REAL DEFAULT 1.0,
            source_type TEXT,
            source_id TEXT,
            access_count INTEGER DEFAULT 0,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS semantic_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_id INTEGER NOT NULL,
            to_id INTEGER NOT NULL,
            relation TEXT DEFAULT 'related',
            weight REAL DEFAULT 1.0,
            FOREIGN KEY (from_id) REFERENCES semantic_memory(id) ON DELETE CASCADE,
            FOREIGN KEY (to_id) REFERENCES semantic_memory(id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS procedural_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            steps TEXT NOT NULL,
            category TEXT DEFAULT 'general',
            success_count INTEGER DEFAULT 0,
            fail_count INTEGER DEFAULT 0,
            avg_duration_ms REAL DEFAULT 0,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL
        )
    """)

    # ========== 知识库 ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_docs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            source TEXT,
            file_path TEXT,
            doc_type TEXT DEFAULT 'text',
            size INTEGER DEFAULT 0,
            chunk_count INTEGER DEFAULT 0,
            created_at REAL NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            heading TEXT,
            chunk_index INTEGER DEFAULT 0,
            tokens INTEGER DEFAULT 0,
            FOREIGN KEY (doc_id) REFERENCES knowledge_docs(id) ON DELETE CASCADE
        )
    """)

    # FTS5 — 先检查是否已存在，避免重复创建错误
    existing_tables = [row[0] for row in cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    if 'knowledge_fts' not in existing_tables:
        try:
            cursor.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts USING fts5(
                    content, heading, doc_id UNINDEXED, tokenize='unicode61'
                )
            """)
        except Exception:
            print("Warning: FTS5 not available, falling back to LIKE search")
            # Create a regular table as fallback
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_fts_fallback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_id INTEGER,
                    content TEXT,
                    heading TEXT
                )
            """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chunk_id INTEGER NOT NULL,
            tag TEXT NOT NULL,
            FOREIGN KEY (chunk_id) REFERENCES knowledge_chunks(id) ON DELETE CASCADE
        )
    """)

    # ========== 技能 ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            code TEXT NOT NULL,
            category TEXT DEFAULT 'general',
            source TEXT DEFAULT 'builtin',
            version TEXT DEFAULT '1.0',
            usage_count INTEGER DEFAULT 0,
            avg_duration_ms REAL DEFAULT 0,
            enabled INTEGER DEFAULT 1,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL
        )
    """)

    # ========== 任务 ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'running', 'completed', 'failed')),
            plan TEXT,
            result TEXT,
            tokens_used INTEGER DEFAULT 0,
            created_at REAL NOT NULL,
            completed_at REAL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS task_steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER NOT NULL,
            step_index INTEGER DEFAULT 0,
            description TEXT,
            tool_used TEXT,
            status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'in_progress', 'completed', 'failed', 'skipped')),
            result TEXT,
            error TEXT,
            duration_ms REAL DEFAULT 0,
            started_at REAL,
            completed_at REAL,
            FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
        )
    """)

    # ========== 指标 ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            value REAL NOT NULL,
            tags TEXT DEFAULT '{}',
            recorded_at REAL NOT NULL
        )
    """)

    # ========== 模式追踪 ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usage_patterns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pattern_type TEXT NOT NULL,
            pattern_data TEXT NOT NULL,
            frequency INTEGER DEFAULT 1,
            first_seen REAL NOT NULL,
            last_seen REAL NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS error_patterns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            error_type TEXT NOT NULL,
            context TEXT,
            resolution TEXT,
            frequency INTEGER DEFAULT 1,
            learned_at REAL NOT NULL
        )
    """)

    # ========== 设置 ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at REAL NOT NULL
        )
    """)

    # ========== 记忆进化日志 ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memory_evolution_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_id INTEGER NOT NULL,
            memory_type TEXT NOT NULL CHECK(memory_type IN ('episodic', 'semantic', 'procedural')),
            field TEXT NOT NULL,
            old_value TEXT,
            new_value TEXT,
            reason TEXT,
            created_at REAL NOT NULL
        )
    """)

    # ========== 记忆复习（间隔重复） ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memory_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_id INTEGER NOT NULL,
            memory_type TEXT NOT NULL CHECK(memory_type IN ('episodic', 'semantic', 'procedural')),
            interval_days REAL DEFAULT 1.0,
            ease_factor REAL DEFAULT 2.5,
            next_review_at REAL NOT NULL,
            last_reviewed_at REAL,
            review_count INTEGER DEFAULT 0,
            created_at REAL NOT NULL
        )
    """)

    # ========== 跨类型链接（情景↔语义） ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cross_type_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            episodic_id INTEGER NOT NULL,
            semantic_id INTEGER NOT NULL,
            relation TEXT DEFAULT 'related',
            weight REAL DEFAULT 1.0,
            created_at REAL NOT NULL,
            FOREIGN KEY (episodic_id) REFERENCES episodic_memory(id) ON DELETE CASCADE,
            FOREIGN KEY (semantic_id) REFERENCES semantic_memory(id) ON DELETE CASCADE
        )
    """)

    # ========== 记忆冲突 ==========
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS memory_conflicts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_id_a INTEGER NOT NULL,
            memory_id_b INTEGER NOT NULL,
            type_a TEXT NOT NULL,
            type_b TEXT NOT NULL,
            field TEXT NOT NULL,
            value_a TEXT NOT NULL,
            value_b TEXT NOT NULL,
            severity REAL DEFAULT 0.5,
            resolved INTEGER DEFAULT 0,
            resolution TEXT,
            created_at REAL NOT NULL
        )
    """)

    conn.commit()
    conn.close()
    print(f"Database initialized at {get_db_path()}")
    print(f"FTS5 available: {check_fts5()}")


# ========== Helper functions ==========

def now() -> float:
    return time.time()


def dict_from_row(row) -> dict:
    if row is None:
        return None
    return dict(row)


def dicts_from_rows(rows) -> list:
    return [dict(r) for r in rows]


if __name__ == "__main__":
    init_database()
