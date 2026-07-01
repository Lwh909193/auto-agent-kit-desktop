"""快速测试 v3 — 跳过知识库（太慢）"""
import urllib.request, json

BASE = "http://localhost:8456"

def test(name, method, path, data=None, timeout=10):
    try:
        if method == "GET":
            r = urllib.request.urlopen(f"{BASE}{path}", timeout=timeout)
        else:
            req = urllib.request.Request(f"{BASE}{path}",
                data=json.dumps(data or {}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST")
            r = urllib.request.urlopen(req, timeout=timeout)
        result = json.loads(r.read())
        if isinstance(result, dict) and result.get("error"):
            print(f"❌ {name}")
            return False
        print(f"✅ {name}")
        return True
    except Exception as e:
        print(f"❌ {name}: {e}")
        return False

passed = 0
failed = 0

tests = [
    ("健康检查", "GET", "/api/health"),
    ("版本", "GET", "/api/version"),
    ("系统信息", "GET", "/api/system/info"),
    ("工具列表", "GET", "/api/system/tools"),
    ("执行命令", "POST", "/api/system/exec", {"command": "echo Hello Lynx"}),
    ("系统截图", "POST", "/api/system/screenshot", {}),
    ("桌面工具列表", "GET", "/api/desktop/tools"),
    ("桌面截图", "POST", "/api/desktop/screenshot", {}),
    ("窗口列表", "GET", "/api/desktop/windows"),
    ("对话列表", "GET", "/api/chat/conversations"),
    ("提供者列表", "GET", "/api/chat/providers"),
    ("MCP 服务器", "GET", "/api/mcp/servers"),
    ("MCP 状态", "GET", "/api/mcp/status"),
    ("子代理列表", "GET", "/api/subagents/agents"),
    ("推荐模型", "GET", "/api/local-llm/recommended-models"),
    ("TTS 声音", "GET", "/api/tts/voices"),
    ("ASR 状态", "GET", "/api/asr/status"),
    ("记忆统计", "GET", "/api/memory/stats"),
    ("进化统计", "GET", "/api/evolution/stats"),
    ("设置列表", "GET", "/api/settings"),
    ("仪表板", "GET", "/api/dashboard"),
    ("浏览器状态", "GET", "/api/browser/status"),
    ("浏览器工具定义", "GET", "/api/browser/tool-definitions"),
]

for t in tests:
    name = t[0]
    method = t[1]
    path = t[2]
    data = t[3] if len(t) > 3 else None
    timeout = t[4] if len(t) > 4 else 10
    ok = test(name, method, path, data, timeout)
    if ok:
        passed += 1
    else:
        failed += 1

print(f"\n{'='*40}")
print(f"📊 结果: ✅ {passed} 通过 | ❌ {failed} 失败 | 总计 {passed+failed}")
