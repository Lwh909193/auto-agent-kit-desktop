"""Chat API routes"""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import json
import asyncio
import httpx

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    conversation_id: Optional[int] = None
    message: str
    model: str = "deepseek-chat"
    provider: str = "deepseek"
    api_key: str = ""
    temperature: float = 0.7
    max_tokens: int = 4096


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
    api_key = body.get("api_key", "")

    # Build messages
    existing = engine.get_messages(conv_id)
    messages = [{"role": m["role"], "content": m["content"]} for m in existing]
    messages.append({"role": "user", "content": content})

    import httpx
    provider_config = engine.PROVIDERS.get(provider, {})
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
    messages = []
    if req.conversation_id:
        existing = engine.get_messages(req.conversation_id)
        for m in existing:
            messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": req.message})

    import httpx
    provider_config = engine.PROVIDERS.get(req.provider, {})
    base_url = provider_config.get("base_url", "")
    if not base_url:
        raise HTTPException(400, f"Unknown provider: {req.provider}")

    headers = {"Content-Type": "application/json"}
    if req.api_key:
        headers["Authorization"] = f"Bearer {req.api_key}"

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

            return {"content": content, "model": req.model}
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/completions/stream")
async def chat_completion_stream(req: ChatRequest, request: Request):
    """Streaming chat completion via SSE."""
    engine = request.app.state.chat_engine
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
        async for chunk in engine.chat_completion(
            messages=messages,
            model=req.model,
            provider=req.provider,
            api_key=req.api_key,
            stream=True,
            temperature=req.temperature,
            max_tokens=req.max_tokens,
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


@router.get("/providers")
async def list_providers():
    from ..core.chat_engine import ChatEngine
    return ChatEngine.PROVIDERS


@router.get("/ollama-models")
async def list_ollama_models(request: Request):
    engine = request.app.state.chat_engine
    models = await engine.get_ollama_models()
    return {"models": models}
