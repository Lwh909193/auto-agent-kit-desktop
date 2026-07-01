"""MCP 客户端 — 灵犀 MCP 协议集成

支持 SSE（服务器推送事件）和 stdio 两种传输方式。
实现 MCP 协议核心方法：initialize、tools/list、tools/call
"""
import json
import asyncio
import aiohttp
import subprocess
import time
import re
import os
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field


@dataclass
class MCPServer:
    """MCP 服务器连接"""
    name: str
    transport: str  # "sse" | "stdio"
    url: Optional[str] = None  # SSE URL
    command: Optional[str] = None  # stdio 命令
    args: List[str] = field(default_factory=list)
    env: Dict[str, str] = field(default_factory=dict)
    status: str = "disconnected"  # disconnected | connected | error
    tools: List[Dict] = field(default_factory=list)
    error: Optional[str] = None
    connected_at: Optional[float] = None
    _session: Optional[aiohttp.ClientSession] = None
    _message_url: Optional[str] = None
    _process: Optional[subprocess.Popen] = None
    _request_id: int = 0
    _reader_task: Optional[asyncio.Task] = None
    _response_queue: Optional[asyncio.Queue] = None


class MCPClient:
    """MCP 客户端管理器"""

    def __init__(self):
        self._servers: Dict[str, MCPServer] = {}
        self._lock = asyncio.Lock()

    async def add_server(self, name: str, transport: str = "sse",
                         url: Optional[str] = None,
                         command: Optional[str] = None,
                         args: Optional[List[str]] = None,
                         env: Optional[Dict[str, str]] = None) -> MCPServer:
        """添加并连接 MCP 服务器"""
        async with self._lock:
            # 如果已存在同名服务器，先断开
            if name in self._servers:
                await self._disconnect(self._servers[name])

            server = MCPServer(
                name=name,
                transport=transport,
                url=url,
                command=command,
                args=args or [],
                env=env or {},
            )
            self._servers[name] = server

        await self._connect(server)
        return server

    async def _disconnect(self, server: MCPServer):
        """断开服务器连接"""
        if server._reader_task:
            server._reader_task.cancel()
            try:
                await server._reader_task
            except asyncio.CancelledError:
                pass
            server._reader_task = None
        if server._session:
            await server._session.close()
            server._session = None
        if server._process:
            try:
                server._process.kill()
                server._process.wait(timeout=3)
            except Exception:
                pass
            server._process = None
        server.status = "disconnected"
        server.tools = []
        server.error = None
        server._response_queue = None

    async def _connect(self, server: MCPServer):
        """连接 MCP 服务器并初始化"""
        try:
            server._response_queue = asyncio.Queue()

            if server.transport == "sse":
                await self._connect_sse(server)
            elif server.transport == "stdio":
                await self._connect_stdio(server)
            else:
                raise ValueError(f"不支持的传输方式: {server.transport}")

            # 初始化
            result = await self._send_request(server, "initialize", {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {
                    "name": "lynx-ai",
                    "version": "0.1.0",
                },
            })

            if result:
                server.status = "connected"
                server.connected_at = time.time()
                # 获取工具列表
                await self._discover_tools(server)
            else:
                server.status = "error"
                server.error = "初始化失败（无响应）"

        except Exception as e:
            server.status = "error"
            server.error = str(e)

    async def _connect_sse(self, server: MCPServer):
        """SSE 传输连接 — 流式读取事件"""
        session = aiohttp.ClientSession()
        server._session = session

        resp = await session.get(server.url, headers={"Accept": "text/event-stream"})
        if resp.status != 200:
            raise ConnectionError(f"SSE 连接失败: HTTP {resp.status}")

        # 读取第一段响应，查找 endpoint 事件
        # SSE 端点返回 event stream，需要逐行解析
        message_url = server.url  # 默认用原 URL
        buffer = ""

        async def _read_sse():
            nonlocal message_url
            try:
                async for line_bytes in resp.content:
                    line = line_bytes.decode("utf-8", errors="replace").strip()
                    if line.startswith("event: endpoint"):
                        continue
                    if line.startswith("data: "):
                        data = line[6:]
                        # 检查是否是 endpoint 事件
                        if data.startswith("http"):
                            message_url = data
                            server._message_url = message_url
            except Exception as e:
                if server.status != "disconnected":
                    server.error = f"SSE 读取错误: {e}"

        server._message_url = message_url
        server._reader_task = asyncio.create_task(_read_sse())

    async def _connect_stdio(self, server: MCPServer):
        """stdio 传输连接 — 异步子进程通信"""
        # 构建环境变量
        env = os.environ.copy()
        if server.env:
            env.update(server.env)

        proc = subprocess.Popen(
            [server.command] + server.args,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        server._process = proc

        # 异步读取 stdout
        async def _read_stdout():
            loop = asyncio.get_event_loop()
            try:
                while True:
                    line = await loop.run_in_executor(None, proc.stdout.readline)
                    if not line:
                        break
                    text = line.decode("utf-8", errors="replace").strip()
                    if text:
                        try:
                            msg = json.loads(text)
                            # 把响应放到队列
                            if server._response_queue:
                                await server._response_queue.put(msg)
                        except json.JSONDecodeError:
                            pass
            except asyncio.CancelledError:
                pass
            except Exception:
                pass

        server._reader_task = asyncio.create_task(_read_stdout())

    async def _send_request(self, server: MCPServer, method: str,
                            params: dict = None) -> Optional[dict]:
        """发送 JSON-RPC 请求"""
        server._request_id += 1
        request_id = server._request_id
        request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params or {},
        }

        if server.transport == "sse" and server._session:
            if not server._message_url:
                raise ConnectionError("SSE 消息端点未就绪")
            async with server._session.post(
                server._message_url,
                json=request,
                headers={"Content-Type": "application/json"},
            ) as resp:
                if resp.status != 200:
                    error_text = await resp.text()
                    raise ConnectionError(f"SSE 请求失败: HTTP {resp.status} - {error_text[:200]}")
                result = await resp.json()
                return result.get("result")

        elif server.transport == "stdio" and server._process:
            proc = server._process
            # 写入请求
            data = (json.dumps(request) + "\n").encode("utf-8")
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, proc.stdin.write, data)
            await loop.run_in_executor(None, proc.stdin.flush)

            # 等待响应（带超时）
            timeout = 30.0
            deadline = time.time() + timeout
            while time.time() < deadline:
                try:
                    msg = await asyncio.wait_for(
                        server._response_queue.get(),
                        timeout=deadline - time.time(),
                    )
                    if msg.get("id") == request_id:
                        if "result" in msg:
                            return msg["result"]
                        elif "error" in msg:
                            raise Exception(f"MCP 错误: {msg['error']}")
                except asyncio.TimeoutError:
                    raise TimeoutError(f"MCP 请求超时 ({timeout}s): {method}")
            return None

        return None

    async def _discover_tools(self, server: MCPServer):
        """发现 MCP 服务器的工具列表"""
        result = await self._send_request(server, "tools/list")
        if result and "tools" in result:
            server.tools = result["tools"]

    async def call_tool(self, server_name: str, tool_name: str,
                        arguments: dict = None) -> Optional[dict]:
        """调用 MCP 工具"""
        server = self._servers.get(server_name)
        if not server:
            raise ValueError(f"服务器 '{server_name}' 不存在")
        if server.status != "connected":
            raise ValueError(f"服务器 '{server_name}' 未连接")

        return await self._send_request(server, "tools/call", {
            "name": tool_name,
            "arguments": arguments or {},
        })

    async def list_servers(self) -> List[Dict]:
        """列出所有 MCP 服务器"""
        result = []
        for server in self._servers.values():
            result.append({
                "name": server.name,
                "transport": server.transport,
                "url": server.url,
                "command": server.command,
                "args": server.args,
                "env": server.env,
                "status": server.status,
                "tools_count": len(server.tools),
                "error": server.error,
                "connected_at": server.connected_at,
            })
        return result

    async def list_all_tools(self) -> List[Dict]:
        """列出所有已连接 MCP 服务器的工具"""
        tools = []
        for server in self._servers.values():
            if server.status == "connected":
                for tool in server.tools:
                    tools.append({
                        "mcp_server": server.name,
                        "name": tool.get("name"),
                        "description": tool.get("description", ""),
                        "inputSchema": tool.get("inputSchema", {}),
                    })
        return tools

    async def remove_server(self, name: str) -> bool:
        """移除 MCP 服务器"""
        server = self._servers.pop(name, None)
        if server:
            await self._disconnect(server)
            return True
        return False

    async def disconnect_all(self):
        """断开所有连接"""
        for name in list(self._servers.keys()):
            await self.remove_server(name)

    def get_tool_definitions(self) -> List[Dict]:
        """生成 OpenAI function calling 格式的工具定义"""
        definitions = []
        for server in self._servers.values():
            if server.status == "connected":
                for tool in server.tools:
                    name = tool.get("name", "")
                    definitions.append({
                        "type": "function",
                        "function": {
                            "name": f"mcp__{server.name}__{name}",
                            "description": f"[MCP {server.name}] {tool.get('description', '')}",
                            "parameters": tool.get("inputSchema", {"type": "object", "properties": {}}),
                        },
                    })
        return definitions


class MCPClientEngine:
    """MCP 客户端引擎（兼容 main.py 导入）

    包装 MCPClient，提供数据库持久化和自动连接功能。
    """

    def __init__(self, db):
        self.db = db
        self.client = MCPClient()

    async def connect_all_enabled(self) -> int:
        """从数据库读取并自动连接所有已启用的 MCP 服务器"""
        try:
            cursor = self.db.cursor()
            cursor.execute("SELECT * FROM mcp_servers WHERE enabled = 1")
            rows = cursor.fetchall()
        except Exception:
            return 0

        connected = 0
        for row in rows:
            try:
                await self.client.add_server(
                    name=row["name"],
                    transport=row.get("transport", "sse"),
                    url=row.get("url"),
                    command=row.get("command"),
                    args=json.loads(row.get("args", "[]")) if row.get("args") else [],
                    env=json.loads(row.get("env", "{}")) if row.get("env") else {},
                )
                connected += 1
            except Exception as e:
                print(f"自动连接 MCP 服务器 '{row['name']}' 失败: {e}")
        return connected

    async def list_servers(self):
        return await self.client.list_servers()

    async def list_all_tools(self):
        return await self.client.list_all_tools()

    async def call_tool(self, server, tool, arguments=None):
        return await self.client.call_tool(server, tool, arguments)

    def get_tool_definitions(self):
        return self.client.get_tool_definitions()

    def get_openai_tool_definitions(self) -> List[Dict]:
        """获取 OpenAI function calling 格式的工具定义（chat.py 调用）"""
        return self.client.get_tool_definitions()

    async def execute_mcp_tool(self, func_name: str, func_args: dict) -> dict:
        """执行 MCP 工具（chat.py 调用）

        工具名格式: mcp__{server}__{tool}
        """
        # 解析 server 和 tool 名
        parts = func_name.split("__", 2)
        if len(parts) != 3 or parts[0] != "mcp":
            raise ValueError(f"无效的 MCP 工具名: {func_name}")
        server_name = parts[1]
        tool_name = parts[2]

        result = await self.client.call_tool(server_name, tool_name, func_args)
        return result or {"error": "工具调用无返回"}


# 全局单例
mcp_client = MCPClient()
