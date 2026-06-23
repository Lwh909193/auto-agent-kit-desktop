"""Chat Engine — Multi-model chat with streaming support"""
import json
import time
import httpx
from typing import AsyncGenerator, Optional, List, Dict, Any


class ChatEngine:
    """Unified chat engine supporting multiple providers."""

    PROVIDERS = {
        "openai": {
            "base_url": "https://api.openai.com/v1",
            "models": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
        },
        "deepseek": {
            "base_url": "https://api.deepseek.com/v1",
            "models": ["deepseek-chat", "deepseek-reasoner"],
        },
        "siliconflow": {
            "base_url": "https://api.siliconflow.cn/v1",
            "models": ["deepseek-ai/DeepSeek-V3", "Qwen/Qwen2.5-72B-Instruct"],
        },
        "ollama": {
            "base_url": "http://127.0.0.1:11434/v1",
            "models": [],  # Auto-detected
        },
    }

    def __init__(self, db_conn):
        self.db = db_conn

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: str = "deepseek-chat",
        provider: str = "deepseek",
        api_key: str = "",
        stream: bool = True,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncGenerator[str, None]:
        """Stream chat completion from any provider."""
        base_url = self.PROVIDERS.get(provider, {}).get("base_url", "")
        if not base_url:
            yield json.dumps({"error": f"Unknown provider: {provider}"})
            return

        headers = {
            "Content-Type": "application/json",
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload = {
            "model": model,
            "messages": messages,
            "stream": stream,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                async with client.stream(
                    "POST",
                    f"{base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                ) as resp:
                    if resp.status_code != 200:
                        error_text = await resp.aread()
                        yield json.dumps({"error": f"HTTP {resp.status_code}: {error_text.decode()}"})
                        return

                    full_content = ""
                    async for line in resp.aiter_lines():
                        if line.startswith("data: "):
                            data_str = line[6:]
                            if data_str.strip() == "[DONE]":
                                break
                            try:
                                data = json.loads(data_str)
                                delta = data.get("choices", [{}])[0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    full_content += content
                                    yield json.dumps({"content": content})
                            except json.JSONDecodeError:
                                continue

                    # Save to database if conversation_id provided
                    yield json.dumps({"done": True})

        except Exception as e:
            yield json.dumps({"error": str(e)})

    async def get_ollama_models(self) -> List[str]:
        """Auto-detect Ollama models."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get("http://127.0.0.1:11434/api/tags")
                if resp.status_code == 200:
                    data = resp.json()
                    return [m["name"] for m in data.get("models", [])]
        except Exception:
            pass
        return []

    # ========== Conversation CRUD ==========

    def create_conversation(self, title: str = "新对话", model: str = "", system_prompt: str = "") -> dict:
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "INSERT INTO conversations (title, model, system_prompt, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (title, model, system_prompt, t, t),
        )
        self.db.commit()
        return {"id": cursor.lastrowid, "title": title, "model": model}

    def list_conversations(self, limit: int = 50, offset: int = 0) -> list:
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM conversations ORDER BY updated_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return [dict(r) for r in cursor.fetchall()]

    def get_conversation(self, conv_id: int) -> Optional[dict]:
        cursor = self.db.cursor()
        cursor.execute("SELECT * FROM conversations WHERE id = ?", (conv_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def delete_conversation(self, conv_id: int) -> bool:
        cursor = self.db.cursor()
        cursor.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        self.db.commit()
        return cursor.rowcount > 0

    def add_message(self, conv_id: int, role: str, content: str, tokens: int = 0) -> dict:
        cursor = self.db.cursor()
        t = time.time()
        cursor.execute(
            "INSERT INTO messages (conversation_id, role, content, tokens, created_at) VALUES (?, ?, ?, ?, ?)",
            (conv_id, role, content, tokens, t),
        )
        # Update conversation timestamp
        cursor.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (t, conv_id))
        self.db.commit()
        return {"id": cursor.lastrowid, "role": role, "content": content[:100]}

    def get_messages(self, conv_id: int) -> list:
        cursor = self.db.cursor()
        cursor.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conv_id,),
        )
        return [dict(r) for r in cursor.fetchall()]

    def update_conversation_title(self, conv_id: int, title: str) -> bool:
        cursor = self.db.cursor()
        cursor.execute("UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                       (title, time.time(), conv_id))
        self.db.commit()
        return cursor.rowcount > 0
