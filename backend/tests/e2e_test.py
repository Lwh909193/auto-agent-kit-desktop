"""端到端实测：浏览器 + 桌面 + 聊天全链路"""
import urllib.request, json, base64, time

BASE = "http://localhost:8456"
PASS = 0
FAIL = 0

def test(name, fn):
    global PASS, FAIL
    try:
        result = fn()
        if result.get("error"):
            print(f"❌ {name}: {result['error']}")
            FAIL += 1
        else:
            print(f"✅ {name}")
            PASS += 1
        return result
    except Exception as e:
        print(f"❌ {name}: {e}")
        FAIL += 1
        return {"error": str(e)}

def api_post(path, data):
    req = urllib.request.Request(f"{BASE}{path}",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
        method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=15).read())

def api_get(path):
    return json.loads(urllib.request.urlopen(f"{BASE}{path}", timeout=10).read())

print("=" * 50)
print("🦞 灵犀端到端实测")
print("=" * 50)

# ===== 1. 健康检查 =====
print("\n--- 1. 基础健康 ---")
test("后端健康", lambda: api_get("/api/health"))

# ===== 2. 浏览器自动化 =====
print("\n--- 2. 浏览器自动化 ---")
test("浏览器导航百度", lambda: api_post("/api/browser/navigate", {"url": "https://www.baidu.com"}))
time.sleep(1)
test("浏览器截图", lambda: api_post("/api/browser/screenshot", {}))
test("浏览器获取标题", lambda: api_post("/api/browser/evaluate", {"script": "document.title"}))
test("浏览器获取页面文本", lambda: api_post("/api/browser/get_text", {}))
test("浏览器状态", lambda: api_get("/api/browser/status"))

# ===== 3. 桌面自动化 =====
print("\n--- 3. 桌面自动化 ---")
test("桌面工具列表", lambda: api_get("/api/desktop/tools"))
test("系统信息", lambda: api_post("/api/desktop/system_info", {}))
test("截图", lambda: api_post("/api/desktop/screenshot", {}))
test("窗口列表", lambda: api_post("/api/desktop/window_list", {}))

# ===== 4. 聊天 API =====
print("\n--- 4. 聊天 ---")
test("获取对话列表", lambda: api_get("/api/chat/conversations"))
test("获取提供者列表", lambda: api_get("/api/chat/providers"))

# ===== 5. MCP =====
print("\n--- 5. MCP ---")
test("MCP 服务器列表", lambda: api_get("/api/mcp/servers"))

# ===== 6. 子代理 =====
print("\n--- 6. 子代理 ---")
test("子代理列表", lambda: api_get("/api/sub-agents/list"))

# ===== 7. 本地模型 =====
print("\n--- 7. 本地模型 ---")
test("Ollama 模型列表", lambda: api_get("/api/ollama/models"))

# ===== 8. 语音 =====
print("\n--- 8. 语音 ---")
test("TTS 声音列表", lambda: api_get("/api/tts/voices"))

# ===== 9. 系统工具 =====
print("\n--- 9. 系统工具 ---")
test("执行命令", lambda: api_post("/api/desktop/execute", {"command": "echo Hello Lynx"}))

# ===== 汇总 =====
print("\n" + "=" * 50)
print(f"📊 结果: ✅ {PASS} 通过 | ❌ {FAIL} 失败 | 总计 {PASS+FAIL}")
print("=" * 50)
