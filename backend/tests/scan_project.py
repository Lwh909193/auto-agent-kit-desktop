#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扫描灵犀项目，生成优化建议报告"""
import sqlite3
import os
import json
import urllib.request

print("=" * 60)
print("灵犀桌面自动化 Agent - 优化分析报告")
print("=" * 60)

# 1. 数据库分析
print("\n【1】数据库状态")
db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "desktop.db")
if os.path.exists(db_path):
    size_mb = os.path.getsize(db_path) / (1024 * 1024)
    conn = sqlite3.connect(db_path)
    tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    print(f"  数据库: {db_path}")
    print(f"  大小: {size_mb:.1f} MB")
    print(f"  表数量: {len(tables)}")
    for t in tables:
        cnt = conn.execute(f"SELECT COUNT(*) FROM [{t[0]}]").fetchone()[0]
        print(f"    {t[0]}: {cnt} 行")
    conn.close()
else:
    print("  数据库不存在")

# 2. 后端 API 分析
print("\n【2】后端 API 路由")
try:
    r = json.loads(urllib.request.urlopen("http://127.0.0.1:8456/openapi.json", timeout=5).read())
    paths = list(r.get("paths", {}).keys())
    print(f"  总路由数: {len(paths)}")
    # Group by prefix
    groups = {}
    for p in paths:
        prefix = p.split("/")[2] if p.count("/") >= 3 else "other"
        groups.setdefault(prefix, []).append(p)
    for prefix, plist in sorted(groups.items()):
        print(f"  /api/{prefix}: {len(plist)} 个路由")
except Exception as e:
    print(f"  无法连接后端: {e}")

# 3. 后端文件分析
print("\n【3】后端核心文件")
backend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app")
total_lines = 0
total_files = 0
for root, dirs, files in os.walk(backend_dir):
    for f in files:
        if f.endswith(".py"):
            fp = os.path.join(root, f)
            with open(fp, "r", encoding="utf-8", errors="replace") as fh:
                lines = len(fh.readlines())
            rel = os.path.relpath(fp, os.path.dirname(os.path.dirname(__file__)))
            print(f"  {rel}: {lines} 行")
            total_lines += lines
            total_files += 1
print(f"  总计: {total_files} 个文件, {total_lines} 行")

# 4. 前端文件分析
print("\n【4】前端文件")
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "src", "renderer", "src")
for root, dirs, files in os.walk(frontend_dir):
    for f in files:
        if f.endswith((".tsx", ".ts", ".css")):
            fp = os.path.join(root, f)
            with open(fp, "r", encoding="utf-8", errors="replace") as fh:
                lines = len(fh.readlines())
            rel = os.path.relpath(fp, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
            print(f"  {rel}: {lines} 行")

# 5. 关键功能状态
print("\n【5】关键功能状态")
checks = {
    "TTS 语音合成": "http://127.0.0.1:8456/api/tts/voices",
    "ASR 语音识别": "http://127.0.0.1:8456/api/asr/status",
    "桌面工具": "http://127.0.0.1:8456/api/desktop/tools",
    "知识库": "http://127.0.0.1:8456/api/knowledge/stats",
    "记忆系统": "http://127.0.0.1:8456/api/memory/stats",
    "MCP 服务器": "http://127.0.0.1:8456/api/mcp/status",
    "本地模型": "http://127.0.0.1:8456/api/local-llm/status",
    "进化引擎": "http://127.0.0.1:8456/api/evolution/stats",
}
for name, url in checks.items():
    try:
        r = json.loads(urllib.request.urlopen(url, timeout=5).read())
        print(f"  ✅ {name}: OK")
    except Exception as e:
        print(f"  ❌ {name}: {e}")

# 6. 优化方向分析
print("\n【6】优化方向分析")
print("  ┌────────────────────────────────────────────────────────────┐")
print("  │ 1. 子代理并行架构 — 多 Agent 协同工作                      │")
print("  │ 2. MCP 协议集成 — 外部工具标准化接入                       │")
print("  │ 3. Whisper 语音识别 — 大模型离线语音识别                   │")
print("  │ 4. Electron 打包 — 安装包发布                             │")
print("  │ 5. 端到端实测 — 验证全部功能                              │")
print("  │ 6. 记忆图谱可视化 — 记忆关系展示                          │")
print("  │ 7. 桌面自动化脚本录制 — 录制回放                          │")
print("  │ 8. 系统托盘深度集成 — 后台运行                            │")
print("  └────────────────────────────────────────────────────────────┘")
