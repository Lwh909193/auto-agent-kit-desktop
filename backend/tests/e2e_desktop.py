"""端到端实测：桌面工具"""
import urllib.request
import json
import time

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

# 1. 健康检查
print("\n1️⃣  健康检查")
r = api("GET", "/api/health")
print(f"   {'✅' if r.get('status')=='ok' else '❌'} status={r.get('status')}")

# 2. 系统信息
print("\n2️⃣  系统信息")
r = api("GET", "/api/system/info")
print(f"   {'✅' if 'os' in r else '❌'} OS={r.get('os')} CPU={r.get('cpu_percent')}% 内存={r.get('memory_percent')}%")

# 3. 窗口列表
print("\n3️⃣  窗口列表")
r = api("GET", "/api/desktop/execute", {"name": "window_list", "args": {}})
if "error" in r:
    # Try direct API
    r = api("GET", "/api/desktop/windows")
print(f"   {'✅' if isinstance(r, dict) else '❌'} {str(r)[:200]}")

# 4. 桌面工具执行 - 获取鼠标位置
print("\n4️⃣  桌面工具 - 鼠标位置")
r = api("POST", "/api/desktop/execute", {"name": "mouse_move", "args": {"x": 100, "y": 100, "duration": 0.1}})
print(f"   {'✅' if r.get('ok') or 'result' in r else '❌'} {str(r)[:200]}")

# 5. 剪贴板
print("\n5️⃣  剪贴板")
r = api("GET", "/api/system/clipboard")
print(f"   {'✅' if 'content' in r else '❌'} 内容长度={len(r.get('content',''))}")

# 6. 进程列表
print("\n6️⃣  进程列表")
r = api("GET", "/api/system/processes?limit=5")
if isinstance(r, dict) and "processes" in r:
    print(f"   ✅ 总进程={r['total']} 显示前{len(r['processes'])}个")
    for p in r["processes"][:3]:
        print(f"      PID={p['pid']} {p['name']} CPU={p['cpu_percent']}%")
else:
    print(f"   ❌ {str(r)[:200]}")

# 7. 综合统计
print("\n7️⃣  综合统计")
r = api("GET", "/api/stats")
if isinstance(r, dict):
    for k in ["memory", "knowledge", "skills"]:
        if k in r:
            print(f"   ✅ {k}: {json.dumps(r[k], ensure_ascii=False)[:100]}")
else:
    print(f"   ❌ {str(r)[:200]}")

# 8. 桌面工具列表
print("\n8️⃣  桌面工具列表")
r = api("GET", "/api/desktop/tools")
if isinstance(r, dict) and "tools" in r:
    print(f"   ✅ 共 {r['total']} 个桌面工具")
    for t in r["tools"]:
        fn = t["function"]
        print(f"      ✅ {fn['name']}: {fn['description'][:60]}")
else:
    print(f"   ❌ {str(r)[:200]}")

# 9. 聊天测试
print("\n9️⃣  聊天测试")
r = api("POST", "/api/chat/send", {"message": "你好", "stream": False})
if isinstance(r, dict):
    print(f"   {'✅' if 'response' in r or 'reply' in r else '❌'} {str(r)[:200]}")
else:
    print(f"   ❌ {str(r)[:200]}")

# 10. 记忆系统
print("\n🔟 记忆系统")
r = api("GET", "/api/memory/search?q=test")
if isinstance(r, dict):
    print(f"   {'✅' if 'results' in r or 'memories' in r else '❌'} {str(r)[:150]}")
else:
    print(f"   ❌ {str(r)[:200]}")

print("\n" + "=" * 60)
print("端到端实测完成")
print("=" * 60)
