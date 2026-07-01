"""快速测试：非浏览器部分"""
import urllib.request, json

BASE = "http://localhost:8456"

def test(name, fn):
    try:
        r = fn()
        if isinstance(r, dict) and r.get("error"):
            print(f"❌ {name}: {r['error']}")
        else:
            print(f"✅ {name}")
    except Exception as e:
        print(f"❌ {name}: {e}")

def get(path):
    return json.loads(urllib.request.urlopen(f"{BASE}{path}", timeout=8).read())

def post(path, data=None):
    req = urllib.request.Request(f"{BASE}{path}",
        data=json.dumps(data or {}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=10).read())

print("=== 基础 ===")
test("健康", lambda: get("/api/health"))
test("版本", lambda: get("/api/version"))

print("\n=== 系统工具 ===")
test("系统信息", lambda: get("/api/system/info"))
test("工具列表", lambda: get("/api/system/tools"))
test("执行命令", lambda: post("/api/system/exec", {"command": "echo Hello Lynx"}))
test("系统截图", lambda: post("/api/system/screenshot", {}))

print("\n=== 桌面工具 ===")
test("桌面工具列表", lambda: get("/api/desktop/tools"))
test("桌面截图", lambda: post("/api/desktop/screenshot", {}))
test("窗口列表", lambda: get("/api/desktop/windows"))

print("\n=== 聊天 ===")
test("对话列表", lambda: get("/api/chat/conversations"))
test("提供者列表", lambda: get("/api/chat/providers"))

print("\n=== MCP ===")
test("MCP 服务器", lambda: get("/api/mcp/servers"))
test("MCP 状态", lambda: get("/api/mcp/status"))
test("MCP 工具", lambda: get("/api/mcp/tool-definitions"))

print("\n=== 子代理 ===")
test("子代理列表", lambda: get("/api/subagents/agents"))

print("\n=== 本地模型 ===")
test("推荐模型", lambda: get("/api/local-llm/recommended-models"))
test("服务器可用", lambda: get("/api/local-llm/server-available"))

print("\n=== 语音 ===")
test("TTS 声音", lambda: get("/api/tts/voices"))
test("ASR 状态", lambda: get("/api/asr/status"))

print("\n=== 知识库 ===")
test("知识库统计", lambda: get("/api/knowledge/stats"))
test("知识库搜索", lambda: post("/api/knowledge/search", {"query": "AI", "limit": 2}))

print("\n=== 记忆 ===")
test("记忆统计", lambda: get("/api/memory/stats"))

print("\n=== 进化 ===")
test("进化统计", lambda: get("/api/evolution/stats"))

print("\n=== 设置 ===")
test("设置列表", lambda: get("/api/settings"))

print("\n=== 仪表板 ===")
test("仪表板", lambda: get("/api/dashboard"))
