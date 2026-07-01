"""MCP 管理 API — 灵犀 MCP 服务器连接管理"""
import json
import logging
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/mcp", tags=["mcp"])


class AddServerRequest(BaseModel):
    name: str
    transport: str = "stdio"  # sse | stdio
    url: Optional[str] = None
    command: Optional[str] = None
    args: List[str] = []
    env: Dict[str, str] = {}


class CallToolRequest(BaseModel):
    server: str
    tool: str
    arguments: Dict[str, Any] = {}


@router.get("/servers")
async def list_servers(request: Request):
    """列出所有 MCP 服务器"""
    servers = await request.app.state.mcp_client.list_servers()
    return servers  # 直接返回数组


@router.get("/status")
async def get_status(request: Request):
    """获取 MCP 服务器连接状态"""
    servers = await request.app.state.mcp_client.list_servers()
    status_list = []
    for s in servers:
        status_list.append({
            "name": s["name"],
            "transport": s["transport"],
            "connected": s["status"] == "connected",
            "tool_count": s["tools_count"],
            "error": s.get("error"),
        })
    return {"servers": status_list}


@router.get("/tools")
async def list_tools(request: Request):
    """列出所有 MCP 工具"""
    tools = await request.app.state.mcp_client.list_all_tools()
    return {"tools": tools}


@router.post("/servers")
async def add_server(req: AddServerRequest, request: Request):
    """添加并连接 MCP 服务器"""
    try:
        server = await request.app.state.mcp_client.client.add_server(
            name=req.name,
            transport=req.transport,
            url=req.url,
            command=req.command,
            args=req.args,
            env=req.env,
        )
        return {
            "name": server.name,
            "status": server.status,
            "tools_count": len(server.tools),
            "error": server.error,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/servers/{name}")
async def remove_server(name: str, request: Request):
    """移除 MCP 服务器"""
    success = await request.app.state.mcp_client.client.remove_server(name)
    if not success:
        raise HTTPException(status_code=404, detail=f"服务器 '{name}' 不存在")
    return {"success": True}


@router.post("/servers/{name}/connect")
async def connect_server(name: str, request: Request):
    """连接已存在的 MCP 服务器（重新连接）"""
    try:
        # 从已有配置重新连接
        servers = await request.app.state.mcp_client.client.list_servers()
        existing = next((s for s in servers if s["name"] == name), None)
        if not existing:
            raise HTTPException(status_code=404, detail=f"服务器 '{name}' 不存在")

        server = await request.app.state.mcp_client.client.add_server(
            name=existing["name"],
            transport=existing["transport"],
            url=existing.get("url"),
            command=existing.get("command"),
            args=existing.get("args", []),
            env=existing.get("env", {}),
        )
        return {
            "name": server.name,
            "status": server.status,
            "tools_count": len(server.tools),
            "error": server.error,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/connect-all")
async def connect_all(request: Request):
    """连接所有已启用的 MCP 服务器"""
    count = await request.app.state.mcp_client.connect_all_enabled()
    return {"connected": count}


@router.post("/call")
async def call_tool(req: CallToolRequest, request: Request):
    """调用 MCP 工具"""
    try:
        result = await request.app.state.mcp_client.call_tool(req.server, req.tool, req.arguments)
        return {"result": result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/tool-definitions")
async def get_tool_definitions(request: Request):
    """获取 OpenAI function calling 格式的工具定义"""
    definitions = request.app.state.mcp_client.get_tool_definitions()
    return {"definitions": definitions, "count": len(definitions)}
