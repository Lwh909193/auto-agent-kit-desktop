"""检查桌面工具详情"""
import urllib.request
import json

BASE = "http://127.0.0.1:8456"

r = urllib.request.urlopen(f"{BASE}/api/desktop/tools", timeout=5)
data = json.loads(r.read())
print(f"桌面工具总数: {data['total']}")
for t in data["tools"]:
    fn = t["function"]
    print(f"  ✅ {fn['name']}: {fn['description'][:80]}")
