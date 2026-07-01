"""System Tools — AI 可调用的电脑操作工具

定义 OpenAI-compatible function calling schemas + 实际执行函数。
AI 在聊天中自动判断何时调用这些工具来操作电脑。
"""
import asyncio
import os
import platform
import subprocess
import json
import time
import base64
import re
import io
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional
import tempfile


# ========== Tool Schemas (OpenAI function calling format) ==========

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "execute_command",
            "description": "执行系统命令（shell/cmd），返回输出结果。适合运行程序、脚本、系统操作。",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "要执行的命令，例如 'dir C:\\' 或 'ipconfig'",
                    },
                    "timeout": {
                        "type": "integer",
                        "description": "超时秒数（默认 30）",
                        "default": 30,
                    },
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件内容。支持文本文件（.txt/.py/.md/.json/.yaml/.csv/.log 等）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "文件完整路径，例如 'C:\\Users\\ASUS\\Desktop\\test.txt'",
                    },
                    "encoding": {
                        "type": "string",
                        "description": "文件编码（默认 utf-8）",
                        "default": "utf-8",
                    },
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "写入文件内容。如果文件不存在则创建，目录不存在也会自动创建。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "文件完整路径",
                    },
                    "content": {
                        "type": "string",
                        "description": "文件内容",
                    },
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "列出目录内容，返回文件和子目录列表。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "目录路径，例如 'C:\\Users\\ASUS\\Desktop'",
                    },
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_system_info",
            "description": "获取系统基本信息：操作系统、CPU、内存、磁盘使用情况。",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_processes",
            "description": "列出系统进程，按 CPU 使用率排序。",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "返回进程数上限（默认 20）",
                        "default": 20,
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "take_screenshot",
            "description": "截取当前屏幕截图，返回 base64 编码的 PNG 图片。",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_clipboard",
            "description": "获取剪贴板内容。",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_clipboard",
            "description": "设置剪贴板内容。",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "要设置到剪贴板的文本",
                    },
                },
                "required": ["content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_file_or_app",
            "description": "打开文件、文件夹或应用程序（用系统默认程序打开）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "文件/文件夹/应用路径",
                    },
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "搜索网络信息，返回搜索结果列表（标题+URL+摘要）。无需 API key。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"},
                    "max_results": {"type": "integer", "description": "返回结果数上限（默认 5）", "default": 5},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "searxng_search",
            "description": "通过本地 SearXNG 搜索引擎搜索（国内可用，搜狗/360搜索）。比 web_search 更快，适合中文搜索。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"},
                    "engines": {"type": "string", "description": "搜索引擎，逗号分隔，如 'sogou,360search'（默认 sogou,360search）", "default": "sogou,360search"},
                    "max_results": {"type": "integer", "description": "返回结果数上限（默认 5）", "default": 5},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_fetch",
            "description": "获取网页内容并提取可读文本。适合阅读文章、文档、API 返回等。",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "网页 URL"},
                    "max_chars": {"type": "integer", "description": "最大字符数（默认 10000）", "default": 10000},
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_navigate",
            "description": "浏览器导航到指定 URL。用于浏览网页、登录网站等。",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "要导航的 URL"},
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_snapshot",
            "description": "获取浏览器页面快照：截图（base64）+ 标题 + URL + 可见文本。",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_click",
            "description": "在浏览器页面点击元素（CSS 选择器）或坐标。",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string", "description": "CSS 选择器，例如 '#search-button'"},
                    "x": {"type": "integer", "description": "点击 X 坐标（use_coords=true 时使用）", "default": 0},
                    "y": {"type": "integer", "description": "点击 Y 坐标（use_coords=true 时使用）", "default": 0},
                    "use_coords": {"type": "boolean", "description": "是否使用坐标代替选择器", "default": False},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_type",
            "description": "在浏览器页面输入文本到指定元素。",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string", "description": "CSS 选择器"},
                    "text": {"type": "string", "description": "要输入的文本"},
                },
                "required": ["selector", "text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_evaluate",
            "description": "在浏览器页面执行 JavaScript 代码。",
            "parameters": {
                "type": "object",
                "properties": {
                    "script": {"type": "string", "description": "JavaScript 代码"},
                },
                "required": ["script"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "kill_process",
            "description": "终止进程（按名称或 PID）。注意：系统关键进程无法终止。",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "进程名称（模糊匹配）"},
                    "pid": {"type": "integer", "description": "进程 PID", "default": 0},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "start_process",
            "description": "启动新进程（命令或程序）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "要执行的命令"},
                    "workdir": {"type": "string", "description": "工作目录（可选）", "default": ""},
                    "wait": {"type": "boolean", "description": "是否等待完成并返回输出", "default": False},
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "按名称模式搜索文件。支持通配符 * 和 ?。",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "文件名模式，例如 '*.py' 或 'report*'"},
                    "root_dir": {"type": "string", "description": "搜索根目录（默认用户目录）", "default": ""},
                    "max_results": {"type": "integer", "description": "最大结果数（默认 50）", "default": 50},
                },
                "required": ["pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "system_monitor",
            "description": "系统实时监控：CPU 使用率（每核心）、内存、磁盘、网络 IO、进程数。",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "download_file",
            "description": "从 URL 下载文件到本地。支持大文件（最大 500MB）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "文件下载 URL"},
                    "save_path": {"type": "string", "description": "保存路径（可选，默认 Downloads 目录）", "default": ""},
                    "timeout": {"type": "integer", "description": "超时秒数（默认 60）", "default": 60},
                },
                "required": ["url"],
            },
        },
    },
    # ========== 桌面自动化工具 ==========
    {
        "type": "function",
        "function": {
            "name": "mouse_click",
            "description": "鼠标点击指定坐标。支持左键/右键/双击。",
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {"type": "integer", "description": "屏幕 X 坐标"},
                    "y": {"type": "integer", "description": "屏幕 Y 坐标"},
                    "button": {"type": "string", "description": "鼠标按钮：left/right/middle", "default": "left"},
                    "clicks": {"type": "integer", "description": "点击次数：1=单击 2=双击", "default": 1},
                },
                "required": ["x", "y"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mouse_move",
            "description": "移动鼠标到指定坐标。",
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {"type": "integer", "description": "目标 X 坐标"},
                    "y": {"type": "integer", "description": "目标 Y 坐标"},
                    "duration": {"type": "number", "description": "移动耗时秒数（默认 0.5）", "default": 0.5},
                },
                "required": ["x", "y"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mouse_drag",
            "description": "鼠标拖拽：从起点到终点。",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_x": {"type": "integer", "description": "起点 X 坐标"},
                    "start_y": {"type": "integer", "description": "起点 Y 坐标"},
                    "end_x": {"type": "integer", "description": "终点 X 坐标"},
                    "end_y": {"type": "integer", "description": "终点 Y 坐标"},
                    "duration": {"type": "number", "description": "拖拽耗时秒数（默认 0.5）", "default": 0.5},
                },
                "required": ["start_x", "start_y", "end_x", "end_y"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "keyboard_type",
            "description": "模拟键盘输入文本。支持中文和特殊字符。",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "要输入的文本"},
                    "interval": {"type": "number", "description": "按键间隔秒数（默认 0.05）", "default": 0.05},
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "keyboard_press",
            "description": "模拟键盘快捷键，例如 'ctrl+c', 'alt+tab', 'win+d', 'ctrl+shift+esc'。",
            "parameters": {
                "type": "object",
                "properties": {
                    "keys": {"type": "string", "description": "快捷键组合，用 + 连接，例如 'ctrl+c'"},
                },
                "required": ["keys"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "window_list",
            "description": "列出当前所有可见窗口（标题+句柄+位置+大小）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "filter": {"type": "string", "description": "按标题过滤关键词（可选）", "default": ""},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "window_focus",
            "description": "聚焦到指定窗口（按标题匹配）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "窗口标题关键词（模糊匹配）"},
                },
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "window_resize",
            "description": "调整窗口位置和大小。",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "窗口标题关键词"},
                    "x": {"type": "integer", "description": "新 X 位置"},
                    "y": {"type": "integer", "description": "新 Y 位置"},
                    "width": {"type": "integer", "description": "新宽度"},
                    "height": {"type": "integer", "description": "新高度"},
                },
                "required": ["title", "x", "y", "width", "height"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "screen_ocr",
            "description": "从屏幕区域识别文字（OCR）。不传坐标则识别全屏。",
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {"type": "integer", "description": "区域左上角 X（可选，默认全屏）", "default": 0},
                    "y": {"type": "integer", "description": "区域左上角 Y（可选，默认全屏）", "default": 0},
                    "width": {"type": "integer", "description": "区域宽度（可选，默认全屏）", "default": 0},
                    "height": {"type": "integer", "description": "区域高度（可选，默认全屏）", "default": 0},
                    "language": {"type": "string", "description": "识别语言：chi_sim（中文简体）/ eng（英文）/ chi_sim+eng（中英混合）", "default": "chi_sim+eng"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "screen_locate",
            "description": "在屏幕上查找指定图片的位置，返回中心坐标。适合找图标、按钮。",
            "parameters": {
                "type": "object",
                "properties": {
                    "image_path": {"type": "string", "description": "要查找的图片文件路径"},
                    "confidence": {"type": "number", "description": "匹配置信度 0-1（默认 0.8）", "default": 0.8},
                },
                "required": ["image_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "scroll",
            "description": "滚动鼠标滚轮。",
            "parameters": {
                "type": "object",
                "properties": {
                    "clicks": {"type": "integer", "description": "滚动格数，正数向下，负数向上（默认 -3）", "default": -3},
                    "x": {"type": "integer", "description": "滚动位置 X（可选，默认当前位置）", "default": 0},
                    "y": {"type": "integer", "description": "滚动位置 Y（可选，默认当前位置）", "default": 0},
                },
            },
        },
    },
]


# ========== Tool Executors ==========

DANGEROUS_PATTERNS = ["rm -rf /", "format ", "del /f /s", "rd /s /q", "shutdown", "reboot", "taskkill /f /im"]

# 浏览器全局实例（懒加载）
_browser_instance = None
_browser_context = None


async def _get_browser():
    """获取或创建浏览器实例（单例）"""
    global _browser_instance, _browser_context
    if _browser_instance is None:
        from playwright.async_api import async_playwright
        p = await async_playwright().start()
        _browser_instance = await p.chromium.launch(headless=True)
        _browser_context = await _browser_instance.new_context()
    return _browser_instance, _browser_context


async def _execute_command(command: str, timeout: int = 30) -> Dict[str, Any]:
    """执行命令"""
    for d in DANGEROUS_PATTERNS:
        if d.lower() in command.lower():
            return {"error": f"危险命令被阻止: {d}"}
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=timeout
        )
        return {
            "returncode": result.returncode,
            "stdout": result.stdout[:5000],
            "stderr": result.stderr[:2000],
            "success": result.returncode == 0,
        }
    except subprocess.TimeoutExpired:
        return {"error": "命令执行超时"}
    except Exception as e:
        return {"error": str(e)}


async def _read_file(path: str, encoding: str = "utf-8") -> Dict[str, Any]:
    """读取文件"""
    p = Path(path)
    if not p.exists():
        return {"error": f"文件不存在: {path}"}
    if not p.is_file():
        return {"error": f"不是文件: {path}"}
    try:
        content = p.read_text(encoding=encoding, errors="replace")
        if len(content) > 100000:
            content = content[:100000] + "\n\n... [截断]"
        return {"path": str(p), "size": p.stat().st_size, "content": content}
    except Exception as e:
        return {"error": f"读取失败: {e}"}


async def _write_file(path: str, content: str) -> Dict[str, Any]:
    """写入文件"""
    p = Path(path)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return {"ok": True, "path": str(p), "size": p.stat().st_size}
    except Exception as e:
        return {"error": f"写入失败: {e}"}


async def _list_directory(path: str) -> Dict[str, Any]:
    """列出目录"""
    p = Path(path)
    if not p.exists():
        return {"error": f"路径不存在: {path}"}
    if not p.is_dir():
        return {"error": f"不是目录: {path}"}
    items = []
    try:
        for entry in p.iterdir():
            try:
                stat = entry.stat()
                items.append({
                    "name": entry.name,
                    "is_dir": entry.is_dir(),
                    "size": stat.st_size if entry.is_file() else 0,
                    "modified": stat.st_mtime,
                })
            except (PermissionError, OSError):
                items.append({"name": entry.name, "is_dir": entry.is_dir(), "size": 0, "modified": 0})
    except PermissionError:
        return {"error": f"权限不足: {path}"}
    items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
    return {"path": str(p), "items": items, "total": len(items)}


async def _get_system_info() -> Dict[str, Any]:
    """系统信息"""
    try:
        import psutil
        cpu_percent = psutil.cpu_percent(interval=0.3)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        boot_time = psutil.boot_time()
        return {
            "os": platform.system(),
            "os_version": platform.version(),
            "hostname": platform.node(),
            "cpu_percent": cpu_percent,
            "cpu_count": psutil.cpu_count(),
            "memory_total_gb": round(memory.total / 1024**3, 1),
            "memory_used_gb": round(memory.used / 1024**3, 1),
            "memory_percent": memory.percent,
            "disk_total_gb": round(disk.total / 1024**3, 1),
            "disk_used_gb": round(disk.used / 1024**3, 1),
            "disk_percent": disk.percent,
            "uptime_hours": round((time.time() - boot_time) / 3600, 1),
        }
    except ImportError:
        return {"os": platform.system(), "error": "psutil not available"}


async def _list_processes(limit: int = 20) -> Dict[str, Any]:
    """进程列表"""
    try:
        import psutil
        processes = []
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status"]):
            try:
                pinfo = proc.info
                processes.append({
                    "pid": pinfo["pid"],
                    "name": pinfo["name"],
                    "cpu_percent": pinfo["cpu_percent"] or 0,
                    "memory_percent": round(pinfo["memory_percent"] or 0, 2),
                    "status": pinfo["status"],
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        processes.sort(key=lambda p: p["cpu_percent"], reverse=True)
        return {"processes": processes[:limit], "total": len(processes)}
    except ImportError:
        return {"error": "psutil not available"}


async def _take_screenshot() -> Dict[str, Any]:
    """截图"""
    try:
        import pyautogui
        screenshot = pyautogui.screenshot()
        import io
        buf = io.BytesIO()
        screenshot.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        return {"image_base64": b64, "size_bytes": len(buf.getvalue()), "mime": "image/png"}
    except ImportError:
        return {"error": "pyautogui not available"}
    except Exception as e:
        return {"error": f"截图失败: {e}"}


async def _get_clipboard() -> Dict[str, Any]:
    """获取剪贴板"""
    try:
        import pyperclip
        return {"content": pyperclip.paste()}
    except ImportError:
        if platform.system() == "Windows":
            result = subprocess.run(
                ["powershell", "-Command", "Get-Clipboard"],
                capture_output=True, text=True, timeout=5
            )
            return {"content": result.stdout.strip()}
        return {"content": "", "note": "clipboard not available"}


async def _set_clipboard(content: str) -> Dict[str, Any]:
    """设置剪贴板"""
    try:
        import pyperclip
        pyperclip.copy(content)
        return {"ok": True}
    except ImportError:
        if platform.system() == "Windows":
            safe = content.replace("'", "''")
            subprocess.run(
                ["powershell", "-Command", f"Set-Clipboard -Value '{safe}'"],
                capture_output=True, timeout=5
            )
            return {"ok": True}
        return {"ok": False, "note": "clipboard not available"}


async def _open_file_or_app(path: str) -> Dict[str, Any]:
    """打开文件/应用"""
    p = Path(path)
    if not p.exists():
        return {"error": f"路径不存在: {path}"}
    try:
        if platform.system() == "Windows":
            os.startfile(str(p))
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", str(p)])
        else:
            subprocess.Popen(["xdg-open", str(p)])
        return {"ok": True, "opened": str(p)}
    except Exception as e:
        return {"error": f"打开失败: {e}"}


# ========== 新工具：网页搜索 ==========


async def _web_search(query: str, max_results: int = 5) -> Dict[str, Any]:
    """搜索网络信息，返回搜索结果列表
    
    用 Playwright 打开 Bing 搜索（JS 渲染，国内可用）。
    """
    try:
        from playwright.async_api import async_playwright
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            ctx = await browser.new_context()
            page = await ctx.new_page()
            
            url = f"https://www.bing.com/search?q={urllib.parse.quote(query)}&count={max_results}"
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)
            await page.wait_for_timeout(1500)
            
            # 用 JS 提取搜索结果
            results = await page.eval_on_selector_all("li.b_algo", """
                els => els.map(el => {
                    const h2 = el.querySelector('h2 a');
                    const snippet = el.querySelector('.b_caption p, .b_snippet');
                    return {
                        title: h2 ? h2.textContent.trim() : '',
                        url: h2 ? h2.href : '',
                        snippet: snippet ? snippet.textContent.trim() : ''
                    };
                })
            """)
            
            await browser.close()
            
            return {
                "query": query,
                "results": results[:max_results],
                "total": len(results),
            }
    except Exception as e:
        return {"query": query, "results": [], "total": 0, "error": str(e)}


# ========== 新工具：SearXNG 搜索 ==========


async def _searxng_search(query: str, engines: str = "sogou,360search", max_results: int = 5) -> Dict[str, Any]:
    """通过本地 SearXNG 搜索（国内可用，搜狗/360搜索）"""
    import json
    import urllib.request
    import urllib.parse

    params = {
        "format": "json",
        "q": query,
        "engines": engines,
        "language": "zh-CN",
    }
    url = "http://127.0.0.1:8888/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "LynxAI/1.0"})

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        results = []
        for r in data.get("results", [])[:max_results]:
            results.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", ""),
                "engine": r.get("engine", ""),
            })

        return {
            "query": query,
            "results": results,
            "total": len(results),
            "engines": list(data.get("engines", {}).keys()),
        }
    except Exception as e:
        return {"query": query, "results": [], "total": 0, "error": f"SearXNG 搜索失败: {e}"}


# ========== 新工具：网页抓取 ==========


async def _web_fetch(url: str, max_chars: int = 10000) -> Dict[str, Any]:
    """获取网页内容并提取可读文本"""
    try:
        import httpx
        from bs4 import BeautifulSoup
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code != 200:
                return {"error": f"HTTP {resp.status_code}", "url": url}
            
            content_type = resp.headers.get("content-type", "")
            
            # 检测是否为图片/二进制
            if "image" in content_type:
                return {"url": url, "type": "image", "content_type": content_type, "size_bytes": len(resp.content)}
            
            # 解析 HTML
            soup = BeautifulSoup(resp.text, "html.parser")
            
            # 移除脚本和样式
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()
            
            title = soup.title.get_text(strip=True) if soup.title else ""
            
            # 提取文本
            text = soup.get_text(separator="\n", strip=True)
            text = re.sub(r"\n{3,}", "\n\n", text)
            
            if len(text) > max_chars:
                text = text[:max_chars] + "\n\n... [截断]"
            
            return {
                "url": url,
                "title": title,
                "content": text,
                "chars": len(text),
                "content_type": content_type,
            }
    except Exception as e:
        return {"error": str(e), "url": url}


# ========== 新工具：浏览器控制 ==========


async def _browser_navigate(url: str) -> Dict[str, Any]:
    """浏览器导航到指定 URL"""
    try:
        browser, ctx = await _get_browser()
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        title = await page.title()
        return {
            "ok": True,
            "url": page.url,
            "title": title,
        }
    except Exception as e:
        return {"error": f"导航失败: {e}"}


async def _browser_snapshot() -> Dict[str, Any]:
    """获取浏览器页面快照（截图 + 标题 + URL）"""
    try:
        browser, ctx = await _get_browser()
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        
        # 截图
        screenshot_bytes = await page.screenshot(type="png", full_page=False)
        b64 = base64.b64encode(screenshot_bytes).decode("utf-8")
        
        # 获取页面信息
        title = await page.title()
        url = page.url
        
        # 获取可见文本
        text = await page.inner_text("body")
        text = re.sub(r"\s+", " ", text)[:3000]
        
        return {
            "ok": True,
            "url": url,
            "title": title,
            "visible_text": text,
            "image_base64": b64,
            "image_size": len(screenshot_bytes),
            "mime": "image/png",
        }
    except Exception as e:
        return {"error": f"快照失败: {e}"}


async def _browser_click(selector: str = "", x: int = 0, y: int = 0, use_coords: bool = False) -> Dict[str, Any]:
    """在浏览器页面点击元素或坐标"""
    try:
        browser, ctx = await _get_browser()
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        
        if use_coords:
            await page.mouse.click(x, y)
        elif selector:
            await page.click(selector, timeout=10000)
        else:
            return {"error": "需要 selector 或坐标"}
        
        await asyncio.sleep(0.5)
        return {"ok": True, "url": page.url, "title": await page.title()}
    except Exception as e:
        return {"error": f"点击失败: {e}"}


async def _browser_type(selector: str, text: str) -> Dict[str, Any]:
    """在浏览器页面输入文本"""
    try:
        browser, ctx = await _get_browser()
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        await page.fill(selector, text, timeout=10000)
        return {"ok": True}
    except Exception as e:
        return {"error": f"输入失败: {e}"}


async def _browser_evaluate(script: str) -> Dict[str, Any]:
    """在浏览器页面执行 JavaScript"""
    try:
        browser, ctx = await _get_browser()
        page = ctx.pages[0] if ctx.pages else await ctx.new_page()
        result = await page.evaluate(script)
        return {"ok": True, "result": str(result)[:5000]}
    except Exception as e:
        return {"error": f"执行 JS 失败: {e}"}


# ========== 新工具：进程管理 ==========


async def _kill_process(name: str = "", pid: int = 0) -> Dict[str, Any]:
    """终止进程（按名称或 PID）"""
    try:
        import psutil
        killed = []
        
        if pid:
            try:
                proc = psutil.Process(pid)
                name_str = proc.name()
                proc.terminate()
                proc.wait(timeout=5)
                killed.append({"pid": pid, "name": name_str})
            except psutil.NoSuchProcess:
                return {"error": f"进程 {pid} 不存在"}
            except psutil.TimeoutExpired:
                proc.kill()
                killed.append({"pid": pid, "name": name_str, "force": True})
        
        if name:
            for proc in psutil.process_iter(["pid", "name"]):
                try:
                    if name.lower() in proc.info["name"].lower():
                        p = psutil.Process(proc.info["pid"])
                        p.terminate()
                        p.wait(timeout=3)
                        killed.append({"pid": proc.info["pid"], "name": proc.info["name"]})
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired):
                    pass
        
        return {"killed": killed, "count": len(killed)}
    except Exception as e:
        return {"error": f"终止进程失败: {e}"}


async def _start_process(command: str, workdir: str = "", wait: bool = False) -> Dict[str, Any]:
    """启动进程"""
    try:
        cwd = workdir if workdir else None
        proc = subprocess.Popen(
            command, shell=True, cwd=cwd,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        result = {
            "ok": True,
            "pid": proc.pid,
            "command": command,
        }
        if wait:
            stdout, stderr = proc.communicate(timeout=30)
            result["returncode"] = proc.returncode
            result["stdout"] = stdout.decode("utf-8", errors="replace")[:3000]
            result["stderr"] = stderr.decode("utf-8", errors="replace")[:1000]
        return result
    except Exception as e:
        return {"error": f"启动进程失败: {e}"}


# ========== 新工具：文件搜索 ==========


async def _search_files(pattern: str, root_dir: str = "", max_results: int = 50) -> Dict[str, Any]:
    """搜索文件（按名称模式）"""
    try:
        root = Path(root_dir) if root_dir else Path.home()
        if not root.exists():
            return {"error": f"目录不存在: {root_dir}"}
        
        results = []
        # 将通配符转换为正则
        regex_pattern = re.compile(
            ".*" + re.escape(pattern).replace(r"\*", ".*").replace(r"\?", ".") + ".*",
            re.IGNORECASE,
        )
        
        scanned = 0
        for entry in root.rglob("*"):
            if scanned >= 10000:  # 限制扫描量
                break
            scanned += 1
            try:
                if entry.is_file() and regex_pattern.search(entry.name):
                    try:
                        stat = entry.stat()
                        results.append({
                            "name": entry.name,
                            "path": str(entry),
                            "size": stat.st_size,
                            "modified": stat.st_mtime,
                        })
                    except (PermissionError, OSError):
                        pass
            except (PermissionError, OSError):
                continue
            
            if len(results) >= max_results:
                break
        
        return {
            "pattern": pattern,
            "root": str(root),
            "results": results,
            "total": len(results),
            "scanned": scanned,
        }
    except Exception as e:
        return {"error": f"文件搜索失败: {e}"}


# ========== 新工具：系统监控 ==========


async def _system_monitor() -> Dict[str, Any]:
    """系统实时监控：CPU、内存、磁盘、网络"""
    try:
        import psutil
        
        # CPU
        cpu_percent = psutil.cpu_percent(interval=0.5)
        cpu_per_core = psutil.cpu_percent(interval=0, percpu=True)
        cpu_freq = psutil.cpu_freq()
        
        # 内存
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()
        
        # 磁盘
        disks = []
        for part in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(part.mountpoint)
                disks.append({
                    "device": part.device,
                    "mount": part.mountpoint,
                    "fstype": part.fstype,
                    "total_gb": round(usage.total / 1024**3, 1),
                    "used_gb": round(usage.used / 1024**3, 1),
                    "free_gb": round(usage.free / 1024**3, 1),
                    "percent": usage.percent,
                })
            except (PermissionError, OSError):
                pass
        
        # 网络
        net = psutil.net_io_counters()
        
        # 进程数
        process_count = len(psutil.pids())
        
        return {
            "cpu": {
                "percent": cpu_percent,
                "per_core": cpu_per_core,
                "cores": len(cpu_per_core),
                "freq_mhz": round(cpu_freq.current, 1) if cpu_freq else None,
            },
            "memory": {
                "total_gb": round(mem.total / 1024**3, 1),
                "used_gb": round(mem.used / 1024**3, 1),
                "available_gb": round(mem.available / 1024**3, 1),
                "percent": mem.percent,
            },
            "swap": {
                "total_gb": round(swap.total / 1024**3, 1),
                "used_gb": round(swap.used / 1024**3, 1),
                "percent": swap.percent,
            },
            "disks": disks,
            "network": {
                "bytes_sent_mb": round(net.bytes_sent / 1024**2, 1),
                "bytes_recv_mb": round(net.bytes_recv / 1024**2, 1),
            },
            "processes": process_count,
            "boot_time": psutil.boot_time(),
        }
    except ImportError:
        return {"error": "psutil not available"}
    except Exception as e:
        return {"error": f"监控失败: {e}"}


# ========== 新工具：下载文件 ==========


async def _download_file(url: str, save_path: str = "", timeout: int = 60) -> Dict[str, Any]:
    """从 URL 下载文件到本地"""
    try:
        import httpx
        
        # 自动生成文件名
        if not save_path:
            filename = url.split("/")[-1].split("?")[0]
            if not filename:
                filename = "downloaded_file"
            save_path = str(Path.home() / "Downloads" / filename)
        
        save = Path(save_path)
        save.parent.mkdir(parents=True, exist_ok=True)
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            async with client.stream("GET", url, headers=headers) as resp:
                if resp.status_code != 200:
                    return {"error": f"HTTP {resp.status_code}", "url": url}
                
                content_length = resp.headers.get("content-length")
                size = int(content_length) if content_length else 0
                
                if size > 500 * 1024 * 1024:  # 500MB 限制
                    return {"error": f"文件太大: {size / 1024**2:.0f}MB"}
                
                with open(save, "wb") as f:
                    async for chunk in resp.aiter_bytes():
                        f.write(chunk)
                
                actual_size = save.stat().st_size
                return {
                    "ok": True,
                    "url": url,
                    "path": str(save),
                    "size_bytes": actual_size,
                    "size_mb": round(actual_size / 1024**2, 1),
                }
    except Exception as e:
        return {"error": f"下载失败: {e}"}


# ========== 桌面自动化工具执行函数 ==========

async def _mouse_click(x: int, y: int, button: str = "left", clicks: int = 1) -> Dict[str, Any]:
    """鼠标点击"""
    try:
        import pyautogui
        pyautogui.FAILSAFE = False
        btn = button.lower()
        pyautogui.click(x=x, y=y, button=btn, clicks=clicks)
        return {"ok": True, "x": x, "y": y, "button": btn, "clicks": clicks}
    except ImportError:
        # 回退：用 ctypes 调用 Windows API
        try:
            import ctypes
            from ctypes import wintypes
            # 移动鼠标
            ctypes.windll.user32.SetCursorPos(x, y)
            # 模拟点击
            btn_map = {"left": 0x0001, "right": 0x0008, "middle": 0x0020}
            btn_down = btn_map.get(button, 0x0001)
            btn_up = btn_down << 1
            for _ in range(clicks):
                ctypes.windll.user32.mouse_event(btn_down, 0, 0, 0, 0)
                ctypes.windll.user32.mouse_event(btn_up, 0, 0, 0, 0)
            return {"ok": True, "x": x, "y": y, "button": button, "clicks": clicks, "fallback": "ctypes"}
        except Exception as e2:
            return {"error": f"鼠标点击失败: {e2}"}
    except Exception as e:
        return {"error": f"鼠标点击失败: {e}"}


async def _mouse_move(x: int, y: int, duration: float = 0.5) -> Dict[str, Any]:
    """移动鼠标"""
    try:
        import pyautogui
        pyautogui.FAILSAFE = False
        pyautogui.moveTo(x, y, duration=duration)
        return {"ok": True, "x": x, "y": y, "duration": duration}
    except ImportError:
        try:
            import ctypes
            ctypes.windll.user32.SetCursorPos(x, y)
            return {"ok": True, "x": x, "y": y, "fallback": "ctypes"}
        except Exception as e2:
            return {"error": f"鼠标移动失败: {e2}"}
    except Exception as e:
        return {"error": f"鼠标移动失败: {e}"}


async def _mouse_drag(start_x: int, start_y: int, end_x: int, end_y: int, duration: float = 0.5) -> Dict[str, Any]:
    """鼠标拖拽"""
    try:
        import pyautogui
        pyautogui.FAILSAFE = False
        pyautogui.moveTo(start_x, start_y)
        pyautogui.drag(end_x - start_x, end_y - start_y, duration=duration)
        return {"ok": True, "start": [start_x, start_y], "end": [end_x, end_y]}
    except ImportError:
        try:
            import ctypes
            ctypes.windll.user32.SetCursorPos(start_x, start_y)
            ctypes.windll.user32.mouse_event(0x0002, 0, 0, 0, 0)  # left down
            import time
            steps = max(1, int(duration / 0.01))
            for i in range(1, steps + 1):
                cx = start_x + (end_x - start_x) * i // steps
                cy = start_y + (end_y - start_y) * i // steps
                ctypes.windll.user32.SetCursorPos(cx, cy)
                time.sleep(0.01)
            ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)  # left up
            return {"ok": True, "start": [start_x, start_y], "end": [end_x, end_y], "fallback": "ctypes"}
        except Exception as e2:
            return {"error": f"鼠标拖拽失败: {e2}"}
    except Exception as e:
        return {"error": f"鼠标拖拽失败: {e}"}


async def _keyboard_type(text: str, interval: float = 0.05) -> Dict[str, Any]:
    """键盘输入文本"""
    try:
        import pyautogui
        pyautogui.FAILSAFE = False
        pyautogui.write(text, interval=interval)
        return {"ok": True, "length": len(text), "interval": interval}
    except ImportError:
        try:
            import ctypes
            for ch in text:
                ctypes.windll.user32.keybd_event(ord(ch), 0, 0, 0)
                ctypes.windll.user32.keybd_event(ord(ch), 0, 2, 0)
                if interval > 0:
                    import time
                    time.sleep(interval)
            return {"ok": True, "length": len(text), "fallback": "ctypes"}
        except Exception as e2:
            return {"error": f"键盘输入失败: {e2}"}
    except Exception as e:
        return {"error": f"键盘输入失败: {e}"}


async def _keyboard_press(keys: str) -> Dict[str, Any]:
    """模拟键盘快捷键"""
    try:
        import pyautogui
        pyautogui.FAILSAFE = False
        key_list = [k.strip().lower() for k in keys.split("+")]
        pyautogui.hotkey(*key_list)
        return {"ok": True, "keys": keys}
    except ImportError:
        try:
            import ctypes
            # Windows Virtual-Key codes
            vk_map = {
                "ctrl": 0x11, "alt": 0x12, "shift": 0x10, "win": 0x5B,
                "tab": 0x09, "enter": 0x0D, "esc": 0x1B, "space": 0x20,
                "backspace": 0x08, "delete": 0x2E, "up": 0x26, "down": 0x28,
                "left": 0x25, "right": 0x27, "home": 0x24, "end": 0x23,
                "pageup": 0x21, "pagedown": 0x22, "f1": 0x70, "f2": 0x71,
                "f3": 0x72, "f4": 0x73, "f5": 0x74, "f6": 0x75,
                "f7": 0x76, "f8": 0x77, "f9": 0x78, "f10": 0x79,
                "f11": 0x7A, "f12": 0x7B,
            }
            key_list = [k.strip().lower() for k in keys.split("+")]
            vk_codes = []
            for k in key_list:
                if k in vk_map:
                    vk_codes.append(vk_map[k])
                elif len(k) == 1:
                    vk_codes.append(ord(k.upper()))
                else:
                    vk_codes.append(ord(k[0].upper()))
            # 按下所有键
            for vk in vk_codes:
                ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
            # 释放所有键（逆序）
            for vk in reversed(vk_codes):
                ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
            return {"ok": True, "keys": keys, "fallback": "ctypes"}
        except Exception as e2:
            return {"error": f"快捷键失败: {e2}"}
    except Exception as e:
        return {"error": f"快捷键失败: {e}"}


async def _window_list(filter: str = "") -> Dict[str, Any]:
    """列出窗口"""
    try:
        import win32gui
        import win32con
        
        windows = []
        
        def enum_callback(hwnd, results):
            if not win32gui.IsWindowVisible(hwnd):
                return
            title = win32gui.GetWindowText(hwnd)
            if not title:
                return
            if filter and filter.lower() not in title.lower():
                return
            rect = win32gui.GetWindowRect(hwnd)
            windows.append({
                "hwnd": hwnd,
                "title": title,
                "class": win32gui.GetClassName(hwnd),
                "x": rect[0], "y": rect[1],
                "width": rect[2] - rect[0],
                "height": rect[3] - rect[1],
            })
        
        win32gui.EnumWindows(enum_callback, None)
        return {"windows": windows, "total": len(windows)}
    except ImportError:
        try:
            import subprocess
            result = subprocess.run(
                ["powershell", "-Command",
                 "Get-Process | Where-Object {$_.MainWindowTitle -ne ''} | "
                 "Select-Object Id, ProcessName, MainWindowTitle, @{N='X';E={$_.MainWindowHandle}} | "
                 "ConvertTo-Json"],
                capture_output=True, text=True, timeout=10
            )
            import json
            data = json.loads(result.stdout) if result.stdout.strip() else []
            if not isinstance(data, list):
                data = [data]
            windows = []
            for p in data:
                if isinstance(p, dict) and p.get("MainWindowTitle"):
                    windows.append({
                        "pid": p.get("Id"),
                        "title": p.get("MainWindowTitle"),
                        "process": p.get("ProcessName"),
                    })
            return {"windows": windows, "total": len(windows), "fallback": "powershell"}
        except Exception as e2:
            return {"error": f"窗口列表失败: {e2}"}
    except Exception as e:
        return {"error": f"窗口列表失败: {e}"}


async def _window_focus(title: str) -> Dict[str, Any]:
    """聚焦窗口"""
    try:
        import win32gui
        import win32con
        
        target = None
        
        def enum_callback(hwnd, _):
            nonlocal target
            if not win32gui.IsWindowVisible(hwnd):
                return
            win_title = win32gui.GetWindowText(hwnd)
            if title.lower() in win_title.lower():
                target = hwnd
        
        win32gui.EnumWindows(enum_callback, None)
        
        if target:
            win32gui.ShowWindow(target, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(target)
            win_title = win32gui.GetWindowText(target)
            return {"ok": True, "hwnd": target, "title": win_title}
        else:
            return {"error": f"未找到标题包含 '{title}' 的窗口"}
    except ImportError:
        try:
            import subprocess
            result = subprocess.run(
                ["powershell", "-Command",
                 f"(Get-Process | Where-Object {{$_.MainWindowTitle -like '*{title}*'}} | "
                 f"Select-Object -First 1).MainWindowHandle | "
                 f"ForEach-Object {{[void](Add-Type -Name W -PassThru -MemberDefinition '[DllImport(\"user32.dll\")]public static extern bool ShowWindowAsync(IntPtr hWnd, int nCmdShow); [DllImport(\"user32.dll\")]public static extern bool SetForegroundWindow(IntPtr hWnd);' -ErrorAction SilentlyContinue); [W]::ShowWindowAsync($_, 9); [W]::SetForegroundWindow($_); Write-Output 'ok'}}"],
                capture_output=True, text=True, timeout=10
            )
            return {"ok": True, "title": title, "fallback": "powershell"}
        except Exception as e2:
            return {"error": f"窗口聚焦失败: {e2}"}
    except Exception as e:
        return {"error": f"窗口聚焦失败: {e}"}


async def _window_resize(title: str, x: int, y: int, width: int, height: int) -> Dict[str, Any]:
    """调整窗口位置大小"""
    try:
        import win32gui
        import win32con
        
        target = None
        
        def enum_callback(hwnd, _):
            nonlocal target
            if not win32gui.IsWindowVisible(hwnd):
                return
            win_title = win32gui.GetWindowText(hwnd)
            if title.lower() in win_title.lower():
                target = hwnd
        
        win32gui.EnumWindows(enum_callback, None)
        
        if target:
            win32gui.SetWindowPos(target, 0, x, y, width, height, win32con.SWP_NOZORDER)
            win_title = win32gui.GetWindowText(target)
            return {"ok": True, "hwnd": target, "title": win_title, "x": x, "y": y, "width": width, "height": height}
        else:
            return {"error": f"未找到标题包含 '{title}' 的窗口"}
    except ImportError:
        return {"error": "窗口调整需要 pywin32 库"}
    except Exception as e:
        return {"error": f"窗口调整失败: {e}"}


async def _screen_ocr(x: int = 0, y: int = 0, width: int = 0, height: int = 0, language: str = "chi_sim+eng") -> Dict[str, Any]:
    """屏幕 OCR 识别"""
    try:
        from PIL import Image, ImageGrab
        import pytesseract
        
        if width > 0 and height > 0:
            bbox = (x, y, x + width, y + height)
        else:
            bbox = None  # 全屏
        
        screenshot = ImageGrab.grab(bbox=bbox)
        
        # Tesseract 语言参数
        lang_map = {
            "chi_sim": "chi_sim",
            "eng": "eng",
            "chi_sim+eng": "chi_sim+eng",
        }
        tesseract_lang = lang_map.get(language, "chi_sim+eng")
        
        text = pytesseract.image_to_string(screenshot, lang=tesseract_lang)
        
        # 保存截图供调试
        debug_path = Path(tempfile.gettempdir()) / "lynx_ocr_debug.png"
        screenshot.save(str(debug_path))
        
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        return {
            "ok": True,
            "text": text.strip(),
            "lines": lines,
            "line_count": len(lines),
            "char_count": len(text.strip()),
            "region": {"x": x, "y": y, "width": width or screenshot.width, "height": height or screenshot.height},
            "debug_image": str(debug_path),
        }
    except ImportError as e:
        missing = str(e)
        if "PIL" in missing or "Image" in missing:
            return {"error": "需要 Pillow 库: pip install Pillow"}
        elif "tesseract" in missing:
            return {"error": "需要 pytesseract 库: pip install pytesseract"}
        return {"error": f"OCR 依赖缺失: {missing}"}
    except Exception as e:
        return {"error": f"OCR 识别失败: {e}"}


async def _screen_locate(image_path: str, confidence: float = 0.8) -> Dict[str, Any]:
    """在屏幕上查找图片位置"""
    try:
        import pyautogui
        pyautogui.FAILSAFE = False
        
        img = Path(image_path)
        if not img.exists():
            return {"error": f"图片文件不存在: {image_path}"}
        
        location = pyautogui.locateOnScreen(str(img), confidence=confidence)
        if location:
            center = pyautogui.center(location)
            return {
                "ok": True,
                "found": True,
                "left": location.left,
                "top": location.top,
                "width": location.width,
                "height": location.height,
                "center_x": int(center.x),
                "center_y": int(center.y),
            }
        else:
            return {"ok": True, "found": False, "message": "未在屏幕上找到匹配图片"}
    except ImportError:
        return {"error": "需要 pyautogui 库: pip install pyautogui"}
    except Exception as e:
        return {"error": f"图片定位失败: {e}"}


async def _scroll(clicks: int = -3, x: int = 0, y: int = 0) -> Dict[str, Any]:
    """滚动鼠标滚轮"""
    try:
        import pyautogui
        pyautogui.FAILSAFE = False
        if x > 0 and y > 0:
            pyautogui.moveTo(x, y)
        pyautogui.scroll(clicks)
        return {"ok": True, "clicks": clicks}
    except ImportError:
        try:
            import ctypes
            if x > 0 and y > 0:
                ctypes.windll.user32.SetCursorPos(x, y)
            # 滚轮：正数向上，负数向下
            ctypes.windll.user32.mouse_event(0x0800, 0, 0, clicks * 120, 0)
            return {"ok": True, "clicks": clicks, "fallback": "ctypes"}
        except Exception as e2:
            return {"error": f"滚动失败: {e2}"}
    except Exception as e:
        return {"error": f"滚动失败: {e}"}


# ========== Router ==========

TOOL_ROUTER = {
    "execute_command": _execute_command,
    "read_file": _read_file,
    "write_file": _write_file,
    "list_directory": _list_directory,
    "get_system_info": _get_system_info,
    "list_processes": _list_processes,
    "take_screenshot": _take_screenshot,
    "get_clipboard": _get_clipboard,
    "set_clipboard": _set_clipboard,
    "open_file_or_app": _open_file_or_app,
    # 新工具
    "web_search": _web_search,
    "searxng_search": _searxng_search,
    "web_fetch": _web_fetch,
    "browser_navigate": _browser_navigate,
    "browser_snapshot": _browser_snapshot,
    "browser_click": _browser_click,
    "browser_type": _browser_type,
    "browser_evaluate": _browser_evaluate,
    "kill_process": _kill_process,
    "start_process": _start_process,
    "search_files": _search_files,
    "system_monitor": _system_monitor,
    "download_file": _download_file,
    # 桌面自动化工具
    "mouse_click": _mouse_click,
    "mouse_move": _mouse_move,
    "mouse_drag": _mouse_drag,
    "keyboard_type": _keyboard_type,
    "keyboard_press": _keyboard_press,
    "window_list": _window_list,
    "window_focus": _window_focus,
    "window_resize": _window_resize,
    "screen_ocr": _screen_ocr,
    "screen_locate": _screen_locate,
    "scroll": _scroll,
}


async def execute_tool_call(tool_name: str, arguments: dict) -> Dict[str, Any]:
    """执行工具调用，返回结果"""
    executor = TOOL_ROUTER.get(tool_name)
    if not executor:
        return {"error": f"未知工具: {tool_name}"}
    try:
        result = await executor(**arguments)
        return result
    except Exception as e:
        return {"error": f"工具执行失败: {e}"}


def get_tool_definitions() -> List[Dict]:
    """获取工具定义列表"""
    return TOOL_DEFINITIONS
