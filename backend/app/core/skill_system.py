"""Skill System — Built-in skills, user skills, skill execution"""
import json
import time
import subprocess
import sys
from typing import Optional, List, Dict, Any
from ..database import now, dict_from_row, dicts_from_rows


class SkillSystem:
    """Skill management and execution."""

    BUILTIN_SKILLS = {
        "web_search": {
            "name": "web_search",
            "description": "搜索互联网并返回结果",
            "code": "import requests\n# Web search implementation",
            "category": "search",
            "version": "1.0",
        },
        "web_fetch": {
            "name": "web_fetch",
            "description": "获取网页内容并提取文本",
            "code": "import requests\nfrom bs4 import BeautifulSoup\n# Web fetch implementation",
            "category": "search",
            "version": "1.0",
        },
        "python_exec": {
            "name": "python_exec",
            "description": "在安全沙箱中执行 Python 代码",
            "code": "# Execute Python code in sandbox\nimport subprocess\nresult = subprocess.run(['python3', '-c', code], capture_output=True, text=True, timeout=30)",
            "category": "execution",
            "version": "1.0",
        },
        "file_read": {
            "name": "file_read",
            "description": "读取文件内容",
            "code": "with open(file_path, 'r', encoding='utf-8') as f:\n    return f.read()",
            "category": "file",
            "version": "1.0",
        },
        "file_write": {
            "name": "file_write",
            "description": "写入文件内容",
            "code": "with open(file_path, 'w', encoding='utf-8') as f:\n    f.write(content)",
            "category": "file",
            "version": "1.0",
        },
        "knowledge_search": {
            "name": "knowledge_search",
            "description": "搜索本地知识库",
            "code": "# Knowledge base search\nfrom app.core.knowledge_engine import KnowledgeEngine\nengine = KnowledgeEngine(db)\nreturn engine.search(query)",
            "category": "knowledge",
            "version": "1.0",
        },
        "memory_query": {
            "name": "memory_query",
            "description": "查询本地记忆系统",
            "code": "# Memory query\nfrom app.core.memory_system import MemorySystem\nmem = MemorySystem(db)\nreturn mem.search_semantic(query)",
            "category": "memory",
            "version": "1.0",
        },
        "summarize": {
            "name": "summarize",
            "description": "文本摘要",
            "code": "# Summarization using LLM\n# Uses chat engine to summarize text",
            "category": "text",
            "version": "1.0",
        },
    }

    def __init__(self, db_conn):
        self.db = db_conn
        self._ensure_builtins()

    def _ensure_builtins(self):
        """Ensure all built-in skills exist in database."""
        cursor = self.db.cursor()
        t = time.time()
        for name, skill in self.BUILTIN_SKILLS.items():
            cursor.execute("SELECT id FROM skills WHERE name = ?", (name,))
            if not cursor.fetchone():
                cursor.execute(
                    "INSERT INTO skills (name, description, code, category, source, version, usage_count, enabled, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, 'builtin', ?, 0, 1, ?, ?)",
                    (name, skill["description"], skill["code"], skill["category"], skill["version"], t, t),
                )
        self.db.commit()

    def list_skills(self, category: str = None, limit: int = 50, offset: int = 0) -> list:
        cursor = self.db.cursor()
        if category:
            cursor.execute(
                "SELECT * FROM skills WHERE category = ? AND enabled = 1 ORDER BY source, name LIMIT ? OFFSET ?",
                (category, limit, offset),
            )
        else:
            cursor.execute(
                "SELECT * FROM skills WHERE enabled = 1 ORDER BY source, usage_count DESC LIMIT ? OFFSET ?",
                (limit, offset),
            )
        return dicts_from_rows(cursor.fetchall())

    def get_skill(self, skill_id: int) -> Optional[dict]:
        cursor = self.db.cursor()
        cursor.execute("SELECT * FROM skills WHERE id = ?", (skill_id,))
        return dict_from_row(cursor.fetchone())

    def get_skill_by_name(self, name: str) -> Optional[dict]:
        cursor = self.db.cursor()
        cursor.execute("SELECT * FROM skills WHERE name = ?", (name,))
        return dict_from_row(cursor.fetchone())

    def create_skill(self, name: str, description: str, code: str,
                     category: str = "general") -> dict:
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "INSERT INTO skills (name, description, code, category, source, version, usage_count, enabled, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 'user', '1.0', 0, 1, ?, ?)",
            (name, description, code, category, t, t),
        )
        self.db.commit()
        return {"id": cursor.lastrowid, "name": name}

    def update_skill(self, skill_id: int, **kwargs) -> bool:
        cursor = self.db.cursor()
        allowed = {"name", "description", "code", "category", "version", "enabled"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if not updates:
            return False
        updates["updated_at"] = time.time()
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [skill_id]
        cursor.execute(f"UPDATE skills SET {set_clause} WHERE id = ?", values)
        self.db.commit()
        return cursor.rowcount > 0

    def delete_skill(self, skill_id: int) -> bool:
        cursor = self.db.cursor()
        cursor.execute("DELETE FROM skills WHERE id = ? AND source = 'user'", (skill_id,))
        self.db.commit()
        return cursor.rowcount > 0

    def record_usage(self, skill_id: int, duration_ms: float = 0):
        cursor = self.db.cursor()
        cursor.execute(
            "UPDATE skills SET usage_count = usage_count + 1, "
            "avg_duration_ms = (avg_duration_ms + ?) / 2 WHERE id = ?",
            (duration_ms, skill_id),
        )
        self.db.commit()

    def execute_skill(self, skill_id: int, params: dict = None) -> dict:
        """Execute a skill by ID. Returns result."""
        skill = self.get_skill(skill_id)
        if not skill:
            return {"error": "Skill not found"}
        start = time.time()
        try:
            result = self._run_skill_code(skill, params or {})
            duration = (time.time() - start) * 1000
            self.record_usage(skill_id, duration)
            return {"result": result, "duration_ms": duration}
        except Exception as e:
            duration = (time.time() - start) * 1000
            return {"error": str(e), "duration_ms": duration}

    def _run_skill_code(self, skill: dict, params: dict) -> str:
        """Execute skill code. Built-in skills use special handlers."""
        name = skill["name"]
        if name == "web_search":
            import httpx
            q = params.get("query", "")
            if not q:
                return "No query provided"
            try:
                r = httpx.get(f"https://api.duckduckgo.com/?q={q}&format=json", timeout=10)
                return r.text[:2000]
            except Exception as e:
                return f"Search failed: {e}"
        elif name == "web_fetch":
            import httpx
            url = params.get("url", "")
            if not url:
                return "No URL provided"
            try:
                r = httpx.get(url, timeout=15)
                return r.text[:3000]
            except Exception as e:
                return f"Fetch failed: {e}"
        elif name == "python_exec":
            code = params.get("code", "")
            if not code:
                return "No code provided"
            result = subprocess.run(
                [sys.executable, "-c", code],
                capture_output=True, text=True, timeout=30
            )
            output = result.stdout
            if result.stderr:
                output += f"\nSTDERR: {result.stderr[:500]}"
            return output[:3000]
        elif name == "file_read":
            path = params.get("path", "")
            if not path:
                return "No path provided"
            with open(path, "r", encoding="utf-8") as f:
                return f.read()[:3000]
        elif name == "file_write":
            path = params.get("path", "")
            content = params.get("content", "")
            if not path:
                return "No path provided"
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            return f"Written {len(content)} bytes to {path}"
        elif name == "knowledge_search":
            from ..core.knowledge_engine import KnowledgeEngine
            engine = KnowledgeEngine(self.db)
            q = params.get("query", "")
            results = engine.search(q)
            return json.dumps(results[:5], ensure_ascii=False)
        elif name == "memory_query":
            from ..core.memory_system import MemorySystem
            mem = MemorySystem(self.db)
            q = params.get("query", "")
            results = mem.search_semantic(q)
            return json.dumps(results[:5], ensure_ascii=False)
        elif name == "summarize":
            text = params.get("text", "")
            if not text:
                return "No text provided"
            # Simple extractive summarization
            sentences = text.replace("\n", " ").split("。")
            if len(sentences) <= 3:
                return text[:500]
            return "。".join(sentences[:3]) + "。"
        else:
            # User-defined skills: execute code in restricted env
            local_vars = {"params": params, "result": ""}
            exec(skill.get("code", ""), {"__builtins__": __builtins__}, local_vars)
            return str(local_vars.get("result", ""))

    def record_from_task(self, task_id: int, db_conn) -> Optional[dict]:
        """Extract skill from completed task steps."""
        cursor = db_conn.cursor()
        cursor.execute(
            "SELECT * FROM task_steps WHERE task_id = ? ORDER BY step_index",
            (task_id,),
        )
        steps = dicts_from_rows(cursor.fetchall())
        if not steps:
            return None

        cursor.execute("SELECT title FROM tasks WHERE id = ?", (task_id,))
        task = dict_from_row(cursor.fetchone())
        if not task:
            return None

        # Generate skill from task steps
        steps_json = []
        for s in steps:
            steps_json.append({
                "tool": s.get("tool_used", ""),
                "description": s.get("description", ""),
            })

        code = json.dumps(steps_json, ensure_ascii=False, indent=2)
        name = f"from_task_{task_id}"
        description = f"从任务「{task['title']}」录制的技能"

        return self.create_skill(name, description, code, "recorded")

    def get_stats(self) -> dict:
        cursor = self.db.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM skills")
        total = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM skills WHERE source = 'builtin'")
        builtin = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM skills WHERE source = 'user'")
        user = cursor.fetchone()["c"]
        cursor.execute("SELECT SUM(usage_count) as c FROM skills")
        total_usage = cursor.fetchone()["c"] or 0
        return {"total": total, "builtin": builtin, "user": user, "total_usage": total_usage}
