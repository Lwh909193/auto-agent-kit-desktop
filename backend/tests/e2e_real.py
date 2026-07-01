"""端到端实测 - 灵犀桌面自动化 Agent"""
import urllib.request
import json

BASE = "http://127.0.0.1:8456"

def api(method, path, data=None):
    url = f"{BASE}{path}"
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Content-Type", "application/json")
    try:
        r = urllib.request.urlopen(req, timeout=10)
        return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}: {e.read().decode()[:200]}"}
    except Exception as e:
        return {"error": str(e)}

print("=" * 60)
print("灵犀桌面自动化 Agent - 端到端实测")
print("=" * 60)

tests = []

# 1. 健康检查
r = api("GET", "/api/health")
ok = r.get("status") == "ok"
tests.append(("健康检查", ok, r))

# 2. 系统信息
r = api("GET", "/api/system/info")
ok = "os" in r
tests.append(("系统信息", ok, r))

# 3. 桌面工具列表
r = api("GET", "/api/desktop/tools")
ok = isinstance(r, dict) and "tools" in r and r["total"] == 11
tests.append(("桌面工具列表(11个)", ok, r))

# 4. 窗口列表
r = api("GET", "/api/desktop/windows")
ok = isinstance(r, dict) and "windows" in r
tests.append(("窗口列表", ok, r))

# 5. 鼠标移动
r = api("POST", "/api/desktop/mouse/move", {"x": 500, "y": 500, "duration": 0.1})
ok = isinstance(r, dict) and "ok" in r
tests.append(("鼠标移动", ok, r))

# 6. 剪贴板
r = api("GET", "/api/system/clipboard")
ok = "content" in r
tests.append(("剪贴板", ok, r))

# 7. 进程列表
r = api("GET", "/api/system/processes?limit=3")
ok = isinstance(r, dict) and "processes" in r
tests.append(("进程列表", ok, r))

# 8. 综合统计
r = api("GET", "/api/stats")
ok = isinstance(r, dict) and "memory" in r
tests.append(("综合统计", ok, r))

# 9. 知识库统计
r = api("GET", "/api/knowledge/stats")
ok = isinstance(r, dict) and "docs" in r
tests.append(("知识库统计", ok, r))

# 10. 聊天
r = api("POST", "/api/chat/send", {"message": "你好", "stream": False})
ok = isinstance(r, dict) and ("response" in r or "reply" in r)
tests.append(("聊天", ok, r))

# 11. 记忆搜索
r = api("GET", "/api/memory/search?q=test")
ok = isinstance(r, dict)
tests.append(("记忆搜索", ok, r))

# 12. 仪表板
r = api("GET", "/api/dashboard/")
ok = isinstance(r, dict) and "tasks_today" in r
tests.append(("仪表板", ok, r))

# 13. 技能列表
r = api("GET", "/api/skills/")
ok = isinstance(r, list) and len(r) > 0
tests.append(("技能列表", ok, r))

# 14. MCP服务器
r = api("GET", "/api/mcp/servers")
ok = isinstance(r, list)
tests.append(("MCP服务器", ok, r))

# 15. 本地LLM状态
r = api("GET", "/api/local-llm/status")
ok = isinstance(r, dict) and "running" in r
tests.append(("本地LLM状态", ok, r))

# 16. 环境变量
r = api("GET", "/api/system/env")
ok = isinstance(r, dict) and len(r) > 0
tests.append(("环境变量", ok, r))

# 17. 版本
r = api("GET", "/api/version")
ok = "version" in r
tests.append(("版本", ok, r))

# 18. 系统工具列表
r = api("GET", "/api/system/tools")
ok = isinstance(r, dict) and "tools" in r
tests.append(("系统工具列表", ok, r))

# 19. 截图
r = api("POST", "/api/desktop/screenshot", {"x": 0, "y": 0, "width": 0, "height": 0})
ok = isinstance(r, dict) and ("ok" in r or "image" in r or "path" in r)
tests.append(("截图", ok, r))

# 20. OCR
r = api("POST", "/api/desktop/ocr", {"x": 0, "y": 0, "width": 0, "height": 0})
ok = isinstance(r, dict)
tests.append(("OCR", ok, r))

print()
print("-" * 60)
print("测试结果汇总")
print("-" * 60)
passed = sum(1 for _, ok, _ in tests if ok)
failed = sum(1 for _, ok, _ in tests if not ok)
for name, ok, r in tests:
    icon = "✅" if ok else "❌"
    detail = str(r)[:80] if not ok else ""
    print(f"  {icon} {name:20s} {detail}")
print()
print(f"总计: {passed}/{len(tests)} 通过, {failed} 失败")
