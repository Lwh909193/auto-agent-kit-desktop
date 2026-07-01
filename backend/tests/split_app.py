"""拆分 App.tsx 为独立面板文件 (v2)"""
import re, os

SRC = r"G:\Lynx-AI\src\renderer\src"
APP_PATH = os.path.join(SRC, "App.tsx")
PANELS_DIR = os.path.join(SRC, "panels")
TYPES_PATH = os.path.join(SRC, "types.ts")

with open(APP_PATH, "r", encoding="utf-8") as f:
    content = f.read()
    lines = content.split("\n")

# ===== 1. 提取 Types =====
type_start = next(i for i, l in enumerate(lines) if "// ========== Types" in l)
api_line = next(i for i, l in enumerate(lines) if "const API = window.api" in l)

types_block = "\n".join(lines[type_start:api_line+1])
types_block = types_block.replace("// ========== Types ==========\n", "")
types_block = types_block.replace("// ========== API ==========\n", "")
types_block = types_block.replace("interface Conversation", "export interface Conversation")
types_block = types_block.replace("interface Message", "export interface Message")
types_block = types_block.replace("interface MemoryStats", "export interface MemoryStats")
types_block = types_block.replace("interface KnowledgeStats", "export interface KnowledgeStats")
types_block = types_block.replace("interface DashboardData", "export interface DashboardData")
types_block = types_block.replace("interface Skill", "export interface Skill")
types_block = types_block.replace("interface Task", "export interface Task")

with open(TYPES_PATH, "w", encoding="utf-8") as f:
    f.write(types_block + "\n")
print(f"✅ types.ts ({len(types_block)} bytes)")

# ===== 2. 面板标记映射 =====
panel_comments = {
    "ChatPanel": "Chat Panel",
    "MemoryPanel": "Memory Panel",
    "KnowledgePanel": "Knowledge Panel",
    "SkillsPanel": "Skills Panel",
    "TasksPanel": "Tasks Panel (Agent Engine)",
    "DashboardPanel": "Dashboard Panel (ClawPanel style)",
    "EvolutionPanel": "Evolution Panel",
    "SettingsPanel": "Settings Panel",
    "SystemPanel": "System Panel",
    "ToolsPanel": "Tools Panel",
    "DesktopPanel": "桌面自动化面板",
    "SubAgentPanel": "子代理面板",
    "BrowserPanel": "网页浏览面板",
    "LocalModelsPanel": "本地模型管理面板",
    "MCPPanel": "MCP 面板",
}

# Find start/end lines for each panel
panel_ranges = {}
for name, comment in panel_comments.items():
    start = None
    for i, l in enumerate(lines):
        if f"// ========== {comment} ==========" in l:
            start = i
            break
    if start is None:
        print(f"⚠️  找不到 {name} ({comment})")
        continue
    
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if "// ==========" in lines[j] and "Tab Component" not in lines[j] and lines[j] != lines[start]:
            end = j
            break
    
    panel_ranges[name] = (start, end)
    print(f"  {name}: 行 {start+1}-{end} ({end-start} 行)")

# ===== 3. 提取每个面板到独立文件 =====
os.makedirs(PANELS_DIR, exist_ok=True)

index_exports = []

for name, (start, end) in panel_ranges.items():
    panel_lines = lines[start:end]
    panel_code = "\n".join(panel_lines)
    
    # Remove the comment header
    panel_code = re.sub(r"^// ========== .+ ==========\n", "", panel_code)
    
    # Add imports
    imports = """import { useState, useEffect, useRef } from 'react'
import { Conversation, Message, MemoryStats, KnowledgeStats, DashboardData, Skill, Task } from '../types'
import { API } from '../api'
"""
    
    panel_path = os.path.join(PANELS_DIR, f"{name}.tsx")
    with open(panel_path, "w", encoding="utf-8") as f:
        f.write(imports + panel_code + "\n")
    
    file_size = os.path.getsize(panel_path)
    print(f"✅ panels/{name}.tsx ({file_size/1024:.1f}KB)")
    index_exports.append(f"export {{ default as {name} }} from './{name}'")

# Write index.ts
with open(os.path.join(PANELS_DIR, "index.ts"), "w", encoding="utf-8") as f:
    f.write("\n".join(index_exports) + "\n")
print(f"✅ panels/index.ts")

# ===== 4. 创建 api.ts =====
api_code = """// API bridge - access preload API
export const API = (window as any).api
"""
with open(os.path.join(SRC, "api.ts"), "w", encoding="utf-8") as f:
    f.write(api_code)
print(f"✅ api.ts")

# ===== 5. 重写 App.tsx =====
# Extract TabButton
tab_start = next(i for i, l in enumerate(lines) if "function TabButton" in l)
tab_end = next(i for i, l in enumerate(lines) if "// ========== Chat Panel" in l)
tab_code = "\n".join(lines[tab_start:tab_end])

# Extract App component
app_start = next(i for i, l in enumerate(lines) if "function App()" in l)
# App ends at first panel comment after it
app_end = None
for i in range(app_start + 1, len(lines)):
    if "// ==========" in lines[i] and "App Root" not in lines[i] and "Tab Component" not in lines[i]:
        app_end = i
        break
if app_end is None:
    app_end = len(lines)

app_code = "\n".join(lines[app_start:app_end])

new_app = f"""// Auto-generated App.tsx - panels extracted to panels/
import {{ useState, useEffect }} from 'react'
import {{ API }} from './api'
import {{ ChatPanel, MemoryPanel, KnowledgePanel, SkillsPanel, TasksPanel, DashboardPanel, EvolutionPanel, ToolsPanel, MCPPanel, SystemPanel, DesktopPanel, SubAgentPanel, BrowserPanel, LocalModelsPanel, SettingsPanel }} from './panels'
import './assets/index.css'

{tab_code}

{app_code}
"""

with open(APP_PATH, "w", encoding="utf-8") as f:
    f.write(new_app)

new_size = len(new_app)
print(f"\n✅ App.tsx 重写完成 ({new_size/1024:.1f}KB, 原 172KB)")
print(f"📁 面板文件在: {PANELS_DIR}/")
