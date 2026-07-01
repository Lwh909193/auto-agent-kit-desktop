"""子代理 API — 并行任务管理与监控"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from app.core.sub_agent_manager import SubAgentManager

router = APIRouter(prefix="/api/subagents", tags=["subagents"])

# 全局单例
manager = SubAgentManager(max_concurrent=5)


class SpawnRequest(BaseModel):
    name: str
    goal: str
    mode: str = "reasoning"
    model: str = "huoshan/deepseek-v4-flash"
    timeout: int = 300


class SpawnBatchRequest(BaseModel):
    tasks: List[SpawnRequest]
    timeout: int = 300


@router.post("/spawn")
async def api_spawn(req: SpawnRequest):
    """创建并启动一个子代理"""
    try:
        agent = await manager.spawn(req.name, req.goal, req.mode, req.model, req.timeout)
        return {
            "id": agent.id,
            "name": agent.name,
            "status": agent.status,
            "goal": agent.goal,
            "mode": agent.mode,
        }
    except RuntimeError as e:
        raise HTTPException(status_code=429, detail=str(e))


@router.post("/spawn-batch")
async def api_spawn_batch(req: SpawnBatchRequest):
    """批量创建并等待全部完成"""
    tasks = [t.model_dump() for t in req.tasks]
    agents = await manager.spawn_parallel(tasks, req.timeout)
    return {
        "total": len(agents),
        "agents": [
            {
                "id": a.id,
                "name": a.name,
                "status": a.status,
                "goal": a.goal,
                "mode": a.mode,
                "duration_ms": a.duration_ms,
                "result": a.result,
                "error": a.error,
            }
            for a in agents
        ],
    }


@router.get("/agents")
async def api_list_agents(status: Optional[str] = None, limit: int = 50):
    """列出子代理"""
    agents = await manager.list_agents(status, limit)
    return {
        "total": len(agents),
        "agents": [
            {
                "id": a.id,
                "name": a.name,
                "status": a.status,
                "goal": a.goal,
                "mode": a.mode,
                "created_at": a.created_at,
                "started_at": a.started_at,
                "completed_at": a.completed_at,
                "duration_ms": a.duration_ms,
                "result": a.result,
                "error": a.error,
            }
            for a in agents
        ],
    }


@router.get("/agents/{agent_id}")
async def api_get_agent(agent_id: str):
    """获取子代理详情"""
    agent = await manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="子代理不存在")
    return {
        "id": agent.id,
        "name": agent.name,
        "status": agent.status,
        "goal": agent.goal,
        "mode": agent.mode,
        "created_at": agent.created_at,
        "started_at": agent.started_at,
        "completed_at": agent.completed_at,
        "duration_ms": agent.duration_ms,
        "result": agent.result,
        "error": agent.error,
        "logs": agent.logs,
    }


@router.post("/agents/{agent_id}/cancel")
async def api_cancel_agent(agent_id: str):
    """取消子代理"""
    ok = await manager.cancel_agent(agent_id)
    if not ok:
        raise HTTPException(status_code=400, detail="无法取消（已完成或不存在）")
    return {"ok": True}


@router.post("/clear")
async def api_clear_completed(max_age_minutes: int = 60):
    """清理已完成/失败/取消的子代理"""
    count = await manager.clear_completed(max_age_minutes)
    return {"cleared": count}


@router.get("/stats")
async def api_subagent_stats():
    """子代理统计"""
    return manager.get_stats()
