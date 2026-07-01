"""扫描所有 API 端点状态"""
import urllib.request
import json

BASE = "http://127.0.0.1:8456"

ENDPOINTS = [
    ("GET", "/api/health", "健康检查"),
    ("GET", "/api/system/info", "系统信息"),
    ("GET", "/api/system/tools", "系统工具列表"),
    ("GET", "/api/system/processes", "进程列表"),
    ("GET", "/api/system/clipboard", "剪贴板"),
    ("GET", "/api/system/env", "环境变量"),
    ("GET", "/api/stats", "综合统计"),
    ("GET", "/api/memory/stats", "记忆统计"),
    ("GET", "/api/knowledge/stats", "知识库统计"),
    ("GET", "/api/skills/", "技能列表"),
    ("GET", "/api/dashboard/", "仪表板"),
    ("GET", "/api/desktop/tools", "桌面工具"),
    ("GET", "/api/mcp/servers", "MCP服务器"),
    ("GET", "/api/local-llm/status", "本地LLM状态"),
    ("GET", "/api/local-models/list", "本地模型列表"),
    ("GET", "/api/settings", "设置"),
    ("GET", "/api/version", "版本"),
]

print("=" * 60)
print("灵犀桌面自动化 Agent - API 扫描报告")
print("=" * 60)

passed = 0
failed = 0

for method, path, name in ENDPOINTS:
    url = f"{BASE}{path}"
    try:
        req = urllib.request.Request(url, method=method)
        r = urllib.request.urlopen(req, timeout=5)
        data = json.loads(r.read())
        status = r.status
        if isinstance(data, dict):
            summary = f"keys={list(data.keys())[:5]}"
        elif isinstance(data, list):
            summary = f"count={len(data)}"
        else:
            summary = str(data)[:100]
        print(f"  ✅ [{status}] {name:16s} {path:30s} {summary}")
        passed += 1
    except urllib.error.HTTPError as e:
        print(f"  ❌ [{e.code}] {name:16s} {path:30s} {e.reason}")
        failed += 1
    except Exception as e:
        print(f"  ❌ [ERR] {name:16s} {path:30s} {e}")
        failed += 1

print()
print(f"总计: {passed} 通过, {failed} 失败")
print()

# 桌面工具详情
print("=" * 60)
print("桌面工具详情")
print("=" * 60)
try:
    r = urllib.request.urlopen(f"{BASE}/api/desktop/tools", timeout=5)
    data = json.loads(r.read())
    print(f"桌面工具总数: {data['total']}")
    for t in data["tools"]:
        print(f"  ✅ {t['name']}: {t['description'][:100]}")
except Exception as e:
    print(f"  ❌ 获取失败: {e}")
