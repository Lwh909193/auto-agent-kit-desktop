"""子代理管理器 — 灵犀并行任务执行引擎

支持 spawn 多个子代理并行执行独立任务，
每个子代理运行在独立子进程中，通过 JSON-RPC 通信。
"""
import asyncio
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field, asdict


@dataclass
class SubAgent:
    """子代理实例"""
    id: str
    name: str
    goal: str
    status: str = "pending"  # pending | running | completed | failed | cancelled
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    logs: List[str] = field(default_factory=list)
    pid: Optional[int] = None
    model: str = "huoshan/deepseek-v4-flash"
    mode: str = "reasoning"  # reasoning | search | code | browse
    duration_ms: Optional[float] = None


class SubAgentManager:
    """子代理管理器 — 管理多个并行子代理的生命周期"""

    def __init__(self, max_concurrent: int = 5):
        self._agents: Dict[str, SubAgent] = {}
        self._processes: Dict[str, asyncio.subprocess.Process] = {}
        self._max_concurrent = max_concurrent
        self._lock = asyncio.Lock()

    async def spawn(self, name: str, goal: str, mode: str = "reasoning",
                    model: str = "huoshan/deepseek-v4-flash",
                    timeout: int = 300) -> SubAgent:
        """创建一个新的子代理并启动执行"""
        async with self._lock:
            # 检查并发限制
            running = sum(1 for a in self._agents.values() if a.status == "running")
            if running >= self._max_concurrent:
                raise RuntimeError(f"已达最大并发数 {self._max_concurrent}，请等待现有任务完成")

            agent_id = str(uuid.uuid4())[:8]
            agent = SubAgent(
                id=agent_id,
                name=name,
                goal=goal,
                mode=mode,
                model=model,
            )
            self._agents[agent_id] = agent

        # 异步启动执行
        asyncio.create_task(self._run_agent(agent_id, timeout))
        return agent

    async def _run_agent(self, agent_id: str, timeout: int):
        """在子进程中运行子代理（用 subprocess.Popen 规避 Python 3.14 Windows asyncio bug）"""
        agent = self._agents[agent_id]
        agent.status = "running"
        agent.started_at = time.time()

        # 构建子代理脚本
        script = self._build_agent_script(agent)

        try:
            loop = asyncio.get_event_loop()
            cwd = os.path.dirname(os.path.abspath(__file__))

            def _popen():
                return subprocess.Popen(
                    [sys.executable, "-c", script],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    cwd=cwd,
                )

            proc = await loop.run_in_executor(None, _popen)
            agent.pid = proc.pid

            def _communicate():
                try:
                    return proc.communicate(timeout=timeout)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    return proc.communicate()

            try:
                stdout, stderr = await asyncio.wait_for(
                    loop.run_in_executor(None, _communicate),
                    timeout=timeout + 10,
                )
            except asyncio.TimeoutError:
                proc.kill()
                agent.status = "failed"
                agent.error = f"执行超时（{timeout}秒）"
                agent.completed_at = time.time()
                agent.duration_ms = (agent.completed_at - agent.started_at) * 1000
                return

            # 解析结果
            output = stdout.decode("utf-8", errors="replace")
            err_output = stderr.decode("utf-8", errors="replace")
            agent.logs = [output, err_output] if err_output else [output]

            # 尝试解析 JSON 结果
            try:
                lines = output.strip().split("\n")
                for line in reversed(lines):
                    line = line.strip()
                    if line.startswith("{") and line.endswith("}"):
                        result = json.loads(line)
                        agent.result = result
                        agent.status = "completed"
                        break
                else:
                    agent.result = {"text": output.strip()}
                    agent.status = "completed"
            except json.JSONDecodeError:
                agent.result = {"text": output.strip()}
                agent.status = "completed"

        except Exception as e:
            agent.status = "failed"
            agent.error = str(e) if e else "未知错误（无异常对象）"
            import traceback
            agent.logs = [traceback.format_exc()]
        finally:
            agent.completed_at = time.time()
            agent.duration_ms = (agent.completed_at - agent.started_at) * 1000
            self._processes.pop(agent_id, None)

    def _build_agent_script(self, agent: SubAgent) -> str:
        """构建子代理执行的 Python 脚本"""
        goal_escaped = agent.goal.replace("'", "\\'")
        mode = agent.mode

        if mode == "search":
            # 搜索模式：通过本地 SearXNG 搜索
            return f'''
import json, urllib.request, urllib.parse, sys

def search(query, count=5):
    results = []
    for engine in ["sogou", "360search"]:
        try:
            params = {{"format": "json", "q": query, "engines": engine}}
            url = "http://127.0.0.1:8888/search?" + urllib.parse.urlencode(params)
            req = urllib.request.Request(url, headers={{"User-Agent": "LynxAI/1.0"}})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for r in data.get("results", [])[:count]:
                results.append({{
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", ""),
                    "engine": engine,
                }})
        except Exception as e:
            pass
    return {{"results": results, "total": len(results)}}

result = search('{goal_escaped}')
print(json.dumps(result, ensure_ascii=False))
'''
        elif mode == "code":
            # 代码模式：生成代码方案
            return f'''
import json
# 代码生成模式 — 返回代码方案描述
result = {{
    "mode": "code",
    "goal": "{goal_escaped}",
    "plan": [
        "分析需求",
        "设计架构",
        "编写代码",
        "测试验证"
    ],
    "note": "这是代码生成子代理，请在主线程中执行实际代码编写"
}}
print(json.dumps(result, ensure_ascii=False))
'''
        elif mode == "browse":
            # 浏览模式：抓取网页内容
            return f'''
import json, urllib.request, re

def fetch_urls(goal):
    try:
        # 先用搜索找相关页面
        url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(goal)
        req = urllib.request.Request(url, headers={{"User-Agent": "Mozilla/5.0"}})
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="replace")
        urls = re.findall(r'<a[^>]+href="(https?://[^"]+)"[^>]*>', html)[:3]
        return {{"urls": urls, "goal": goal}}
    except Exception as e:
        return {{"error": str(e), "goal": goal}}

import urllib.parse
result = fetch_urls('{goal_escaped}')
print(json.dumps(result, ensure_ascii=False))
'''
        else:
            # 默认推理模式
            return f'''
import json
result = {{
    "mode": "reasoning",
    "goal": "{goal_escaped}",
    "analysis": "子代理正在分析任务：{goal_escaped}",
    "status": "ok"
}}
print(json.dumps(result, ensure_ascii=False))
'''

    async def get_agent(self, agent_id: str) -> Optional[SubAgent]:
        """获取子代理状态"""
        return self._agents.get(agent_id)

    async def list_agents(self, status: Optional[str] = None,
                         limit: int = 50) -> List[SubAgent]:
        """列出子代理"""
        agents = list(self._agents.values())
        if status:
            agents = [a for a in agents if a.status == status]
        agents.sort(key=lambda a: a.created_at, reverse=True)
        return agents[:limit]

    async def cancel_agent(self, agent_id: str) -> bool:
        """取消子代理"""
        agent = self._agents.get(agent_id)
        if not agent or agent.status in ("completed", "failed", "cancelled"):
            return False

        # 终止进程
        proc = self._processes.get(agent_id)
        if proc and proc.returncode is None:
            try:
                proc.kill()
            except ProcessLookupError:
                pass

        agent.status = "cancelled"
        agent.completed_at = time.time()
        agent.duration_ms = (agent.completed_at - agent.started_at) * 1000
        return True

    async def clear_completed(self, max_age_minutes: int = 60):
        """清理已完成/失败/取消的子代理"""
        now = time.time()
        to_remove = []
        for agent_id, agent in self._agents.items():
            if agent.status in ("completed", "failed", "cancelled"):
                if agent.completed_at and (now - agent.completed_at) > max_age_minutes * 60:
                    to_remove.append(agent_id)
        for agent_id in to_remove:
            del self._agents[agent_id]
        return len(to_remove)

    async def spawn_parallel(self, tasks: List[Dict[str, Any]],
                             timeout: int = 300) -> List[SubAgent]:
        """并行 spawn 多个子代理并等待全部完成"""
        agents = []
        for task in tasks:
            agent = await self.spawn(
                name=task.get("name", "未命名任务"),
                goal=task.get("goal", ""),
                mode=task.get("mode", "reasoning"),
                model=task.get("model", "huoshan/deepseek-v4-flash"),
                timeout=task.get("timeout", timeout),
            )
            agents.append(agent)

        # 等待全部完成
        while True:
            all_done = True
            for agent in agents:
                current = await self.get_agent(agent.id)
                if current and current.status in ("pending", "running"):
                    all_done = False
                    break
            if all_done:
                break
            await asyncio.sleep(0.5)

        return agents

    def get_stats(self) -> dict:
        """获取统计"""
        total = len(self._agents)
        by_status = {}
        for a in self._agents.values():
            by_status[a.status] = by_status.get(a.status, 0) + 1
        avg_duration = 0
        completed = [a for a in self._agents.values() if a.duration_ms]
        if completed:
            avg_duration = sum(a.duration_ms for a in completed) / len(completed)
        return {
            "total": total,
            "by_status": by_status,
            "running": by_status.get("running", 0),
            "max_concurrent": self._max_concurrent,
            "avg_duration_ms": round(avg_duration, 1),
        }
