"""本地模型管理 API — Ollama 模型拉取/删除/详情"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
import httpx
import json

router = APIRouter(prefix="/api/local-models", tags=["local-models"])

OLLAMA_BASE = "http://127.0.0.1:11434"


class PullRequest(BaseModel):
    name: str  # e.g. "llama3.2:1b"


@router.get("/list")
async def list_models():
    """列出已安装的本地模型"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{OLLAMA_BASE}/api/tags")
            if resp.status_code != 200:
                raise HTTPException(resp.status_code, "Ollama 服务异常")
            data = resp.json()
            models = []
            for m in data.get("models", []):
                models.append({
                    "name": m["name"],
                    "size": m.get("size", 0),
                    "modified_at": m.get("modified_at", ""),
                    "digest": m.get("digest", "")[:12],
                    "details": m.get("details", {}),
                })
            return {"models": models, "count": len(models)}
    except httpx.ConnectError:
        raise HTTPException(503, "Ollama 服务未运行")


@router.get("/info/{model_name:path}")
async def get_model_info(model_name: str):
    """获取模型详情"""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(f"{OLLAMA_BASE}/api/show", json={"name": model_name})
            if resp.status_code != 200:
                raise HTTPException(resp.status_code, f"模型 {model_name} 不存在")
            data = resp.json()
            return {
                "name": model_name,
                "modelfile": data.get("modelfile", ""),
                "parameters": data.get("parameters", ""),
                "template": data.get("template", ""),
                "details": data.get("details", {}),
                "model_info": data.get("model_info", {}),
            }
    except httpx.ConnectError:
        raise HTTPException(503, "Ollama 服务未运行")


@router.post("/pull")
async def pull_model(req: PullRequest):
    """拉取模型（异步触发）"""
    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            resp = await client.post(
                f"{OLLAMA_BASE}/api/pull",
                json={"name": req.name, "stream": False},
            )
            if resp.status_code != 200:
                error_text = resp.text[:200]
                raise HTTPException(resp.status_code, f"拉取失败: {error_text}")
            data = resp.json()
            return {
                "status": data.get("status", "unknown"),
                "name": req.name,
                "digest": data.get("digest", ""),
            }
    except httpx.ConnectError:
        raise HTTPException(503, "Ollama 服务未运行")
    except httpx.TimeoutException:
        raise HTTPException(504, "拉取超时（大模型下载可能需要更长时间）")


@router.delete("/{model_name:path}")
async def delete_model(model_name: str):
    """删除模型"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.delete(
                f"{OLLAMA_BASE}/api/delete",
                json={"name": model_name},
            )
            if resp.status_code != 200:
                raise HTTPException(resp.status_code, f"删除失败: {resp.text[:200]}")
            return {"status": "deleted", "name": model_name}
    except httpx.ConnectError:
        raise HTTPException(503, "Ollama 服务未运行")


@router.get("/running")
async def list_running_models():
    """列出当前运行的模型"""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{OLLAMA_BASE}/api/ps")
            if resp.status_code != 200:
                return {"models": [], "count": 0}
            data = resp.json()
            models = []
            for m in data.get("models", []):
                models.append({
                    "name": m.get("name", ""),
                    "size": m.get("size", 0),
                    "expires_at": m.get("expires_at", ""),
                    "size_vram": m.get("size_vram", 0),
                })
            return {"models": models, "count": len(models)}
    except httpx.ConnectError:
        return {"models": [], "count": 0, "error": "Ollama 未运行"}
