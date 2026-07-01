"""Agent Engine — 集成 AutoAgentKit 核心模块

集成 PlanMode + ToolRouter + ErrorReflection + TaskLock
实现目标 → 步骤分解 → 逐步执行 → 错误恢复
"""
import json
import time
import traceback
from typing import Optional, List, Dict, Any
from ..database import now, dict_from_row, dicts_from_rows

# AutoAgentKit imports
from auto_agent_kit.core.plan_mode import PlanMode, PlanStep, StepStatus
from auto_agent_kit.core.tool_router import ToolRouter, ToolPhase
from auto_agent_kit.core.error_reflection import ErrorReflection, ErrorCategory, RecoveryStrategy
from auto_agent_kit.core.task_lock import TaskLock


class AgentEngine:
    """Agent 任务编排引擎 — 集成 AutoAgentKit 核心模块"""

    def __init__(self, db_conn):
        self.db = db_conn
        self.plan_mode = PlanMode(max_retries=2)
        self.tool_router = ToolRouter()
        self.error_reflection = ErrorReflection(max_retries=3)
        self.task_lock = TaskLock()
        self._register_builtin_tools()

    def _register_builtin_tools(self):
        """注册内置工具到 ToolRouter"""
        self.tool_router.register_batch([
            {"name": "web_search", "description": "搜索网络信息", "phase": "explore"},
            {"name": "web_fetch", "description": "获取网页内容", "phase": "explore"},
            {"name": "knowledge_search", "description": "搜索本地知识库", "phase": "explore"},
            {"name": "memory_query", "description": "查询记忆系统", "phase": "explore"},
            {"name": "python_exec", "description": "执行 Python 代码", "phase": "execute"},
            {"name": "file_read", "description": "读取文件", "phase": "execute"},
            {"name": "file_write", "description": "写入文件", "phase": "execute"},
            {"name": "skill_execute", "description": "执行已注册技能", "phase": "execute"},
            {"name": "summarize", "description": "总结文本内容", "phase": "review"},
            {"name": "validate", "description": "验证结果正确性", "phase": "review"},
        ])

    def create_task(self, title: str, description: str = "", plan: str = None) -> dict:
        """创建任务"""
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "INSERT INTO tasks (title, description, status, plan, tokens_used, created_at) VALUES (?, ?, 'pending', ?, 0, ?)",
            (title, description, plan, t),
        )
        self.db.commit()
        return {"id": cursor.lastrowid, "title": title, "status": "pending"}

    def get_task(self, task_id: int) -> Optional[dict]:
        """获取任务详情（含步骤）"""
        cursor = self.db.cursor()
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        task = dict_from_row(cursor.fetchone())
        if task:
            cursor.execute(
                "SELECT * FROM task_steps WHERE task_id = ? ORDER BY step_index",
                (task_id,),
            )
            task["steps"] = dicts_from_rows(cursor.fetchall())
        return task

    def list_tasks(self, limit: int = 50, offset: int = 0) -> list:
        """列出任务"""
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return dicts_from_rows(cursor.fetchall())

    def delete_task(self, task_id: int) -> bool:
        """删除任务"""
        cursor = self.db.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.db.commit()
        return cursor.rowcount > 0

    # ========== 步骤管理 ==========

    def add_step(self, task_id: int, description: str, tool_used: str = "") -> dict:
        """添加步骤"""
        cursor = self.db.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM task_steps WHERE task_id = ?", (task_id,))
        step_index = cursor.fetchone()["c"]
        t = time.time()
        cursor.execute(
            "INSERT INTO task_steps (task_id, step_index, description, tool_used, status, started_at) "
            "VALUES (?, ?, ?, ?, 'pending', ?)",
            (task_id, step_index, description, tool_used, t),
        )
        self.db.commit()
        return {"id": cursor.lastrowid, "step_index": step_index}

    def update_step(self, step_id: int, status: str, result: str = None, error: str = None):
        """更新步骤状态"""
        cursor = self.db.cursor()
        t = time.time()
        updates = {"status": status}
        if result is not None:
            updates["result"] = result
        if error is not None:
            updates["error"] = error
        if status in ("completed", "failed"):
            cursor.execute("SELECT started_at FROM task_steps WHERE id = ?", (step_id,))
            row = cursor.fetchone()
            if row and row["started_at"]:
                updates["duration_ms"] = (t - row["started_at"]) * 1000
            updates["completed_at"] = t

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [step_id]
        cursor.execute(f"UPDATE task_steps SET {set_clause} WHERE id = ?", values)
        self.db.commit()

    def update_task_status(self, task_id: int, status: str, result: str = None):
        """更新任务状态"""
        cursor = self.db.cursor()
        t = time.time()
        updates = {"status": status}
        if result is not None:
            updates["result"] = result
        if status in ("completed", "failed"):
            updates["completed_at"] = t
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [task_id]
        cursor.execute(f"UPDATE tasks SET {set_clause} WHERE id = ?", values)
        self.db.commit()

    # ========== 自动分解执行 ==========

    def auto_decompose(self, goal: str) -> list[str]:
        """自动将目标分解为步骤列表

        基于内置规则分解常见任务类型。
        """
        goal_lower = goal.lower()

        # 搜索类
        if any(kw in goal_lower for kw in ["搜索", "查找", "查询", "search", "find", "look up"]):
            return [
                f"搜索相关信息：{goal}",
                "整理搜索结果",
                "生成总结报告",
            ]

        # 分析类
        if any(kw in goal_lower for kw in ["分析", "分析", "研究", "调研", "analyze", "research"]):
            return [
                f"收集相关资料：{goal}",
                "分析收集到的信息",
                "生成分析报告",
            ]

        # 代码类
        if any(kw in goal_lower for kw in ["代码", "开发", "实现", "写", "code", "implement", "build", "create"]):
            return [
                f"理解需求：{goal}",
                "设计实现方案",
                "编写代码实现",
                "测试验证",
            ]

        # 学习类
        if any(kw in goal_lower for kw in ["学习", "了解", "学", "learn", "study"]):
            return [
                f"收集学习资料：{goal}",
                "整理关键知识点",
                "生成学习笔记",
            ]

        # 默认：通用分解
        return [
            f"理解目标：{goal}",
            "制定执行计划",
            "执行主要工作",
            "检查结果质量",
            "生成最终输出",
        ]

    def execute_task(self, task_id: int, goal: str = None) -> dict:
        """执行任务 — 自动分解 + 逐步执行

        使用 AutoAgentKit 的 PlanMode + ToolRouter + ErrorReflection
        """
        # 获取任务
        task = self.get_task(task_id)
        if not task:
            return {"error": "Task not found"}

        # 任务锁
        lock_name = f"task_{task_id}"
        if not self.task_lock.acquire(lock_name, timeout=600):
            return {"error": "Task is already being executed"}

        try:
            # 更新状态
            self.update_task_status(task_id, "running")

            # 使用 PlanMode 创建计划
            goal = goal or task["title"]
            steps = self.auto_decompose(goal)
            plan = self.plan_mode.create_plan(goal, steps)

            # 保存计划到任务
            self.update_task_status(task_id, "running", result=json.dumps({
                "goal": goal,
                "steps": steps,
                "plan_id": id(plan),
            }))

            # 保存步骤到数据库
            step_ids = []
            for ps in plan.steps:
                s = self.add_step(task_id, ps.description)
                step_ids.append(s["id"])

            # 设置 ToolRouter 阶段
            self.tool_router.set_phase(ToolPhase.EXPLORE)

            # 顺序执行
            results = []
            for i, ps in enumerate(plan.steps):
                step_id = step_ids[i]

                # 开始步骤
                self.plan_mode.start_step(ps.id)
                self.update_step(step_id, "in_progress")

                # 尝试执行
                success = False
                last_error = None
                for attempt in range(self.plan_mode.max_retries + 1):
                    try:
                        # 模拟执行（实际会调用对应工具）
                        step_result = self._execute_step(ps.description, task_id)
                        self.plan_mode.complete_step(ps.id, step_result)
                        self.update_step(step_id, "completed", result=str(step_result))
                        self.tool_router.use_tool(step_result.get("tool", "unknown"))
                        results.append({"step": ps.id, "status": "ok", "result": step_result})
                        success = True
                        break
                    except Exception as e:
                        last_error = str(e)
                        # ErrorReflection 分类
                        ref_result = self.error_reflection.classify_and_recover(
                            e, source=f"step_{ps.id}",
                            context={"step": ps.description, "attempt": attempt}
                        )
                        if ref_result["strategy"] in ("abort",):
                            break
                        time.sleep(1 * (2 ** attempt))  # 指数退避

                if not success:
                    self.plan_mode.fail_step(ps.id, last_error)
                    self.update_step(step_id, "failed", error=last_error)
                    self.error_reflection.report_recovery(False)
                    results.append({"step": ps.id, "status": "failed", "error": last_error})
                    # 切换阶段到审查
                    self.tool_router.set_phase(ToolPhase.REVIEW)
                    break

                # 切换阶段
                if i == 0:
                    self.tool_router.set_phase(ToolPhase.EXECUTE)
                elif i == len(plan.steps) - 1:
                    self.tool_router.set_phase(ToolPhase.REVIEW)

            # 判断整体结果
            all_ok = all(r["status"] == "ok" for r in results)
            final_status = "completed" if all_ok else "failed"
            self.update_task_status(task_id, final_status, result=json.dumps(results))

            # 记录到 evolution
            self._record_execution(task_id, final_status, results)

            return {
                "task_id": task_id,
                "status": final_status,
                "steps": len(results),
                "results": results,
                "tool_stats": self.tool_router.get_stats(),
                "error_stats": self.error_reflection.get_stats(),
            }

        finally:
            self.task_lock.release(lock_name)
            self.plan_mode.reset()

    def _execute_step(self, description: str, task_id: int) -> dict:
        """执行单个步骤，真实调用 system_tools 执行

        根据步骤描述自动匹配工具并调用，返回执行结果。
        """
        import asyncio
        from app.core.system_tools import execute_tool_call, TOOL_DEFINITIONS

        desc_lower = description.lower()

        # 工具匹配映射：关键词 -> (tool_name, params_builder)
        # 注意：更具体的关键词放前面，避免被通用关键词误匹配
        tool_map = [
            (["系统状态", "系统监控", "系统信息", "cpu", "内存", "磁盘"], "system_monitor",
             lambda: {}),
            (["浏览器", "browser", "网页"], "browser_navigate",
             lambda: {"url": description}),
            (["进程", "process", "启动", "kill"], "start_process",
             lambda: {"command": description, "timeout": 30}),
            (["下载", "download"], "download_file",
             lambda: {"url": description, "timeout": 30}),
            (["文件", "file", "目录", "folder"], "search_files",
             lambda: {"pattern": description, "root_dir": ".", "max_results": 10}),
            (["搜索", "查找", "查询", "search", "find"], "web_search",
             lambda: {"query": description, "max_results": 5}),
            (["获取", "读取", "fetch", "read", "get", "抓取"], "web_fetch",
             lambda: {"url": description, "max_chars": 5000}),
            (["代码", "实现", "编写", "code", "implement", "write"], "execute_command",
             lambda: {"command": description, "timeout": 30}),
            (["分析", "整理", "总结", "analyze", "summarize", "organize"], "web_search",
             lambda: {"query": description, "max_results": 5}),
            (["验证", "检查", "测试", "validate", "check", "test"], "web_fetch",
             lambda: {"url": description, "max_chars": 5000}),
        ]

        # 匹配工具
        matched_tool = None
        matched_params = None
        for keywords, tool_name, params_builder in tool_map:
            if any(kw in desc_lower for kw in keywords):
                matched_tool = tool_name
                matched_params = params_builder()
                break

        if not matched_tool:
            # 默认用 web_search
            matched_tool = "web_search"
            matched_params = {"query": description, "max_results": 5}

        # 执行
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(
                    execute_tool_call(matched_tool, matched_params)
                )
            finally:
                loop.close()

            return {
                "tool": matched_tool,
                "action": description,
                "result": result,
                "status": "ok",
            }
        except Exception as e:
            return {
                "tool": matched_tool,
                "action": description,
                "result": {"error": str(e)},
                "status": "error",
            }

    def _record_execution(self, task_id: int, status: str, results: list):
        """记录执行结果到 evolution 系统"""
        try:
            evo = getattr(self, '_evolution_engine', None)
            if evo:
                evo.record_metric(
                    "task_execution",
                    1.0 if status == "completed" else 0.0,
                    {"task_id": str(task_id), "steps": str(len(results))}
                )
        except Exception:
            pass

    # ========== 统计 ==========

    def get_stats(self) -> dict:
        """获取任务统计"""
        cursor = self.db.cursor()
        cursor.execute("SELECT COUNT(*) as c FROM tasks")
        total = cursor.fetchone()["c"]
        cursor.execute("SELECT status, COUNT(*) as c FROM tasks GROUP BY status")
        by_status = {r["status"]: r["c"] for r in cursor.fetchall()}
        cursor.execute("SELECT AVG(duration_ms) as avg_dur FROM task_steps WHERE status = 'completed'")
        avg_dur = cursor.fetchone()["avg_dur"] or 0

        # ToolRouter 统计
        tool_stats = self.tool_router.get_stats()
        # ErrorReflection 统计
        error_stats = self.error_reflection.get_stats()

        return {
            "total": total,
            "by_status": by_status,
            "avg_step_duration_ms": round(avg_dur, 2),
            "tools": tool_stats,
            "errors": error_stats,
        }
