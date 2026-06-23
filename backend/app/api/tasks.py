"""Tasks API routes — Agent 任务执行"""
import json
import asyncio
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


class TaskCreate(BaseModel):
    title: str
    description: str = ""
    plan: Optional[str] = None


class TaskExecute(BaseModel):
    goal: Optional[str] = None


@router.post("")
async def create_task(req: TaskCreate, request: Request):
    engine = request.app.state.agent_engine
    return engine.create_task(req.title, req.description, req.plan)


@router.get("")
async def list_tasks(request: Request, limit: int = 50, offset: int = 0):
    engine = request.app.state.agent_engine
    return engine.list_tasks(limit, offset)


@router.get("/{task_id}")
async def get_task(task_id: int, request: Request):
    engine = request.app.state.agent_engine
    task = engine.get_task(task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    return task


@router.delete("/{task_id}")
async def delete_task(task_id: int, request: Request):
    engine = request.app.state.agent_engine
    if not engine.delete_task(task_id):
        raise HTTPException(404, "Task not found")
    return {"ok": True}


@router.post("/{task_id}/execute")
async def execute_task(task_id: int, request: Request):
    """执行任务 — 自动分解 + 逐步执行"""
    engine = request.app.state.agent_engine
    # 尝试解析 body，允许空 body
    goal = None
    try:
        body = await request.json()
        goal = body.get("goal") if body else None
    except Exception:
        pass
    result = engine.execute_task(task_id, goal)
    if "error" in result:
        raise HTTPException(400, result["error"])
    return result


@router.get("/{task_id}/steps/stream")
async def stream_task_steps(task_id: int, request: Request):
    """SSE 流式返回步骤更新"""
    engine = request.app.state.agent_engine

    async def event_stream():
        task = engine.get_task(task_id)
        if not task:
            yield f"data: {json.dumps({'error': 'Task not found'})}\n\n"
            return

        # 发送初始状态
        yield f"data: {json.dumps({'type': 'init', 'task': task})}\n\n"

        # 轮询步骤更新（模拟 SSE）
        last_step_count = 0
        for _ in range(300):  # 最多等 5 分钟
            await asyncio.sleep(1)
            task = engine.get_task(task_id)
            if not task:
                break

            steps = task.get("steps", [])
            if len(steps) > last_step_count:
                for s in steps[last_step_count:]:
                    yield f"data: {json.dumps({'type': 'step', 'step': s})}\n\n"
                last_step_count = len(steps)

            # 检查是否有步骤状态变化
            for s in steps:
                if s.get("status") in ("in_progress", "completed", "failed"):
                    yield f"data: {json.dumps({'type': 'step_update', 'step': s})}\n\n"

            # 任务完成
            if task.get("status") in ("completed", "failed"):
                yield f"data: {json.dumps({'type': 'done', 'status': task['status'], 'task': task})}\n\n"
                break

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{task_id}/cancel")
async def cancel_task(task_id: int, request: Request):
    """取消正在执行的任务"""
    engine = request.app.state.agent_engine
    task = engine.get_task(task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    if task["status"] != "running":
        raise HTTPException(400, "Task is not running")

    # 释放任务锁
    lock_name = f"task_{task_id}"
    engine.task_lock.release(lock_name)
    engine.update_task_status(task_id, "failed", result="Cancelled by user")
    return {"ok": True, "status": "cancelled"}


@router.get("/stats/summary")
async def task_stats(request: Request):
    engine = request.app.state.agent_engine
    return engine.get_stats()
