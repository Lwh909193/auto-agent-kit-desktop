"""Evolution Engine — Pattern learning, error learning, memory consolidation, performance optimization"""
import json
import time
import re
from typing import Optional, List, Dict, Any
from ..database import now, dict_from_row, dicts_from_rows


class PatternAnalyzer:
    """Sliding window pattern detection and skill suggestion engine."""

    def __init__(self, db_conn):
        self.db = db_conn

    def analyze_recent_activity(self, window_minutes: int = 60) -> dict:
        """Analyze recent activity to detect patterns."""
        cursor = self.db.cursor()
        since = time.time() - (window_minutes * 60)

        cursor.execute("SELECT COUNT(*) as c FROM messages WHERE created_at >= ?", (since,))
        msg_count = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM tasks WHERE created_at >= ?", (since,))
        task_count = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory WHERE created_at >= ?", (since,))
        memory_count = cursor.fetchone()["c"]

        cursor.execute(
            "SELECT tool_used, COUNT(*) as cnt FROM task_steps WHERE started_at >= ? AND tool_used IS NOT NULL GROUP BY tool_used ORDER BY cnt DESC",
            (since,),
        )
        tool_usage = {r["tool_used"]: r["cnt"] for r in cursor.fetchall()}

        cursor.execute("SELECT COUNT(*) as c FROM error_patterns WHERE learned_at >= ?", (since,))
        recent_errors = cursor.fetchone()["c"]

        return {
            "window_minutes": window_minutes,
            "messages": msg_count,
            "tasks": task_count,
            "memories": memory_count,
            "tool_usage": tool_usage,
            "recent_errors": recent_errors,
        }

    def detect_sequences(self, min_occurrences: int = 2) -> list:
        """Detect repeated operation sequences (potential skill candidates)."""
        cursor = self.db.cursor()
        cursor.execute("""
            SELECT ts1.tool_used as tool_a, ts2.tool_used as tool_b, COUNT(*) as pair_count
            FROM task_steps ts1
            JOIN task_steps ts2 ON ts1.task_id = ts2.task_id AND ts2.step_index = ts1.step_index + 1
            WHERE ts1.tool_used IS NOT NULL AND ts2.tool_used IS NOT NULL
            GROUP BY ts1.tool_used, ts2.tool_used
            HAVING pair_count >= ?
            ORDER BY pair_count DESC
        """, (min_occurrences,))
        return dicts_from_rows(cursor.fetchall())

    def generate_suggestions(self) -> list:
        """Generate skill suggestions from frequent patterns."""
        cursor = self.db.cursor()
        suggestions = []

        pairs = self.detect_sequences(2)
        for pair in pairs:
            skill_name = f"{pair['tool_a']}_plus_{pair['tool_b']}"
            desc = f"组合技能：先执行 {pair['tool_a']}，然后执行 {pair['tool_b']}"
            code = f"def run(params):\n    result_a = execute_tool('{pair['tool_a']}', params)\n    result_b = execute_tool('{pair['tool_b']}', result_a)\n    return result_b"
            suggestions.append({
                "type": "composite_skill",
                "name": skill_name,
                "description": desc,
                "code": code,
                "frequency": pair["pair_count"],
                "category": "composite",
            })

        cursor.execute(
            "SELECT * FROM usage_patterns WHERE pattern_type = 'search' AND frequency >= 2 ORDER BY frequency DESC LIMIT 5"
        )
        for p in cursor.fetchall():
            data = json.loads(p["pattern_data"])
            query = data.get("query", "")
            if query:
                suggestions.append({
                    "type": "search_skill",
                    "name": f"search_{query[:20]}",
                    "description": f"搜索：{query}",
                    "code": f"def run(params):\n    return search_knowledge('{query}')",
                    "frequency": p["frequency"],
                    "category": "search",
                })

        return suggestions


class ErrorLearner:
    """Error learning engine — analyze error patterns, generate prevention strategies."""

    def __init__(self, db_conn):
        self.db = db_conn

    def analyze_error_context(self, error_type: str) -> dict:
        """Deep-analyze an error type: find co-occurring patterns and suggest fixes."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM error_patterns WHERE error_type = ? ORDER BY frequency DESC LIMIT 10",
            (error_type,),
        )
        occurrences = dicts_from_rows(cursor.fetchall())

        if not occurrences:
            return {"error_type": error_type, "occurrences": 0, "analysis": "无记录"}

        # Extract common context keywords
        all_contexts = [o.get("context", "") for o in occurrences]
        resolutions = [o.get("resolution", "") for o in occurrences if o.get("resolution")]

        # Find most common resolution
        resolution_counts = {}
        for r in resolutions:
            resolution_counts[r] = resolution_counts.get(r, 0) + 1
        best_resolution = max(resolution_counts, key=resolution_counts.get) if resolution_counts else ""

        # Generate prevention suggestion
        total_freq = sum(o.get("frequency", 1) for o in occurrences)
        prevention = self._generate_prevention(error_type, best_resolution, total_freq)

        return {
            "error_type": error_type,
            "occurrences": len(occurrences),
            "total_frequency": total_freq,
            "best_resolution": best_resolution,
            "prevention": prevention,
            "first_seen": min(o.get("learned_at", 0) for o in occurrences),
            "last_seen": max(o.get("learned_at", 0) for o in occurrences),
        }

    def _generate_prevention(self, error_type: str, resolution: str, frequency: int) -> str:
        """Generate a human-readable prevention suggestion."""
        severity = "高" if frequency >= 5 else ("中" if frequency >= 3 else "低")

        if "timeout" in error_type.lower() or "time_out" in error_type.lower():
            return f"[{severity}] 超时错误（频率 {frequency} 次）：建议增加超时时间或启用重试机制"
        elif "auth" in error_type.lower() or "unauthorized" in error_type.lower():
            return f"[{severity}] 认证错误（频率 {frequency} 次）：检查 API Key 是否有效，或刷新令牌"
        elif "rate" in error_type.lower() or "429" in error_type:
            return f"[{severity}] 频率限制（频率 {frequency} 次）：建议加入指数退避重试，或降低请求频率"
        elif "not found" in error_type.lower() or "404" in error_type:
            return f"[{severity}] 资源不存在（频率 {frequency} 次）：检查资源路径和 ID 是否正确"
        elif "connection" in error_type.lower() or "network" in error_type.lower():
            return f"[{severity}] 网络错误（频率 {frequency} 次）：检查网络连接，或启用离线缓存"
        elif "parse" in error_type.lower() or "json" in error_type.lower():
            return f"[{severity}] 解析错误（频率 {frequency} 次）：检查数据格式，增加输入验证"
        elif "memory" in error_type.lower() or "context" in error_type.lower():
            return f"[{severity}] 上下文溢出（频率 {frequency} 次）：启用上下文压缩，或限制输入长度"
        else:
            if resolution:
                return f"[{severity}] 错误类型「{error_type}」（频率 {frequency} 次）：已知解决方案：{resolution[:100]}"
            return f"[{severity}] 错误类型「{error_type}」（频率 {frequency} 次）：建议记录上下文并手动分析"

    def get_all_analyses(self) -> list:
        """Generate analysis for all error types."""
        cursor = self.db.cursor()
        cursor.execute("SELECT DISTINCT error_type FROM error_patterns ORDER BY error_type")
        types = [r["error_type"] for r in cursor.fetchall()]
        return [self.analyze_error_context(et) for et in types]

    def get_error_summary(self) -> dict:
        """Get summary statistics for error learning."""
        cursor = self.db.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM error_patterns")
        total = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(DISTINCT error_type) as c FROM error_patterns")
        types = cursor.fetchone()["c"]
        cursor.execute("SELECT SUM(frequency) as c FROM error_patterns")
        total_freq = cursor.fetchone()["c"] or 0

        cursor.execute("""
            SELECT error_type, SUM(frequency) as total_freq
            FROM error_patterns GROUP BY error_type ORDER BY total_freq DESC LIMIT 5
        """)
        top_errors = dicts_from_rows(cursor.fetchall())

        return {
            "total_patterns": total,
            "distinct_types": types,
            "total_frequency": total_freq,
            "top_errors": top_errors,
        }


class MemoryConsolidator:
    """Memory consolidation — importance decay, auto-merge, daily reports."""

    def __init__(self, db_conn, memory_system=None):
        self.db = db_conn
        self.memory = memory_system

    def apply_importance_decay(self, days_threshold: int = 7, decay_factor: float = 0.9) -> dict:
        """Reduce importance of long-unaccessed memories."""
        cursor = self.db.cursor()
        cutoff = time.time() - days_threshold * 86400

        cursor.execute("""
            UPDATE episodic_memory
            SET importance = importance * ?
            WHERE accessed_at < ? AND accessed_at != created_at AND importance > 0.1
        """, (decay_factor, cutoff))
        decayed_episodic = cursor.rowcount

        cursor.execute("""
            UPDATE semantic_memory
            SET confidence = confidence * ?
            WHERE updated_at < ? AND confidence > 0.1
        """, (decay_factor, cutoff))
        decayed_semantic = cursor.rowcount

        self.db.commit()
        return {"decayed_episodic": decayed_episodic, "decayed_semantic": decayed_semantic}

    def generate_report(self) -> dict:
        """Generate daily memory consolidation report."""
        cursor = self.db.cursor()
        t = time.time()
        today = t - 86400
        week = t - 86400 * 7

        # Today's activity
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory WHERE created_at >= ?", (today,))
        new_episodic = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM semantic_memory WHERE created_at >= ?", (today,))
        new_semantic = cursor.fetchone()["c"]

        # Total counts
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory")
        total_episodic = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM semantic_memory")
        total_semantic = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM semantic_links")
        total_links = cursor.fetchone()["c"]

        # Low-importance memories (candidates for archiving)
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory WHERE importance < 0.2")
        low_importance_episodic = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM semantic_memory WHERE confidence < 0.2")
        low_confidence_semantic = cursor.fetchone()["c"]

        # Recently accessed
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory WHERE accessed_at >= ?", (week,))
        active_episodic = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM semantic_memory WHERE updated_at >= ?", (week,))
        active_semantic = cursor.fetchone()["c"]

        # Memory evolution stats
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory WHERE importance >= 0.7")
        high_importance = cursor.fetchone()["c"]

        return {
            "new_today": {"episodic": new_episodic, "semantic": new_semantic},
            "total": {"episodic": total_episodic, "semantic": total_semantic, "links": total_links},
            "active_week": {"episodic": active_episodic, "semantic": active_semantic},
            "low_value": {"episodic": low_importance_episodic, "semantic": low_confidence_semantic},
            "high_importance": high_importance,
            "consolidation_needed": low_importance_episodic > 10 or low_confidence_semantic > 5,
        }

    def run_consolidation(self) -> dict:
        """Run full consolidation cycle: decay + merge + archive."""
        decay_result = self.apply_importance_decay()

        merged = 0
        archived = 0
        if self.memory:
            try:
                result = self.memory.consolidate()
                merged = result.get("merged", 0)
                archived = result.get("archived", 0)
            except Exception:
                pass

        report = self.generate_report()

        return {
            "decay": decay_result,
            "merged": merged,
            "archived": archived,
            "report": report,
        }


class PerformanceOptimizer:
    """Performance optimization — slow operation detection, optimization suggestions."""

    def __init__(self, db_conn):
        self.db = db_conn

    def detect_slow_operations(self, threshold_ms: float = 5000) -> list:
        """Find operations that took longer than threshold."""
        cursor = self.db.cursor()

        # Check task steps
        cursor.execute("""
            SELECT id, task_id, description, tool_used, duration_ms, started_at
            FROM task_steps
            WHERE duration_ms > ? AND duration_ms IS NOT NULL
            ORDER BY duration_ms DESC
            LIMIT 20
        """, (threshold_ms,))
        slow_steps = dicts_from_rows(cursor.fetchall())

        # Check metrics for slow operations
        cursor.execute("""
            SELECT name, AVG(value) as avg_val, COUNT(*) as count
            FROM metrics
            WHERE value > ? AND recorded_at >= ?
            GROUP BY name
            ORDER BY avg_val DESC
            LIMIT 10
        """, (threshold_ms / 1000, time.time() - 86400 * 7))
        slow_metrics = dicts_from_rows(cursor.fetchall())

        return {
            "slow_steps": slow_steps,
            "slow_metrics": slow_metrics,
            "threshold_ms": threshold_ms,
        }

    def generate_optimization_suggestions(self) -> list:
        """Generate optimization suggestions based on performance data."""
        cursor = self.db.cursor()
        suggestions = []

        # 1. Check for slow API calls
        cursor.execute("""
            SELECT name, AVG(value) as avg_val, COUNT(*) as count
            FROM metrics
            WHERE name LIKE '%duration%' OR name LIKE '%latency%' OR name LIKE '%time%'
            GROUP BY name
            HAVING avg_val > 3.0
            ORDER BY avg_val DESC
            LIMIT 5
        """)
        slow_apis = dicts_from_rows(cursor.fetchall())
        for api in slow_apis:
            suggestions.append({
                "type": "performance",
                "target": api["name"],
                "issue": f"操作 {api['name']} 平均耗时 {api['avg_val']:.1f}s（{api['count']} 次）",
                "suggestion": "考虑启用缓存或异步执行",
                "severity": "high" if api["avg_val"] > 10 else "medium",
            })

        # 2. Check for high error rate
        cursor.execute("SELECT COUNT(*) as c FROM task_steps WHERE status = 'failed'")
        failed = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM task_steps")
        total = cursor.fetchone()["c"]
        if total > 0 and failed / total > 0.1:
            suggestions.append({
                "type": "reliability",
                "target": "task_steps",
                "issue": f"任务步骤失败率 {failed}/{total}（{failed/total*100:.0f}%）",
                "suggestion": "检查失败原因，增加重试机制",
                "severity": "high",
            })

        # 3. Check for memory bloat
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory")
        ep_count = cursor.fetchone()["c"]
        if ep_count > 100:
            suggestions.append({
                "type": "memory",
                "target": "episodic_memory",
                "issue": f"情景记忆数量 {ep_count}，可能影响搜索性能",
                "suggestion": "运行记忆整合以合并相似记忆",
                "severity": "medium" if ep_count < 500 else "high",
            })

        # 4. Check for unused skills
        cursor.execute("SELECT COUNT(*) as c FROM skills WHERE usage_count = 0 AND source = 'user'")
        unused = cursor.fetchone()["c"]
        if unused > 3:
            suggestions.append({
                "type": "cleanup",
                "target": "skills",
                "issue": f"有 {unused} 个用户技能从未使用",
                "suggestion": "考虑删除未使用的技能以保持整洁",
                "severity": "low",
            })

        return suggestions

    def get_performance_summary(self) -> dict:
        """Get overall performance summary."""
        cursor = self.db.cursor()

        # Average step duration
        cursor.execute("SELECT AVG(duration_ms) as avg_dur FROM task_steps WHERE duration_ms IS NOT NULL")
        avg_duration = cursor.fetchone()["avg_dur"] or 0

        # Max step duration
        cursor.execute("SELECT MAX(duration_ms) as max_dur FROM task_steps WHERE duration_ms IS NOT NULL")
        max_duration = cursor.fetchone()["max_dur"] or 0

        # Total operations
        cursor.execute("SELECT COUNT(*) as c FROM task_steps")
        total_ops = cursor.fetchone()["c"]

        # Success rate
        cursor.execute("SELECT COUNT(*) as c FROM task_steps WHERE status = 'completed'")
        completed = cursor.fetchone()["c"]
        success_rate = round(completed / max(total_ops, 1) * 100, 1)

        # Metric trends
        cursor.execute("""
            SELECT name, AVG(value) as avg_val, MIN(value) as min_val, MAX(value) as max_val
            FROM metrics GROUP BY name ORDER BY name
        """)
        metric_trends = dicts_from_rows(cursor.fetchall())

        return {
            "avg_step_duration_ms": round(avg_duration, 1),
            "max_step_duration_ms": round(max_duration, 1),
            "total_operations": total_ops,
            "success_rate": success_rate,
            "metric_trends": metric_trends,
        }


class EvolutionReport:
    """Evolution report generation — daily/weekly reports."""

    def __init__(self, db_conn):
        self.db = db_conn
        self._ensure_reports_table()

    def _ensure_reports_table(self):
        cursor = self.db.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS evolution_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_type TEXT NOT NULL CHECK(report_type IN ('daily', 'weekly')),
                title TEXT NOT NULL,
                summary TEXT,
                details TEXT,
                generated_at REAL NOT NULL
            )
        """)
        self.db.commit()

    def generate_daily_report(self) -> dict:
        """Generate a daily evolution report."""
        cursor = self.db.cursor()
        t = time.time()
        today = t - 86400
        week = t - 86400 * 7

        # Today's activity
        cursor.execute("SELECT COUNT(*) as c FROM messages WHERE created_at >= ?", (today,))
        messages = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM tasks WHERE created_at >= ?", (today,))
        tasks = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory WHERE created_at >= ?", (today,))
        new_memories = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM semantic_memory WHERE created_at >= ?", (today,))
        new_semantic = cursor.fetchone()["c"]

        # Skills used today
        cursor.execute("""
            SELECT s.name, SUM(ts.duration_ms) as total_time
            FROM task_steps ts JOIN skills s ON ts.tool_used = s.name
            WHERE ts.started_at >= ? GROUP BY s.name ORDER BY total_time DESC LIMIT 5
        """, (today,))
        top_skills = dicts_from_rows(cursor.fetchall())

        # Errors today
        cursor.execute("SELECT COUNT(*) as c FROM error_patterns WHERE learned_at >= ?", (today,))
        new_errors = cursor.fetchone()["c"]

        # Suggestions status
        cursor.execute("SELECT COUNT(*) as c FROM suggestions WHERE created_at >= ?", (today,))
        new_suggestions = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM suggestions WHERE status = 'applied' AND applied_at >= ?", (today,))
        applied_suggestions = cursor.fetchone()["c"]

        # Performance
        cursor.execute("SELECT AVG(duration_ms) as avg_dur FROM task_steps WHERE started_at >= ? AND duration_ms IS NOT NULL", (today,))
        avg_duration = cursor.fetchone()["avg_dur"] or 0

        # Consolidation check
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory WHERE importance < 0.2")
        low_importance = cursor.fetchone()["c"]

        summary = (
            f"今日活动：{messages} 条消息，{tasks} 个任务，{new_memories} 条新记忆，{new_semantic} 条新语义。"
            f"新错误 {new_errors} 个，新建议 {new_suggestions} 条（已应用 {applied_suggestions}）。"
            f"平均步骤耗时 {avg_duration:.0f}ms，低价值记忆 {low_importance} 条。"
        )

        details = {
            "messages": messages,
            "tasks": tasks,
            "new_memories": new_memories,
            "new_semantic": new_semantic,
            "top_skills": top_skills,
            "new_errors": new_errors,
            "new_suggestions": new_suggestions,
            "applied_suggestions": applied_suggestions,
            "avg_duration_ms": round(avg_duration, 1),
            "low_importance_memories": low_importance,
        }

        cursor.execute(
            "INSERT INTO evolution_reports (report_type, title, summary, details, generated_at) VALUES (?, ?, ?, ?, ?)",
            ("daily", f"进化日报 {time.strftime('%Y-%m-%d', time.localtime(t))}", summary, json.dumps(details), t),
        )
        self.db.commit()

        return {"id": cursor.lastrowid, "type": "daily", "title": f"进化日报 {time.strftime('%Y-%m-%d', time.localtime(t))}", "summary": summary, "details": details, "generated_at": t}

    def generate_weekly_report(self) -> dict:
        """Generate a weekly evolution report."""
        cursor = self.db.cursor()
        t = time.time()
        week = t - 86400 * 7

        cursor.execute("SELECT COUNT(*) as c FROM messages WHERE created_at >= ?", (week,))
        messages = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM tasks WHERE created_at >= ?", (week,))
        tasks = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory WHERE created_at >= ?", (week,))
        new_memories = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM semantic_memory WHERE created_at >= ?", (week,))
        new_semantic = cursor.fetchone()["c"]

        cursor.execute("SELECT COUNT(*) as c FROM error_patterns WHERE learned_at >= ?", (week,))
        new_errors = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM suggestions WHERE created_at >= ?", (week,))
        new_suggestions = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM suggestions WHERE status = 'applied'")
        total_applied = cursor.fetchone()["c"]

        cursor.execute("SELECT COUNT(*) as c FROM skills")
        total_skills = cursor.fetchone()["c"]
        cursor.execute("SELECT SUM(usage_count) as c FROM skills")
        total_skill_usage = cursor.fetchone()["c"] or 0

        cursor.execute("SELECT s.name, s.usage_count FROM skills s ORDER BY s.usage_count DESC LIMIT 5")
        top_skills = dicts_from_rows(cursor.fetchall())

        cursor.execute("SELECT AVG(duration_ms) as avg_dur FROM task_steps WHERE started_at >= ? AND duration_ms IS NOT NULL", (week,))
        avg_duration = cursor.fetchone()["avg_dur"] or 0

        cursor.execute("SELECT COUNT(*) as c FROM task_steps WHERE status = 'completed'")
        completed = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM task_steps")
        total_steps = cursor.fetchone()["c"]
        success_rate = round(completed / max(total_steps, 1) * 100, 1)

        summary = (
            f"本周概览：{messages} 条消息，{tasks} 个任务，{new_memories} 条新记忆，{new_semantic} 条新语义。"
            f"新错误 {new_errors} 个，新建议 {new_suggestions} 条，累计应用 {total_applied} 条。"
            f"技能总数 {total_skills}，总使用 {total_skill_usage} 次，成功率 {success_rate}%。"
        )

        details = {
            "messages": messages,
            "tasks": tasks,
            "new_memories": new_memories,
            "new_semantic": new_semantic,
            "new_errors": new_errors,
            "new_suggestions": new_suggestions,
            "total_applied": total_applied,
            "total_skills": total_skills,
            "total_skill_usage": total_skill_usage,
            "top_skills": top_skills,
            "avg_duration_ms": round(avg_duration, 1),
            "success_rate": success_rate,
        }

        cursor.execute(
            "INSERT INTO evolution_reports (report_type, title, summary, details, generated_at) VALUES (?, ?, ?, ?, ?)",
            ("weekly", f"进化周报 {time.strftime('%Y-W%V', time.localtime(t))}", summary, json.dumps(details), t),
        )
        self.db.commit()

        return {"id": cursor.lastrowid, "type": "weekly", "title": f"进化周报 {time.strftime('%Y-W%V', time.localtime(t))}", "summary": summary, "details": details, "generated_at": t}

    def get_reports(self, report_type: str = None, limit: int = 20) -> list:
        """Get evolution reports."""
        cursor = self.db.cursor()
        if report_type:
            cursor.execute(
                "SELECT * FROM evolution_reports WHERE report_type = ? ORDER BY generated_at DESC LIMIT ?",
                (report_type, limit),
            )
        else:
            cursor.execute(
                "SELECT * FROM evolution_reports ORDER BY generated_at DESC LIMIT ?",
                (limit,),
            )
        rows = dicts_from_rows(cursor.fetchall())
        for r in rows:
            try:
                r["details"] = json.loads(r["details"])
            except Exception:
                pass
        return rows

    def get_report(self, report_id: int) -> dict:
        """Get a specific report."""
        cursor = self.db.cursor()
        cursor.execute("SELECT * FROM evolution_reports WHERE id = ?", (report_id,))
        r = cursor.fetchone()
        if not r:
            return {"error": "Report not found"}
        result = dict(r)
        try:
            result["details"] = json.loads(result["details"])
        except Exception:
            pass
        return result


class UserFeedback:
    """User feedback recording for evolution suggestions."""

    def __init__(self, db_conn):
        self.db = db_conn
        self._ensure_feedback_table()

    def _ensure_feedback_table(self):
        cursor = self.db.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                feedback_type TEXT NOT NULL CHECK(feedback_type IN ('suggestion', 'feature', 'general')),
                target_id INTEGER,
                rating INTEGER CHECK(rating >= 1 AND rating <= 5),
                comment TEXT,
                created_at REAL NOT NULL
            )
        """)
        self.db.commit()

    def record_feedback(self, feedback_type: str, target_id: int = None, rating: int = None, comment: str = "") -> dict:
        """Record user feedback."""
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "INSERT INTO user_feedback (feedback_type, target_id, rating, comment, created_at) VALUES (?, ?, ?, ?, ?)",
            (feedback_type, target_id, rating, comment, t),
        )
        self.db.commit()
        return {"id": cursor.lastrowid, "feedback_type": feedback_type, "rating": rating, "comment": comment}

    def get_feedback(self, feedback_type: str = None, limit: int = 50) -> list:
        """Get user feedback."""
        cursor = self.db.cursor()
        if feedback_type:
            cursor.execute(
                "SELECT * FROM user_feedback WHERE feedback_type = ? ORDER BY created_at DESC LIMIT ?",
                (feedback_type, limit),
            )
        else:
            cursor.execute(
                "SELECT * FROM user_feedback ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
        return dicts_from_rows(cursor.fetchall())

    def get_feedback_stats(self) -> dict:
        """Get feedback statistics."""
        cursor = self.db.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM user_feedback")
        total = cursor.fetchone()["c"]
        cursor.execute("SELECT AVG(rating) as avg_rating FROM user_feedback WHERE rating IS NOT NULL")
        avg_rating = cursor.fetchone()["avg_rating"] or 0
        cursor.execute("SELECT feedback_type, COUNT(*) as c FROM user_feedback GROUP BY feedback_type")
        by_type = {r["feedback_type"]: r["c"] for r in cursor.fetchall()}
        return {"total": total, "avg_rating": round(avg_rating, 2), "by_type": by_type}


class EvolutionEngine:
    """Self-evolution engine for pattern learning and optimization."""

    def __init__(self, db_conn, memory_system=None, skill_system=None):
        self.db = db_conn
        self.memory = memory_system
        self.skills = skill_system
        self.analyzer = PatternAnalyzer(db_conn)
        self.error_learner = ErrorLearner(db_conn)
        self.memory_consolidator = MemoryConsolidator(db_conn, memory_system)
        self.performance_optimizer = PerformanceOptimizer(db_conn)
        self.reporter = EvolutionReport(db_conn)
        self.feedback = UserFeedback(db_conn)
        self._ensure_suggestions_table()

    def _ensure_suggestions_table(self):
        cursor = self.db.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                code TEXT,
                category TEXT DEFAULT 'general',
                frequency INTEGER DEFAULT 1,
                status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'applied', 'rejected')),
                created_at REAL NOT NULL,
                applied_at REAL
            )
        """)
        self.db.commit()

    # ========== Pattern Tracking ==========

    def record_pattern(self, pattern_type: str, pattern_data: dict) -> dict:
        """Record a usage pattern."""
        cursor = self.db.cursor()
        data_json = json.dumps(pattern_data)
        t = time.time()

        cursor.execute(
            "SELECT * FROM usage_patterns WHERE pattern_type = ? AND pattern_data = ?",
            (pattern_type, data_json),
        )
        existing = cursor.fetchone()
        if existing:
            cursor.execute(
                "UPDATE usage_patterns SET frequency = frequency + 1, last_seen = ? WHERE id = ?",
                (t, existing["id"]),
            )
            self.db.commit()
            return {"id": existing["id"], "frequency": existing["frequency"] + 1}
        else:
            cursor.execute(
                "INSERT INTO usage_patterns (pattern_type, pattern_data, frequency, first_seen, last_seen) VALUES (?, ?, 1, ?, ?)",
                (pattern_type, data_json, t, t),
            )
            self.db.commit()
            return {"id": cursor.lastrowid, "frequency": 1}

    def get_all_patterns(self, limit: int = 50, offset: int = 0) -> list:
        """Get all usage patterns."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM usage_patterns ORDER BY frequency DESC, last_seen DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        rows = dicts_from_rows(cursor.fetchall())
        for r in rows:
            try:
                r["pattern_data"] = json.loads(r["pattern_data"])
            except Exception:
                pass
        return rows

    def get_frequent_patterns(self, min_frequency: int = 3, limit: int = 20) -> list:
        """Get patterns that appear frequently (potential skill candidates)."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM usage_patterns WHERE frequency >= ? ORDER BY frequency DESC LIMIT ?",
            (min_frequency, limit),
        )
        rows = dicts_from_rows(cursor.fetchall())
        for r in rows:
            try:
                r["pattern_data"] = json.loads(r["pattern_data"])
            except Exception:
                pass
        return rows

    # ========== Error Learning ==========

    def record_error(self, error_type: str, context: str = "", resolution: str = "") -> dict:
        """Record an error pattern for learning."""
        cursor = self.db.cursor()
        t = time.time()

        cursor.execute(
            "SELECT * FROM error_patterns WHERE error_type = ? AND context LIKE ?",
            (error_type, f"%{context[:50]}%"),
        )
        existing = cursor.fetchone()
        if existing:
            cursor.execute(
                "UPDATE error_patterns SET frequency = frequency + 1, resolution = ?, learned_at = ? WHERE id = ?",
                (resolution or existing["resolution"], t, existing["id"]),
            )
            self.db.commit()
            return {"id": existing["id"], "frequency": existing["frequency"] + 1}
        else:
            cursor.execute(
                "INSERT INTO error_patterns (error_type, context, resolution, frequency, learned_at) VALUES (?, ?, ?, 1, ?)",
                (error_type, context[:500], resolution, t),
            )
            self.db.commit()
            return {"id": cursor.lastrowid, "frequency": 1}

    def get_all_errors(self, limit: int = 50, offset: int = 0) -> list:
        """Get all error patterns."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM error_patterns ORDER BY frequency DESC, learned_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return dicts_from_rows(cursor.fetchall())

    def get_error_suggestions(self, error_type: str) -> list:
        """Get learned resolutions for an error type."""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM error_patterns WHERE error_type = ? AND resolution != '' ORDER BY frequency DESC LIMIT 5",
            (error_type,),
        )
        return dicts_from_rows(cursor.fetchall())

    # ========== Error Analysis ==========

    def analyze_errors(self) -> list:
        """Deep-analyze all error types."""
        return self.error_learner.get_all_analyses()

    def get_error_summary(self) -> dict:
        """Get error learning summary."""
        return self.error_learner.get_error_summary()

    # ========== Memory Consolidation ==========

    def run_memory_consolidation(self) -> dict:
        """Run full memory consolidation cycle."""
        return self.memory_consolidator.run_consolidation()

    def get_memory_report(self) -> dict:
        """Get memory consolidation report."""
        return self.memory_consolidator.generate_report()

    def apply_importance_decay(self) -> dict:
        """Apply importance decay to old memories."""
        return self.memory_consolidator.apply_importance_decay()

    # ========== Performance Optimization ==========

    def get_performance_summary(self) -> dict:
        """Get performance summary."""
        return self.performance_optimizer.get_performance_summary()

    def get_slow_operations(self, threshold_ms: float = 5000) -> list:
        """Get slow operations."""
        return self.performance_optimizer.detect_slow_operations(threshold_ms)

    def get_optimization_suggestions(self) -> list:
        """Get optimization suggestions."""
        return self.performance_optimizer.generate_optimization_suggestions()

    # ========== Performance Metrics ==========

    def record_metric(self, name: str, value: float, tags: dict = None) -> dict:
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "INSERT INTO metrics (name, value, tags, recorded_at) VALUES (?, ?, ?, ?)",
            (name, value, json.dumps(tags or {}), t),
        )
        self.db.commit()
        return {"id": cursor.lastrowid}

    def get_metrics(self, name: str = None, since: float = None, limit: int = 100) -> list:
        cursor = self.db.cursor()
        if name and since:
            cursor.execute(
                "SELECT * FROM metrics WHERE name = ? AND recorded_at >= ? ORDER BY recorded_at DESC LIMIT ?",
                (name, since, limit),
            )
        elif name:
            cursor.execute(
                "SELECT * FROM metrics WHERE name = ? ORDER BY recorded_at DESC LIMIT ?",
                (name, limit),
            )
        else:
            cursor.execute(
                "SELECT * FROM metrics ORDER BY recorded_at DESC LIMIT ?",
                (limit,),
            )
        return dicts_from_rows(cursor.fetchall())

    # ========== Suggestions ==========

    def generate_suggestions(self) -> list:
        """Generate skill suggestions from frequent patterns."""
        raw = self.analyzer.generate_suggestions()
        saved = []
        cursor = self.db.cursor()
        t = time.time()

        for s in raw:
            cursor.execute(
                "SELECT id FROM suggestions WHERE name = ? AND status = 'pending'",
                (s["name"],),
            )
            if cursor.fetchone():
                continue

            cursor.execute(
                "INSERT INTO suggestions (type, name, description, code, category, frequency, status, created_at) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)",
                (s["type"], s["name"], s["description"], s["code"], s["category"], s["frequency"], t),
            )
            saved.append({**s, "id": cursor.lastrowid, "status": "pending"})

        self.db.commit()
        return saved

    def get_suggestions(self, status: str = None, limit: int = 50) -> list:
        """Get suggestions, optionally filtered by status."""
        cursor = self.db.cursor()
        if status:
            cursor.execute(
                "SELECT * FROM suggestions WHERE status = ? ORDER BY frequency DESC, created_at DESC LIMIT ?",
                (status, limit),
            )
        else:
            cursor.execute(
                "SELECT * FROM suggestions ORDER BY CASE status WHEN 'pending' THEN 0 WHEN 'applied' THEN 1 WHEN 'rejected' THEN 2 END, frequency DESC LIMIT ?",
                (limit,),
            )
        return dicts_from_rows(cursor.fetchall())

    def apply_suggestion(self, suggestion_id: int) -> dict:
        """Accept a suggestion and create a skill from it."""
        cursor = self.db.cursor()
        cursor.execute("SELECT * FROM suggestions WHERE id = ?", (suggestion_id,))
        s = cursor.fetchone()
        if not s:
            return {"error": "Suggestion not found"}

        t = time.time()

        if self.skills:
            try:
                skill = self.skills.create_skill(
                    name=s["name"],
                    description=s["description"],
                    code=s["code"],
                    category=s["category"],
                )
                skill_id = skill.get("id")
            except Exception as e:
                return {"error": f"Failed to create skill: {e}"}
        else:
            skill_id = None

        cursor.execute(
            "UPDATE suggestions SET status = 'applied', applied_at = ? WHERE id = ?",
            (t, suggestion_id),
        )
        self.db.commit()

        return {
            "id": suggestion_id,
            "status": "applied",
            "skill_id": skill_id,
            "name": s["name"],
        }

    def reject_suggestion(self, suggestion_id: int) -> dict:
        """Reject a suggestion."""
        cursor = self.db.cursor()
        cursor.execute(
            "UPDATE suggestions SET status = 'rejected' WHERE id = ?",
            (suggestion_id,),
        )
        self.db.commit()
        return {"id": suggestion_id, "status": "rejected"}

    # ========== Dashboard ==========

    def get_dashboard(self) -> dict:
        """Get dashboard metrics summary."""
        cursor = self.db.cursor()
        t = time.time()
        today_start = t - 86400

        cursor.execute("SELECT COUNT(*) as c FROM tasks WHERE created_at >= ?", (today_start,))
        tasks_today = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM messages WHERE created_at >= ?", (today_start,))
        messages_today = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM episodic_memory WHERE created_at >= ?", (today_start,))
        memories_today = cursor.fetchone()["c"]

        cursor.execute("SELECT COUNT(*) as c FROM tasks WHERE status = 'completed'")
        completed = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM tasks WHERE status = 'failed'")
        failed = cursor.fetchone()["c"]
        total_tasks = completed + failed
        success_rate = round(completed / max(total_tasks, 1) * 100, 1)

        cursor.execute("SELECT SUM(usage_count) as c FROM skills")
        skill_usage = cursor.fetchone()["c"] or 0

        cursor.execute(
            "SELECT name, AVG(value) as avg_val FROM metrics WHERE recorded_at >= ? GROUP BY name",
            (today_start,),
        )
        recent_metrics = {r["name"]: round(r["avg_val"], 2) for r in cursor.fetchall()}

        cursor.execute("SELECT COUNT(*) as c FROM suggestions WHERE status = 'pending'")
        pending_suggestions = cursor.fetchone()["c"]

        return {
            "tasks_today": tasks_today,
            "messages_today": messages_today,
            "memories_today": memories_today,
            "success_rate": success_rate,
            "skill_usage": skill_usage,
            "recent_metrics": recent_metrics,
            "pending_suggestions": pending_suggestions,
        }

    # ========== Scheduler Status ==========

    def update_scheduler_status(self, task_name: str, status: str, details: str = "") -> dict:
        """Update scheduler task status."""
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            """CREATE TABLE IF NOT EXISTS scheduler_status (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_name TEXT NOT NULL,
                status TEXT NOT NULL,
                details TEXT DEFAULT '',
                last_run REAL NOT NULL
            )"""
        )
        cursor.execute(
            "INSERT OR REPLACE INTO scheduler_status (task_name, status, details, last_run) VALUES (?, ?, ?, ?)",
            (task_name, status, details, t),
        )
        self.db.commit()
        return {"task_name": task_name, "status": status, "last_run": t}

    def get_scheduler_status(self) -> list:
        """Get all scheduler task statuses."""
        cursor = self.db.cursor()
        cursor.execute("""CREATE TABLE IF NOT EXISTS scheduler_status (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_name TEXT NOT NULL,
            status TEXT NOT NULL,
            details TEXT DEFAULT '',
            last_run REAL NOT NULL
        )""")
        cursor.execute("SELECT * FROM scheduler_status ORDER BY last_run DESC")
        return dicts_from_rows(cursor.fetchall())

    def get_stats(self) -> dict:
        cursor = self.db.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM usage_patterns")
        patterns = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM error_patterns")
        errors = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM metrics")
        metrics_count = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM suggestions")
        suggestions_count = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM suggestions WHERE status = 'pending'")
        pending = cursor.fetchone()["c"]
        cursor.execute("SELECT COUNT(*) as c FROM suggestions WHERE status = 'applied'")
        applied = cursor.fetchone()["c"]
        return {
            "patterns": patterns,
            "error_patterns": errors,
            "metrics": metrics_count,
            "suggestions": suggestions_count,
            "pending": pending,
            "applied": applied,
        }
