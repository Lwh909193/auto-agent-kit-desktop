"""Skills API routes"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api/skills", tags=["skills"])


class SkillCreate(BaseModel):
    name: str
    description: str
    code: str
    category: str = "general"


class SkillUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    code: Optional[str] = None
    category: Optional[str] = None
    enabled: Optional[bool] = None


@router.get("")
async def list_skills(request: Request, category: Optional[str] = None, limit: int = 50, offset: int = 0):
    sys = request.app.state.skill_system
    return sys.list_skills(category, limit, offset)


@router.get("/{skill_id}")
async def get_skill(skill_id: int, request: Request):
    sys = request.app.state.skill_system
    skill = sys.get_skill(skill_id)
    if not skill:
        raise HTTPException(404, "Skill not found")
    return skill


@router.post("")
async def create_skill(req: SkillCreate, request: Request):
    sys = request.app.state.skill_system
    return sys.create_skill(req.name, req.description, req.code, req.category)


@router.put("/{skill_id}")
async def update_skill(skill_id: int, req: SkillUpdate, request: Request):
    sys = request.app.state.skill_system
    updates = {k: v for k, v in req.model_dump(exclude_none=True).items()}
    if not sys.update_skill(skill_id, **updates):
        raise HTTPException(404, "Skill not found")
    return {"ok": True}


@router.delete("/{skill_id}")
async def delete_skill(skill_id: int, request: Request):
    sys = request.app.state.skill_system
    if not sys.delete_skill(skill_id):
        raise HTTPException(404, "Skill not found or is built-in")
    return {"ok": True}


class SkillExecute(BaseModel):
    params: dict = {}


@router.post("/{skill_id}/execute")
async def execute_skill(skill_id: int, req: SkillExecute, request: Request):
    sys = request.app.state.skill_system
    return sys.execute_skill(skill_id, req.params)


@router.post("/record-from-task/{task_id}")
async def record_from_task(task_id: int, request: Request):
    sys = request.app.state.skill_system
    result = sys.record_from_task(task_id, request.app.state.db)
    if not result:
        raise HTTPException(400, "No steps found for this task")
    return result


@router.get("/stats/summary")
async def skill_stats(request: Request):
    sys = request.app.state.skill_system
    return sys.get_stats()
