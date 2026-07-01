"""测试后端 API 路由"""
import urllib.request, json

BASE = "http://localhost:8456"

# 尝试各种路径
paths = [
    "/api/status", "/api/health", "/status", "/health",
    "/api/chat/health", "/api/chat/status",
    "/api/desktop/status",
    "/api/browser/status",
]

for p in paths:
    try:
        r = urllib.request.urlopen(f"{BASE}{p}", timeout=3)
        data = json.loads(r.read())
        print(f"✅ {p}: {json.dumps(data, ensure_ascii=False)[:200]}")
    except Exception as e:
        print(f"❌ {p}: {e}")
