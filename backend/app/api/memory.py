"""Memory API routes — Enhanced with A-MEM Evolution + Extraction"""
from fastapi import APIRouter, HTTPException, Request, Query
from pydantic import BaseModel
from typing import Optional, List

router = APIRouter(prefix="/api/memory", tags=["memory"])


class EpisodicCreate(BaseModel):
    summary: str
    details: str = ""
    importance: float = 0.5
    tags: list = []
    event_time: Optional[float] = None


class EpisodicUpdate(BaseModel):
    summary: Optional[str] = None
    details: Optional[str] = None
    importance: Optional[float] = None
    tags: Optional[list] = None


class SemanticCreate(BaseModel):
    key: str
    value: str
    category: str = "general"
    confidence: float = 1.0
    source_type: Optional[str] = None
    source_id: Optional[str] = None


class SemanticUpdate(BaseModel):
    key: Optional[str] = None
    value: Optional[str] = None
    category: Optional[str] = None
    confidence: Optional[float] = None


class ProceduralCreate(BaseModel):
    name: str
    description: str = ""
    steps: list = []
    category: str = "general"


class LinkCreate(BaseModel):
    source_id: int
    source_type: str
    target_id: int
    target_type: str
    relation_type: str = "related"


class ExtractRequest(BaseModel):
    role: str
    content: str
    conversation_id: Optional[int] = None


# ========== Episodic ==========

@router.post("/episodic")
async def add_episodic(req: EpisodicCreate, request: Request):
    mem = request.app.state.memory_system
    return mem.add_episodic(req.summary, req.details, req.importance, req.tags, req.event_time)


@router.put("/episodic/{mem_id}")
async def update_episodic(mem_id: int, req: EpisodicUpdate, request: Request):
    mem = request.app.state.memory_system
    if not mem.update_episodic(mem_id, req.summary, req.details, req.importance, req.tags):
        raise HTTPException(404, "Memory not found")
    return {"ok": True}


@router.get("/episodic")
async def list_episodic(
    request: Request,
    limit: int = 50,
    offset: int = 0,
    days: Optional[int] = None,
    min_importance: Optional[float] = None,
):
    mem = request.app.state.memory_system
    return mem.list_episodic(limit, offset, days, min_importance)


@router.get("/episodic/{mem_id}")
async def get_episodic(mem_id: int, request: Request):
    mem = request.app.state.memory_system
    cursor = mem.db.cursor()
    cursor.execute("SELECT * FROM episodic_memory WHERE id = ?", (mem_id,))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, "Memory not found")
    return dict(row)


@router.delete("/episodic/{mem_id}")
async def delete_episodic(mem_id: int, request: Request):
    mem = request.app.state.memory_system
    if not mem.delete_episodic(mem_id):
        raise HTTPException(404, "Memory not found")
    return {"ok": True}


# ========== Semantic ==========

@router.post("/semantic")
async def add_semantic(req: SemanticCreate, request: Request):
    mem = request.app.state.memory_system
    return mem.add_semantic(req.key, req.value, req.category, req.confidence, req.source_type, req.source_id)


@router.put("/semantic/{mem_id}")
async def update_semantic(mem_id: int, req: SemanticUpdate, request: Request):
    mem = request.app.state.memory_system
    if not mem.update_semantic(mem_id, req.key, req.value, req.category, req.confidence):
        raise HTTPException(404, "Memory not found")
    return {"ok": True}


@router.get("/semantic")
async def list_semantic(
    request: Request,
    limit: int = 50,
    offset: int = 0,
    category: Optional[str] = None,
):
    mem = request.app.state.memory_system
    return mem.list_semantic(limit, offset, category)


@router.get("/semantic/{mem_id}")
async def get_semantic(mem_id: int, request: Request):
    mem = request.app.state.memory_system
    cursor = mem.db.cursor()
    cursor.execute("SELECT * FROM semantic_memory WHERE id = ?", (mem_id,))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, "Memory not found")
    return dict(row)


@router.get("/semantic/{mem_id}/links")
async def get_semantic_links(mem_id: int, request: Request):
    mem = request.app.state.memory_system
    return mem.get_semantic_links(mem_id)


@router.delete("/semantic/{mem_id}")
async def delete_semantic(mem_id: int, request: Request):
    mem = request.app.state.memory_system
    if not mem.delete_semantic(mem_id):
        raise HTTPException(404, "Memory not found")
    return {"ok": True}


# ========== Links ==========

@router.get("/links")
async def get_all_links(request: Request, limit: int = 100):
    mem = request.app.state.memory_system
    return mem.get_all_links(limit)


@router.post("/links")
async def create_link(req: LinkCreate, request: Request):
    mem = request.app.state.memory_system
    return mem.create_link(req.source_id, req.source_type, req.target_id, req.target_type, req.relation_type)


# ========== Procedural ==========

@router.post("/procedural")
async def add_procedural(req: ProceduralCreate, request: Request):
    mem = request.app.state.memory_system
    return mem.add_procedural(req.name, req.description, req.steps, req.category)


# ========== Search ==========

@router.get("/search")
async def search_memory(request: Request, query: str, limit: int = 20):
    mem = request.app.state.memory_system
    episodic = mem.search_episodic(query, limit)
    semantic = mem.search_semantic(query, limit)
    procedural = mem.search_procedural(query, limit)
    return {"episodic": episodic, "semantic": semantic, "procedural": procedural}


# ========== Extraction ==========

@router.post("/extract")
async def extract_from_message(req: ExtractRequest, request: Request):
    mem = request.app.state.memory_system
    return mem.extract_from_message(req.role, req.content, req.conversation_id)


# ========== Similarity ==========

@router.get("/similar")
async def find_similar(request: Request, threshold: float = 0.85):
    mem = request.app.state.memory_system
    return mem.find_similar_memories(threshold)


@router.post("/merge")
async def merge_memories(req: MergeRequest, request: Request):
    mem = request.app.state.memory_system
    return mem.merge_memories(req.keep_id, req.merge_id)


class MergeRequest(BaseModel):
    keep_id: int
    merge_id: int


# ========== Consolidation ==========

@router.post("/consolidate")
async def consolidate(request: Request):
    mem = request.app.state.memory_system
    return mem.consolidate()


# ========== Stats ==========

@router.get("/stats")
async def memory_stats(request: Request):
    mem = request.app.state.memory_system
    return mem.get_stats()
