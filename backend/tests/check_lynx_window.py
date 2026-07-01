"""检查灵犀窗口"""
import urllib.request, json
r = urllib.request.urlopen("http://127.0.0.1:8456/api/desktop/windows", timeout=5)
data = json.loads(r.read())
found = False
for w in data.get("windows", []):
    t = w.get("title", "")
    if "lynx" in t.lower() or "灵犀" in t or "Lynx" in t:
        print(f"找到灵犀窗口: {t}")
        found = True
        break
if not found:
    print("未找到灵犀窗口标题")
    for w in data.get("windows", []):
        print(f"  [{w.get('title','?')[:50]}]")
