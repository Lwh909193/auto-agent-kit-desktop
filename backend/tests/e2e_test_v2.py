"""端到端实测 v2 — 用正确 API 路径"""
import urllib.request, json, time

BASE = "http://localhost:8456"
PASS = 0
FAIL = 0

def test(name, fn):
    global PASS, FAIL
    try:
        result = fn()
        if isinstance(result, dict) and result.get("error"):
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

def post(path, data=None):
    req = urllib.request.Request(f"{BASE}{path}",
        data=json.dumps(data or {}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=15).read())

def get(path):
    return json.loads(urllib.request.urlopen(f"{BASE}{path}", timeout=10).read())

print("=" * 60)
print("🦞 灵犀端到端实测 v2")
print("=" * 60)

# ===== 1. 基础 =====
print("\n--- 1. 基础健康 ---")
test("健康检查", lambda: get("/api/health"))
test("版本", lambda: get("/api/version"))
test("统计", lambda: get("/api/stats"))

# ===== 2. 浏览器自动化 (20 个端点) =====
print("\n--- 2. 浏览器自动化 ---")
test("启动浏览器", lambda: post("/api/browser/start", {"headless": False}))
time.sleep(1)
test("浏览器状态", lambda: get("/api/browser/status"))
test("导航百度", lambda: post("/api/browser/navigate", {"url": "https://www.baidu.com"}))
time.sleep(2)
test("截图", lambda: post("/api/browser/screenshot", {}))
test("获取标题", lambda: post("/api/browser/evaluate", {"script": "document.title"}))
test("获取文本", lambda: post("/api/browser/get-text", {}))
test("获取 HTML", lambda: post("/api/browser/get-html", {}))
test("获取 URL", lambda: get("/api/browser/url"))
test("工具定义", lambda: get("/api/browser/tool-definitions"))
test("标签页列表", lambda: get("/api/browser/tabs"))
test("新建标签页", lambda: post("/api/browser/new-tab", {"url": "https://www.bing.com"}))
time.sleep(1)
test("切换标签页", lambda: post("/api/browser/switch-tab", {"index": 0}))
test("滚动", lambda: post("/api/browser/scroll", {"delta_x": 0, "delta_y": 300}))
test("后退", lambda: post("/api/browser/back", {}))
time.sleep(1)
test("前进", lambda: post("/api/browser/forward", {}))
test("刷新", lambda: post("/api/browser/refresh", {}))
test("停止浏览器", lambda: post("/api/browser/stop", {}))

# ===== 3. 桌面自动化 =====
print("\n--- 3. 桌面自动化 ---")
test("桌面工具列表", lambda: get("/api/desktop/tools"))
test("系统截图", lambda: post("/api/desktop/screenshot", {}))
test("窗口列表", lambda: get("/api/desktop/windows"))

# ===== 4. 系统工具 =====
print("\n--- 4. 系统工具 ---")
test("系统信息", lambda: get("/api/system/info"))
test("系统工具列表", lambda: get("/api/system/tools"))
test("执行命令", lambda: post("/api/system/exec", {"command": "echo Hello Lynx"}))
test("环境变量", lambda: get("/api/system/env"))
test("剪贴板", lambda: get("/api/system/clipboard"))
test("进程列表", lambda: get("/api/system/processes"))

# ===== 5. 聊天 =====
print("\n--- 5. 聊天 ---")
test("对话列表", lambda: get("/api/chat/conversations"))
test("提供者列表", lambda: get("/api/chat/providers"))
test("Ollama 模型", lambda: get("/api/chat/ollama-models"))

# ===== 6. MCP =====
print("\n--- 6. MCP ---")
test("MCP 服务器列表", lambda: get("/api/mcp/servers"))
test("MCP 状态", lambda: get("/api/mcp/status"))
test("MCP 工具定义", lambda: get("/api/mcp/tool-definitions"))

# ===== 7. 子代理 =====
print("\n--- 7. 子代理 ---")
test("子代理列表", lambda: get("/api/subagents/agents"))
test("子代理统计", lambda: get("/api/subagents/stats"))

# ===== 8. 本地模型 =====
print("\n--- 8. 本地模型 ---")
test("本地模型列表", lambda: get("/api/local-llm/models"))
test("本地模型目录", lambda: get("/api/local-llm/models-dir"))
test("推荐模型", lambda: get("/api/local-llm/recommended-models"))
test("服务器可用", lambda: get("/api/local-llm/server-available"))

# ===== 9. 语音 =====
print("\n--- 9. 语音 ---")
test("TTS 声音列表", lambda: get("/api/tts/voices"))
test("ASR 状态", lambda: get("/api/asr/status"))
test("ASR 模型列表", lambda: get("/api/asr/models"))

# ===== 10. 知识库 =====
print("\n--- 10. 知识库 ---")
test("知识库统计", lambda: get("/api/knowledge/stats"))
test("知识库搜索", lambda: post("/api/knowledge/search", {"query": "AI Agent", "limit": 3}))

# ===== 11. 记忆 =====
print("\n--- 11. 记忆 ---")
test("记忆统计", lambda: get("/api/memory/stats"))

# ===== 12. 进化 =====
print("\n--- 12. 进化 ---")
test("进化统计", lambda: get("/api/evolution/stats"))
test("进化报告", lambda: get("/api/evolution/reports"))

# ===== 13. 设置 =====
print("\n--- 13. 设置 ---")
test("设置列表", lambda: get("/api/settings"))

# ===== 14. 仪表板 =====
print("\n--- 14. 仪表板 ---")
test("仪表板", lambda: get("/api/dashboard"))

# ===== 汇总 =====
print("\n" + "=" * 60)
pct = PASS / (PASS + FAIL) * 100 if (PASS + FAIL) > 0 else 0
print(f"📊 结果: ✅ {PASS} 通过 | ❌ {FAIL} 失败 | 总计 {PASS+FAIL} ({pct:.0f}%)")
print("=" * 60)
