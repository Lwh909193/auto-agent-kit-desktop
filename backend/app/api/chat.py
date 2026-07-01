"""Chat API routes"""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import json
import asyncio
import httpx
import os

# Auto-detect API key from env vars or saved settings
def _resolve_api_key(provider: str, api_key: str, request: Request) -> str:
    """Resolve API key: explicit > env var > saved settings."""
    if api_key:
        return api_key
    env_key_name = f"{provider.upper()}_API_KEY"
    env_val = os.environ.get(env_key_name, "")
    if env_val:
        return env_val
    try:
        cursor = request.app.state.db.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", (f"{provider}_api_key",))
        row = cursor.fetchone()
        if row and row["value"]:
            return row["value"]
    except Exception:
        pass
    return ""


router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    conversation_id: Optional[int] = None
    message: str
    model: str = "deepseek-chat"
    provider: str = "deepseek"
    api_key: str = ""
    temperature: float = 0.7
    max_tokens: int = 4096
    images: list[str] = []  # base64 encoded images


class ConversationCreate(BaseModel):
    title: str = "新对话"
    model: str = ""
    system_prompt: str = ""


@router.post("/conversations")
async def create_conversation(req: ConversationCreate, request: Request):
    engine = request.app.state.chat_engine
    return engine.create_conversation(req.title, req.model, req.system_prompt)


@router.get("/conversations")
async def list_conversations(request: Request, limit: int = 50, offset: int = 0):
    engine = request.app.state.chat_engine
    return engine.list_conversations(limit, offset)


@router.get("/conversations/{conv_id}")
async def get_conversation(conv_id: int, request: Request):
    engine = request.app.state.chat_engine
    conv = engine.get_conversation(conv_id)
    if not conv:
        raise HTTPException(404, "Conversation not found")
    conv["messages"] = engine.get_messages(conv_id)
    return conv


@router.post("/conversations/{conv_id}/messages")
async def send_message(conv_id: int, request: Request):
    """Send a message to a conversation (non-streaming)."""
    body = await request.json()
    engine = request.app.state.chat_engine
    conv = engine.get_conversation(conv_id)
    if not conv:
        raise HTTPException(404, "Conversation not found")

    content = body.get("content", "")
    model = body.get("model", "deepseek-chat")
    provider = body.get("provider", "deepseek")
    api_key = _resolve_api_key(provider, body.get("api_key", ""), request)
    images = body.get("images", [])

    # Build messages
    existing = engine.get_messages(conv_id)
    messages = [{"role": m["role"], "content": m["content"]} for m in existing]
    # 构建用户消息（支持多模态）
    if images:
        content_parts = [{"type": "text", "text": content}]
        for img_b64 in images:
            content_parts.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}
            })
        messages.append({"role": "user", "content": content_parts})
    else:
        messages.append({"role": "user", "content": content})

    import httpx
    all_providers = engine.get_all_providers()
    provider_config = all_providers.get(provider, {})
    base_url = provider_config.get("base_url", "")
    if not base_url:
        raise HTTPException(400, f"Unknown provider: {provider}")

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "temperature": body.get("temperature", 0.7),
        "max_tokens": body.get("max_tokens", 4096),
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            if resp.status_code != 200:
                # Save user message even on failure
                engine.add_message(conv_id, "user", content)
                raise HTTPException(resp.status_code, resp.text)
            data = resp.json()
            reply = data["choices"][0]["message"]["content"]

            engine.add_message(conv_id, "user", content)
            engine.add_message(conv_id, "assistant", reply)

            # Auto-extract memories from assistant reply
            try:
                mem = request.app.state.memory_system
                mem.extract_from_message("assistant", reply, conv_id)
            except Exception:
                pass

            return {"content": reply, "model": model}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@router.get("/conversations/{conv_id}/messages")
async def get_messages(conv_id: int, request: Request):
    engine = request.app.state.chat_engine
    conv = engine.get_conversation(conv_id)
    if not conv:
        raise HTTPException(404, "Conversation not found")
    return engine.get_messages(conv_id)


@router.get("/search")
async def search_messages(request: Request, q: str = "", limit: int = 20, offset: int = 0):
    """搜索对话消息"""
    if not q.strip():
        return {"results": [], "total": 0}
    engine = request.app.state.chat_engine
    return engine.search_messages(q.strip(), limit, offset)


@router.delete("/conversations/{conv_id}")
@router.post("/conversations/{conv_id}/delete")
async def delete_conversation(conv_id: int, request: Request):
    engine = request.app.state.chat_engine
    if not engine.delete_conversation(conv_id):
        raise HTTPException(404, "Conversation not found")
    return {"ok": True}


@router.post("/completions")
async def chat_completion(req: ChatRequest, request: Request):
    """Non-streaming chat completion."""
    engine = request.app.state.chat_engine
    # Auto-resolve API key
    resolved_key = _resolve_api_key(req.provider, req.api_key, request)
    messages = []
    if req.conversation_id:
        existing = engine.get_messages(req.conversation_id)
        for m in existing:
            messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": req.message})

    # 本地推理
    if req.provider == "local":
        local_engine = getattr(request.app.state, 'local_llm', None)
        if not local_engine or not local_engine.is_running():
            raise HTTPException(400, "本地模型未加载，请先在「本地模型」面板加载模型")
        result = local_engine.chat_completion(
            messages=messages,
            temperature=req.temperature,
            max_tokens=req.max_tokens,
        )
        if "error" in result:
            raise HTTPException(500, result["error"])
        if req.conversation_id:
            engine.add_message(req.conversation_id, "user", req.message)
            engine.add_message(req.conversation_id, "assistant", result["content"])
        return result

    import httpx
    all_providers = engine.get_all_providers()
    provider_config = all_providers.get(req.provider, {})
    base_url = provider_config.get("base_url", "")
    if not base_url:
        raise HTTPException(400, f"Unknown provider: {req.provider}")

    headers = {"Content-Type": "application/json"}
    if resolved_key:
        headers["Authorization"] = f"Bearer {resolved_key}"

    payload = {
        "model": req.model,
        "messages": messages,
        "stream": False,
        "temperature": req.temperature,
        "max_tokens": req.max_tokens,
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            if resp.status_code != 200:
                raise HTTPException(resp.status_code, resp.text)
            data = resp.json()
            content = data["choices"][0]["message"]["content"]

            if req.conversation_id:
                engine.add_message(req.conversation_id, "user", req.message)
                engine.add_message(req.conversation_id, "assistant", content)

                # Auto-extract memories from assistant reply
                try:
                    mem = request.app.state.memory_system
                    mem.extract_from_message("assistant", content, req.conversation_id)
                except Exception:
                    pass

            return {"content": content, "model": req.model}
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/completions/tool-stream")
async def chat_tool_stream(req: ChatRequest, request: Request):
    """Streaming chat with automatic computer operation tools.
    
    AI 自动判断是否需要操作电脑，调用工具后返回结果。
    """
    engine = request.app.state.chat_engine
    resolved_key = _resolve_api_key(req.provider, req.api_key, request)

    messages = []
    if req.conversation_id:
        existing = engine.get_messages(req.conversation_id)
        for m in existing:
            messages.append({"role": m["role"], "content": m["content"]})
        engine.add_message(req.conversation_id, "user", req.message)
    # 构建用户消息（支持多模态）
    if req.images:
        content_parts = [{"type": "text", "text": req.message}]
        for img_b64 in req.images:
            content_parts.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}
            })
        messages.append({"role": "user", "content": content_parts})
    else:
        messages.append({"role": "user", "content": req.message})

    from app.core.system_tools import get_tool_definitions, execute_tool_call
    tools = list(get_tool_definitions())
    # 合并 MCP 工具
    try:
        mcp_engine = request.app.state.mcp_client
        mcp_tools = mcp_engine.get_openai_tool_definitions()
        tools.extend(mcp_tools)
    except Exception:
        pass

    async def event_stream():
        nonlocal resolved_key
        current_messages = list(messages)
        tool_rounds = 0
        max_rounds = 10

        all_providers = engine.get_all_providers()
        provider_cfg = all_providers.get(req.provider, {})
        base_url = provider_cfg.get("base_url", "")
        if not resolved_key:
            resolved_key = provider_cfg.get("api_key", "")

        if not base_url:
            yield f"data: {json.dumps({'error': f'Unknown provider: {req.provider}'})}\n\n"
            return

        headers = {"Content-Type": "application/json"}
        if resolved_key:
            headers["Authorization"] = f"Bearer {resolved_key}"

        async with httpx.AsyncClient(timeout=120.0) as client:
            for round_idx in range(max_rounds + 1):
                payload = {
                    "model": req.model,
                    "messages": current_messages,
                    "stream": False,
                    "temperature": req.temperature,
                    "max_tokens": req.max_tokens,
                }
                if tools:
                    payload["tools"] = tools

                try:
                    resp = await client.post(
                        f"{base_url}/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                    if resp.status_code != 200:
                        yield f"data: {json.dumps({'error': f'HTTP {resp.status_code}'})}\n\n"
                        return

                    data = resp.json()
                    choice = data["choices"][0]
                    msg = choice["message"]
                    content = msg.get("content", "") or ""
                    tool_calls = msg.get("tool_calls")

                    # Add assistant message to history
                    assistant_msg = {"role": "assistant", "content": content}
                    if tool_calls:
                        assistant_msg["tool_calls"] = tool_calls
                    current_messages.append(assistant_msg)

                    # If no tool calls, stream the final content
                    if not tool_calls:
                        if content:
                            yield f"data: {json.dumps({'content': content})}\n\n"
                        # Save assistant message
                        if req.conversation_id and content:
                            engine.add_message(req.conversation_id, "assistant", content)
                            try:
                                mem = request.app.state.memory_system
                                mem.extract_from_message("assistant", content, req.conversation_id)
                            except Exception:
                                pass
                        yield f"data: {json.dumps({'done': True, 'tool_rounds': tool_rounds})}\n\n"
                        return

                    # Execute tool calls
                    tool_rounds += len(tool_calls)
                    yield f"data: {json.dumps({'tool_status': f'正在执行 {len(tool_calls)} 个操作...'})}\n\n"

                    for tc in tool_calls:
                        func_name = tc["function"]["name"]
                        try:
                            func_args = json.loads(tc["function"]["arguments"])
                        except json.JSONDecodeError:
                            func_args = {}

                        # Notify which tool is being called
                        arg_summary = json.dumps(func_args, ensure_ascii=False)[:100]
                        yield f"data: {json.dumps({'tool_call': func_name, 'args': arg_summary})}\n\n"

                        # MCP 工具走 MCP 引擎，其他走系统工具
                        if func_name.startswith("mcp__"):
                            mcp_engine = request.app.state.mcp_client
                            result = await mcp_engine.execute_mcp_tool(func_name, func_args)
                        else:
                            result = await execute_tool_call(func_name, func_args)

                        current_messages.append({
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": json.dumps(result, ensure_ascii=False),
                        })

                except Exception as e:
                    yield f"data: {json.dumps({'error': str(e)})}\n\n"
                    return

        yield f"data: {json.dumps({'error': 'Max tool rounds reached'})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/completions/stream")
async def chat_completion_stream(req: ChatRequest, request: Request):
    """Streaming chat completion via SSE."""
    engine = request.app.state.chat_engine
    # Auto-resolve API key
    resolved_key = _resolve_api_key(req.provider, req.api_key, request)
    messages = []
    if req.conversation_id:
        existing = engine.get_messages(req.conversation_id)
        for m in existing:
            messages.append({"role": m["role"], "content": m["content"]})
        # Save user message immediately (preserved even on stream failure)
        engine.add_message(req.conversation_id, "user", req.message)
    messages.append({"role": "user", "content": req.message})

    async def event_stream():
        full_content = ""
        local_engine = getattr(request.app.state, 'local_llm', None)
        async for chunk in engine.chat_completion(
            messages=messages,
            model=req.model,
            provider=req.provider,
            api_key=resolved_key,
            stream=True,
            temperature=req.temperature,
            max_tokens=req.max_tokens,
            local_llm_engine=local_engine,
        ):
            data = json.loads(chunk)
            if "content" in data:
                full_content += data["content"]
                yield f"data: {json.dumps({'content': data['content']})}\n\n"
            elif "error" in data:
                yield f"data: {json.dumps({'error': data['error']})}\n\n"
            elif "done" in data:
                # Save assistant message after completion
                if req.conversation_id and full_content:
                    engine.add_message(req.conversation_id, "assistant", full_content)
                    # Auto-extract memories from assistant reply
                    try:
                        mem = request.app.state.memory_system
                        mem.extract_from_message("assistant", full_content, req.conversation_id)
                    except Exception:
                        pass
                yield f"data: {json.dumps({'done': True})}\n\n"

        await asyncio.sleep(0.1)  # Ensure flush

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/upload-image")
async def upload_image(request: Request):
    """上传图片，返回 base64 编码"""
    body = await request.json()
    file_path = body.get("path", "")
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(400, "File not found")
    import base64
    with open(file_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return {"base64": b64, "filename": os.path.basename(file_path)}


@router.get("/providers")
async def list_providers(request: Request):
    engine = request.app.state.chat_engine
    return engine.get_all_providers()


@router.get("/ollama-models")
async def list_ollama_models(request: Request):
    engine = request.app.state.chat_engine
    models = await engine.get_ollama_models()
    return {"models": models}


# ========== Custom Provider Management ==========

class CustomProviderRequest(BaseModel):
    name: str
    base_url: str
    api_key: str = ""
    models: list = None


@router.get("/custom-providers")
async def list_custom_providers(request: Request):
    engine = request.app.state.chat_engine
    return engine.get_custom_providers()


@router.post("/custom-providers")
async def add_custom_provider(req: CustomProviderRequest, request: Request):
    engine = request.app.state.chat_engine
    result = engine.add_custom_provider(req.name, req.base_url, req.api_key, req.models)
    return result


@router.delete("/custom-providers/{name}")
async def delete_custom_provider(name: str, request: Request):
    engine = request.app.state.chat_engine
    if not engine.delete_custom_provider(name):
        raise HTTPException(404, f"Custom provider '{name}' not found")
    return {"ok": True}


# ========== Export / Import ==========

@router.get("/export/{conv_id}")
async def export_conversation(conv_id: int, request: Request):
    """导出单个对话为 JSON"""
    engine = request.app.state.chat_engine
    conv = engine.get_conversation(conv_id)
    if not conv:
        raise HTTPException(404, "Conversation not found")
    messages = engine.get_messages(conv_id)
    return {
        "version": "1.0",
        "type": "conversation",
        "conversation": {
            "title": conv["title"],
            "model": conv.get("model", ""),
            "system_prompt": conv.get("system_prompt", ""),
            "created_at": conv.get("created_at", 0),
            "updated_at": conv.get("updated_at", 0),
        },
        "messages": [
            {
                "role": m["role"],
                "content": m["content"],
                "tokens": m.get("tokens", 0),
                "created_at": m.get("created_at", 0),
            }
            for m in messages
        ],
        "message_count": len(messages),
    }


@router.get("/export-all")
async def export_all_conversations(request: Request):
    """导出所有对话为 JSON"""
    engine = request.app.state.chat_engine
    convs = engine.list_conversations(limit=9999)
    result = {
        "version": "1.0",
        "type": "conversation_collection",
        "exported_at": __import__("time").time(),
        "conversations": [],
    }
    for conv in convs:
        messages = engine.get_messages(conv["id"])
        result["conversations"].append({
            "id": conv["id"],
            "title": conv["title"],
            "model": conv.get("model", ""),
            "system_prompt": conv.get("system_prompt", ""),
            "created_at": conv.get("created_at", 0),
            "updated_at": conv.get("updated_at", 0),
            "messages": [
                {
                    "role": m["role"],
                    "content": m["content"],
                    "tokens": m.get("tokens", 0),
                    "created_at": m.get("created_at", 0),
                }
                for m in messages
            ],
        })
    return result


class ImportRequest(BaseModel):
    data: dict


@router.post("/import")
async def import_conversation(req: ImportRequest, request: Request):
    """导入对话 JSON"""
    engine = request.app.state.chat_engine
    data = req.data
    if data.get("type") == "conversation_collection":
        imported = []
        for conv_data in data.get("conversations", []):
            result = _import_single(engine, conv_data)
            imported.append(result)
        return {"imported": len(imported), "results": imported}
    elif data.get("type") == "conversation":
        conv_data = data.get("conversation", {})
        result = _import_single(engine, conv_data, data.get("messages", []))
        return {"imported": 1, "results": [result]}
    else:
        # 直接传入对话对象
        result = _import_single(engine, data, data.get("messages", []))
        return {"imported": 1, "results": [result]}


def _import_single(engine, conv_data, messages=None):
    """导入单个对话"""
    title = conv_data.get("title", "导入的对话")
    model = conv_data.get("model", "")
    system_prompt = conv_data.get("system_prompt", "")
    conv = engine.create_conversation(title, model, system_prompt)
    msg_list = messages or conv_data.get("messages", [])
    msg_count = 0
    for m in msg_list:
        engine.add_message(
            conv["id"],
            m.get("role", "user"),
            m.get("content", ""),
            m.get("tokens", 0),
        )
        msg_count += 1
    return {"id": conv["id"], "title": title, "messages_imported": msg_count}
