"""列出所有可用 API 路由"""
import urllib.request, json

BASE = "http://localhost:8456"

# 试常见路径
paths = [
    "/api/desktop/screenshot", "/api/desktop/windows", "/api/desktop/info",
    "/api/desktop/exec", "/api/desktop/cmd", "/api/desktop/run",
    "/api/desktop/ocr", "/api/desktop/mouse/click", "/api/desktop/mouse/move",
    "/api/desktop/keyboard/type", "/api/desktop/scroll",
    "/api/browser/navigate", "/api/browser/screenshot", "/api/browser/click",
    "/api/browser/type", "/api/browser/evaluate", "/api/browser/status",
    "/api/browser/tabs", "/api/browser/close",
    "/api/chat/conversations", "/api/chat/providers", "/api/chat/models",
    "/api/chat/send", "/api/chat/stream",
    "/api/mcp/servers", "/api/mcp/tools", "/api/mcp/status",
    "/api/sub-agents/list", "/api/sub-agents/status",
    "/api/ollama/models", "/api/ollama/list",
    "/api/tts/voices", "/api/tts/speak",
    "/api/settings", "/api/settings/",
    "/api/knowledge/stats", "/api/knowledge/search",
    "/api/memory/stats", "/api/memory/search",
    "/api/evolution/reports",
    "/api/tasks/list",
    "/api/skills/list",
]

for p in sorted(paths):
    try:
        r = urllib.request.urlopen(f"{BASE}{p}", timeout=3)
        data = r.read()[:200]
        print(f"✅ {p}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            pass  # skip 404s
        elif e.code == 405:
            print(f"⚠️  {p} (405 Method Not Allowed)")
        else:
            print(f"❌ {p} ({e.code})")
    except Exception as e:
        print(f"❌ {p}: {e}")
