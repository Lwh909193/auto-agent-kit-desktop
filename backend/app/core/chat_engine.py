"""Chat Engine — Multi-model chat with streaming support"""
import json
import time
import httpx
from typing import AsyncGenerator, Optional, List, Dict, Any


class ChatEngine:
    """Unified chat engine supporting multiple providers."""

    BUILTIN_PROVIDERS = {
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
        "local": {
            "base_url": "",  # 本地推理，不走 HTTP
            "models": [],     # 由 LocalLLMEngine 管理
            "local": True,
        },
    }

    def __init__(self, db_conn):
        self.db = db_conn
        self._custom_providers = {}  # loaded lazily

    def get_all_providers(self) -> dict:
        """Get built-in + custom providers merged."""
        providers = dict(self.BUILTIN_PROVIDERS)
        providers.update(self._load_custom_providers())
        return providers

    def _load_custom_providers(self) -> dict:
        """Load custom providers from settings."""
        cursor = self.db.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", ("custom_providers",))
        row = cursor.fetchone()
        if row and row["value"]:
            try:
                return json.loads(row["value"])
            except (json.JSONDecodeError, TypeError):
                pass
        return {}

    def _save_custom_providers(self, providers: dict):
        """Save custom providers to settings."""
        import time
        cursor = self.db.cursor()
        cursor.execute(
            "INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
            ("custom_providers", json.dumps(providers), time.time()),
        )
        self.db.commit()

    def add_custom_provider(self, name: str, base_url: str, api_key: str = "", models: list = None):
        """Add or update a custom provider."""
        providers = self._load_custom_providers()
        providers[name] = {
            "base_url": base_url.rstrip("/"),
            "api_key": api_key,
            "models": models or ["default"],
            "custom": True,
        }
        self._save_custom_providers(providers)
        return providers[name]

    def delete_custom_provider(self, name: str) -> bool:
        """Delete a custom provider."""
        providers = self._load_custom_providers()
        if name not in providers:
            return False
        del providers[name]
        self._save_custom_providers(providers)
        return True

    def get_custom_providers(self) -> dict:
        """Get only custom providers."""
        return self._load_custom_providers()

    async def chat_with_tools(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict]] = None,
        model: str = "deepseek-chat",
        provider: str = "deepseek",
        api_key: str = "",
        temperature: float = 0.7,
        max_tokens: int = 4096,
        max_tool_rounds: int = 10,
    ) -> Dict[str, Any]:
        """Chat with function calling support.
        Handles the full tool-calling loop: send → execute → repeat → return final text.
        """
        all_providers = self.get_all_providers()
        provider_cfg = all_providers.get(provider, {})
        base_url = provider_cfg.get("base_url", "")
        if not api_key:
            api_key = provider_cfg.get("api_key", "")
        if not base_url:
            return {"error": f"Unknown provider: {provider}"}

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        current_messages = list(messages)
        tool_calls_made = 0

        async with httpx.AsyncClient(timeout=120.0) as client:
            for round_idx in range(max_tool_rounds + 1):
                payload = {
                    "model": model,
                    "messages": current_messages,
                    "stream": False,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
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
                        return {"error": f"HTTP {resp.status_code}: {resp.text[:500]}"}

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

                    # If no tool calls, we're done
                    if not tool_calls:
                        return {
                            "content": content,
                            "tool_calls_made": tool_calls_made,
                            "rounds": round_idx + 1,
                        }

                    # Execute tool calls
                    tool_calls_made += len(tool_calls)
                    for tc in tool_calls:
                        func_name = tc["function"]["name"]
                        try:
                            func_args = json.loads(tc["function"]["arguments"])
                        except json.JSONDecodeError:
                            func_args = {}

                        # Import and execute
                        from app.core.system_tools import execute_tool_call
                        result = await execute_tool_call(func_name, func_args)

                        current_messages.append({
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": json.dumps(result, ensure_ascii=False),
                        })

                except Exception as e:
                    return {"error": str(e)}

        return {"error": "Max tool rounds reached without final response"}

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: str = "deepseek-chat",
        provider: str = "deepseek",
        api_key: str = "",
        stream: bool = True,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        local_llm_engine=None,
    ) -> AsyncGenerator[str, None]:
        """Stream chat completion from any provider (including local)."""
        all_providers = self.get_all_providers()
        provider_cfg = all_providers.get(provider, {})

        # 本地推理：走 llama-server 子进程 HTTP API
        if provider == "local" and local_llm_engine:
            if not local_llm_engine.is_running():
                yield json.dumps({"error": "本地模型未加载，请先在「本地模型」面板加载模型"})
                return
            result = local_llm_engine.chat_completion(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            if "error" in result:
                yield json.dumps({"error": result["error"]})
            else:
                yield json.dumps({"content": result["content"]})
                yield json.dumps({"done": True})
            return

        base_url = provider_cfg.get("base_url", "")
        # For custom providers, api_key may be stored in provider config
        if not api_key:
            api_key = provider_cfg.get("api_key", "")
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

    def search_messages(self, query: str, limit: int = 20, offset: int = 0) -> dict:
        """搜索消息内容（LIKE 模糊匹配 + 关联对话标题）"""
        cursor = self.db.cursor()
        like = f"%{query}%"
        cursor.execute("""
            SELECT m.id, m.conversation_id, m.role, m.content, m.created_at,
                   c.title as conversation_title
            FROM messages m
            JOIN conversations c ON m.conversation_id = c.id
            WHERE m.content LIKE ?
            ORDER BY m.created_at DESC
            LIMIT ? OFFSET ?
        """, (like, limit, offset))
        results = [dict(r) for r in cursor.fetchall()]
        # 截断内容预览
        for r in results:
            if len(r['content']) > 200:
                r['content'] = r['content'][:200] + '...'
        cursor.execute("""
            SELECT COUNT(*) as cnt FROM messages WHERE content LIKE ?
        """, (like,))
        total = cursor.fetchone()['cnt']
        return {"results": results, "total": total, "query": query}

    def update_conversation_title(self, conv_id: int, title: str) -> bool:
        cursor = self.db.cursor()
        cursor.execute("UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                       (title, time.time(), conv_id))
        self.db.commit()
        return cursor.rowcount > 0
