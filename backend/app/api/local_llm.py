"""本地 LLM API — 管理 llama-server 子进程"""
import os
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional, List

router = APIRouter(prefix="/api/local-llm", tags=["local-llm"])


class LoadModelRequest(BaseModel):
    model_path: str
    n_ctx: int = 2048
    n_gpu_layers: int = 99


class ChatRequest(BaseModel):
    messages: list
    temperature: float = 0.7
    max_tokens: int = 2048


@router.get("/models")
async def list_available_models(request: Request):
    """扫描 models/ 目录下的 GGUF 文件"""
    engine = request.app.state.local_llm
    return {"models": engine.get_available_models()}


@router.get("/status")
async def get_status(request: Request):
    """获取 llama-server 运行状态"""
    engine = request.app.state.local_llm
    return engine.get_status()


@router.post("/load")
async def load_model(req: LoadModelRequest, request: Request):
    """加载 GGUF 模型（启动 llama-server 子进程）"""
    engine = request.app.state.local_llm
    result = engine.start_server(
        model_path=req.model_path,
        n_ctx=req.n_ctx,
        n_gpu_layers=req.n_gpu_layers,
    )
    if "error" in result:
        raise HTTPException(400, result["error"])
    return result


@router.post("/unload")
async def unload_model(request: Request):
    """卸载模型（停止 llama-server 子进程）"""
    engine = request.app.state.local_llm
    return engine.stop_server()


@router.post("/chat")
async def local_chat(req: ChatRequest, request: Request):
    """使用本地模型聊天"""
    engine = request.app.state.local_llm
    result = engine.chat_completion(
        messages=req.messages,
        temperature=req.temperature,
        max_tokens=req.max_tokens,
    )
    if "error" in result:
        raise HTTPException(500, result["error"])
    return result


@router.get("/models-dir")
async def get_models_dir(request: Request):
    """获取模型目录路径"""
    from app.core.local_llm import get_models_dir
    return {"path": get_models_dir()}


@router.get("/server-available")
async def check_server_available(request: Request):
    """检查 llama-server 二进制是否存在"""
    from app.core.local_llm import is_server_available
    return {"available": is_server_available()}


@router.get("/recommended-models")
async def list_recommended_models(request: Request):
    """获取推荐模型列表（一键下载）"""
    from app.core.local_llm import get_recommended_models
    return {"models": get_recommended_models()}


@router.post("/download-model")
async def download_model(req: dict, request: Request):
    """下载推荐模型（后台任务）"""
    from app.core.local_llm import get_recommended_models, download_model_stream, get_models_dir
    import threading

    model_name = req.get("model_name", "")
    if not model_name:
        raise HTTPException(400, "model_name 不能为空")

    # 查找模型配置
    models = get_recommended_models()
    model_cfg = None
    for m in models:
        if m["name"] == model_name:
            model_cfg = m
            break
    if not model_cfg:
        raise HTTPException(404, f"未找到模型: {model_name}")

    # 检查是否已存在
    models_dir = get_models_dir()
    dest_path = os.path.join(models_dir, model_cfg["filename"])
    if os.path.exists(dest_path):
        return {"status": "already_exists", "path": dest_path}

    # 创建进度追踪器
    from app.core.local_llm import DownloadProgress
    progress = DownloadProgress()
    key = f"download_{model_name}"
    request.app.state.download_progress = getattr(request.app.state, "download_progress", {})
    request.app.state.download_progress[key] = progress

    def _download():
        def callback(downloaded, total, pct):
            progress.downloaded = downloaded
            progress.total = total
            progress.pct = pct

        result = download_model_stream(model_cfg["url"], dest_path, callback)
        progress.done = True
        if "error" in result:
            progress.error = result["error"]
        progress.result = result

    thread = threading.Thread(target=_download, daemon=True)
    thread.start()

    return {"status": "started", "key": key, "model": model_name}


@router.get("/download-progress/{model_name}")
async def get_download_progress(model_name: str, request: Request):
    """获取下载进度"""
    key = f"download_{model_name}"
    download_progress = getattr(request.app.state, "download_progress", {})
    progress = download_progress.get(key)
    if not progress:
        return {"status": "not_found"}
    return {
        "downloaded": progress.downloaded,
        "total": progress.total,
        "pct": progress.pct,
        "done": progress.done,
        "error": progress.error,
    }
