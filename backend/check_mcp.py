"""查看现有 MCP 服务器配置"""
import json

with open("G:\\.openclaw\\openclaw.json", "r", encoding="utf-8") as f:
    cfg = json.load(f)

mcp = cfg.get("plugins", {}).get("entries", {}).get("mcpServers", {})
print(f"MCP 服务器数: {len(mcp)}")
for name, srv in list(mcp.items())[:15]:
    url = srv.get("url", srv.get("command", "?"))
    print(f"  {name}: {url}")
