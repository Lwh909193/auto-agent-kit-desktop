"""检查当前窗口列表"""
import urllib.request, json
r = urllib.request.urlopen("http://127.0.0.1:8456/api/desktop/windows", timeout=5)
data = json.loads(r.read())
print(f"窗口总数: {len(data.get('windows', []))}")
for w in data.get("windows", [])[:15]:
    print(f"  {w.get('title', '?')[:70]}")
