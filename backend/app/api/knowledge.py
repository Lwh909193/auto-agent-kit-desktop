"""Knowledge API routes"""
from fastapi import APIRouter, HTTPException, Request, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional
import os
import tempfile
from pathlib import Path

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


class SearchRequest(BaseModel):
    query: str
    limit: int = 20
    semantic: bool = False
    doc_type: Optional[str] = None
    tag: Optional[str] = None
    date_from: Optional[float] = None
    date_to: Optional[float] = None


class ImportTextRequest(BaseModel):
    title: str
    content: str
    source: str = "manual"
    tags: list = []


class BatchImportRequest(BaseModel):
    file_paths: list


class AddTagRequest(BaseModel):
    chunk_id: int
    tag: str


class RemoveTagRequest(BaseModel):
    chunk_id: int
    tag: str


class ReindexRequest(BaseModel):
    doc_id: Optional[int] = None


@router.post("/import")
async def import_document(request: Request, file: UploadFile = File(...), title: Optional[str] = Form(None)):
    engine = request.app.state.knowledge_engine
    suffix = Path(file.filename).suffix if file.filename else ".txt"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    try:
        result = engine.import_document(tmp_path, title or file.filename)
        if "error" in result:
            raise HTTPException(400, result["error"])
        return result
    finally:
        os.unlink(tmp_path)


@router.post("/import-text")
async def import_text(req: ImportTextRequest, request: Request):
    engine = request.app.state.knowledge_engine
    result = engine.import_text(req.title, req.content, req.source, req.tags)
    if "error" in result:
        raise HTTPException(400, result["error"])
    return result


@router.post("/import-path")
async def import_from_path(request: Request):
    body = await request.json()
    file_path = body.get("file_path", "")
    title = body.get("title")
    engine = request.app.state.knowledge_engine
    result = engine.import_document(file_path, title)
    if "error" in result:
        raise HTTPException(400, result["error"])
    return result


@router.get("/docs")
async def list_docs(request: Request, limit: int = 50, offset: int = 0):
    engine = request.app.state.knowledge_engine
    return engine.list_docs(limit, offset)


@router.get("/docs/{doc_id}")
async def get_doc(doc_id: int, request: Request):
    engine = request.app.state.knowledge_engine
    doc = engine.get_doc(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    return doc


@router.delete("/docs/{doc_id}")
@router.post("/docs/{doc_id}")
@router.post("/docs/{doc_id}/delete")
async def delete_doc(doc_id: int, request: Request):
    engine = request.app.state.knowledge_engine
    if not engine.delete_doc(doc_id):
        raise HTTPException(404, "Document not found")
    return {"ok": True}


@router.post("/search")
@router.get("/search")
async def search(request: Request, q: str = "", limit: int = 20, semantic: bool = False,
                 doc_type: Optional[str] = None, tag: Optional[str] = None,
                 date_from: Optional[float] = None, date_to: Optional[float] = None):
    engine = request.app.state.knowledge_engine
    query = q
    filters = {}
    if request.method == "POST":
        body = await request.json()
        query = body.get("query", q)
        limit = body.get("limit", limit)
        semantic = body.get("semantic", semantic)
        filters["doc_type"] = body.get("doc_type")
        filters["tag"] = body.get("tag")
        filters["date_from"] = body.get("date_from")
        filters["date_to"] = body.get("date_to")
    else:
        filters["doc_type"] = doc_type
        filters["tag"] = tag
        filters["date_from"] = date_from
        filters["date_to"] = date_to
    return engine.search(query, limit, semantic, filters)


@router.get("/stats")
async def knowledge_stats(request: Request):
    engine = request.app.state.knowledge_engine
    return engine.get_stats()


# ========== Tags ==========

@router.post("/tags")
async def add_tag(req: AddTagRequest, request: Request):
    engine = request.app.state.knowledge_engine
    return engine.add_tag(req.chunk_id, req.tag)


@router.get("/tags")
async def list_tags(request: Request, doc_id: Optional[int] = None):
    engine = request.app.state.knowledge_engine
    return engine.list_tags(doc_id)


@router.delete("/tags")
@router.post("/tags/remove")
async def remove_tag(req: RemoveTagRequest, request: Request):
    engine = request.app.state.knowledge_engine
    if not engine.remove_tag(req.chunk_id, req.tag):
        raise HTTPException(404, "Tag not found")
    return {"ok": True}


# ========== Batch ==========

@router.post("/batch-import")
async def batch_import(req: BatchImportRequest, request: Request):
    engine = request.app.state.knowledge_engine
    return engine.batch_import(req.file_paths)


# ========== Re-index ==========

@router.post("/reindex")
@router.post("/reindex-all")
async def reindex(request: Request):
    engine = request.app.state.knowledge_engine
    body = await request.json() if request.headers.get("content-length") else {}
    doc_id = body.get("doc_id") if body else None
    return engine.reindex(doc_id)
