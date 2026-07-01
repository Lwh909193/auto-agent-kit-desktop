"""System API routes — 电脑操作功能

提供本地系统操作能力：命令执行、文件管理、系统监控、进程管理
"""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional, List
import asyncio
import os
import platform
import psutil
import subprocess
import json
import time
import shutil
from pathlib import Path

router = APIRouter(prefix="/api/system", tags=["system"])

# 导入工具定义和执行器
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from app.core.system_tools import TOOL_DEFINITIONS, execute_tool_call


class ExecCommand(BaseModel):
    command: str
    timeout: int = 30
    workdir: Optional[str] = None


class FileRead(BaseModel):
    path: str
    encoding: str = "utf-8"
    max_bytes: int = 1024 * 100  # 100KB


class FileWrite(BaseModel):
    path: str
    content: str
    encoding: str = "utf-8"


class FileList(BaseModel):
    path: str
    pattern: Optional[str] = None


class ProcessAction(BaseModel):
    pid: int
    action: str  # kill, suspend, resume


# ========== 系统信息 ==========

@router.get("/info")
async def system_info():
    """获取系统基本信息"""
    try:
        import psutil
        cpu_percent = psutil.cpu_percent(interval=0.5)
        cpu_count = psutil.cpu_count()
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        boot_time = psutil.boot_time()
        return {
            "os": platform.system(),
            "os_version": platform.version(),
            "hostname": platform.node(),
            "architecture": platform.machine(),
            "cpu_percent": cpu_percent,
            "cpu_count": cpu_count,
            "memory_total_mb": round(memory.total / 1024 / 1024, 1),
            "memory_used_mb": round(memory.used / 1024 / 1024, 1),
            "memory_percent": memory.percent,
            "disk_total_gb": round(disk.total / 1024 / 1024 / 1024, 1),
            "disk_used_gb": round(disk.used / 1024 / 1024 / 1024, 1),
            "disk_percent": disk.percent,
            "boot_time": boot_time,
            "uptime_hours": round((time.time() - boot_time) / 3600, 1),
            "python_version": platform.python_version(),
        }
    except ImportError:
        return {
            "os": platform.system(),
            "os_version": platform.version(),
            "hostname": platform.node(),
            "architecture": platform.machine(),
            "note": "psutil not available, limited info",
        }


# ========== 进程管理 ==========

@router.get("/processes")
async def list_processes(sort_by: str = "cpu", limit: int = 50):
    """列出系统进程"""
    try:
        import psutil
        processes = []
        for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status", "create_time"]):
            try:
                pinfo = proc.info
                processes.append({
                    "pid": pinfo["pid"],
                    "name": pinfo["name"],
                    "cpu_percent": pinfo["cpu_percent"] or 0,
                    "memory_percent": round(pinfo["memory_percent"] or 0, 2),
                    "status": pinfo["status"],
                    "created_at": pinfo["create_time"],
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        if sort_by == "cpu":
            processes.sort(key=lambda p: p["cpu_percent"], reverse=True)
        elif sort_by == "memory":
            processes.sort(key=lambda p: p["memory_percent"], reverse=True)
        elif sort_by == "name":
            processes.sort(key=lambda p: p["name"].lower())

        return {"processes": processes[:limit], "total": len(processes)}
    except ImportError:
        return {"processes": [], "total": 0, "note": "psutil not available"}


@router.post("/processes/action")
async def process_action(req: ProcessAction):
    """进程操作：kill / suspend / resume"""
    try:
        import psutil
        proc = psutil.Process(req.pid)
        if req.action == "kill":
            proc.kill()
            return {"ok": True, "action": "killed", "pid": req.pid}
        elif req.action == "suspend":
            proc.suspend()
            return {"ok": True, "action": "suspended", "pid": req.pid}
        elif req.action == "resume":
            proc.resume()
            return {"ok": True, "action": "resumed", "pid": req.pid}
        else:
            raise HTTPException(400, f"Unknown action: {req.action}")
    except ImportError:
        raise HTTPException(500, "psutil not available")
    except psutil.NoSuchProcess:
        raise HTTPException(404, f"Process {req.pid} not found")
    except psutil.AccessDenied:
        raise HTTPException(403, f"Access denied to process {req.pid}")


# ========== 命令执行 ==========

@router.post("/exec")
async def execute_command(req: ExecCommand):
    """执行系统命令（安全沙箱）"""
    # 安全检查：禁止的危险命令
    dangerous = ["rm -rf /", "format ", "del /f /s", "rd /s /q"]
    for d in dangerous:
        if d.lower() in req.command.lower():
            raise HTTPException(403, f"Command blocked for safety: contains dangerous pattern")

    try:
        result = subprocess.run(
            req.command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=req.timeout,
            cwd=req.workdir or None,
        )
        return {
            "returncode": result.returncode,
            "stdout": result.stdout[:5000],
            "stderr": result.stderr[:2000],
            "success": result.returncode == 0,
        }
    except subprocess.TimeoutExpired:
        return {"returncode": -1, "stdout": "", "stderr": "Command timed out", "success": False}
    except Exception as e:
        return {"returncode": -1, "stdout": "", "stderr": str(e), "success": False}


# ========== 文件操作 ==========

@router.post("/file/read")
async def read_file(req: FileRead):
    """读取文件内容"""
    path = Path(req.path)
    if not path.exists():
        raise HTTPException(404, f"File not found: {req.path}")
    if not path.is_file():
        raise HTTPException(400, f"Not a file: {req.path}")
    try:
        content = path.read_text(encoding=req.encoding, errors="replace")
        if len(content) > req.max_bytes:
            content = content[:req.max_bytes] + "\n\n... [truncated]"
        return {
            "path": str(path),
            "size": path.stat().st_size,
            "content": content,
            "truncated": path.stat().st_size > req.max_bytes,
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to read file: {e}")


@router.post("/file/write")
async def write_file(req: FileWrite):
    """写入文件"""
    path = Path(req.path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(req.content, encoding=req.encoding)
        return {"ok": True, "path": str(path), "size": path.stat().st_size}
    except Exception as e:
        raise HTTPException(500, f"Failed to write file: {e}")


@router.post("/file/list")
async def list_directory(req: FileList):
    """列出目录内容"""
    path = Path(req.path)
    if not path.exists():
        raise HTTPException(404, f"Path not found: {req.path}")
    if not path.is_dir():
        raise HTTPException(400, f"Not a directory: {req.path}")

    items = []
    try:
        for entry in path.iterdir():
            try:
                stat = entry.stat()
                items.append({
                    "name": entry.name,
                    "path": str(entry),
                    "is_dir": entry.is_dir(),
                    "size": stat.st_size if entry.is_file() else 0,
                    "modified": stat.st_mtime,
                })
            except (PermissionError, OSError):
                items.append({
                    "name": entry.name,
                    "path": str(entry),
                    "is_dir": entry.is_dir(),
                    "size": 0,
                    "modified": 0,
                })
    except PermissionError:
        raise HTTPException(403, f"Permission denied: {req.path}")

    # Sort: dirs first, then by name
    items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))

    # Apply pattern filter
    if req.pattern:
        import fnmatch
        items = [i for i in items if fnmatch.fnmatch(i["name"], req.pattern)]

    return {"path": str(path), "items": items, "total": len(items)}


@router.post("/file/delete")
async def delete_file(request: Request):
    """删除文件或空目录"""
    body = await request.json()
    path = Path(body.get("path", ""))
    if not path.exists():
        raise HTTPException(404, f"Path not found: {body.get('path')}")
    try:
        if path.is_dir():
            path.rmdir()  # Only empty dirs
        else:
            path.unlink()
        return {"ok": True, "path": str(path)}
    except OSError as e:
        raise HTTPException(500, f"Failed to delete: {e}")


# ========== 应用启动 ==========

class AppOpen(BaseModel):
    path: str
    args: Optional[str] = None


@router.post("/open")
async def open_app(req: AppOpen):
    """打开文件/文件夹/应用"""
    try:
        path = Path(req.path)
        if not path.exists():
            raise HTTPException(404, f"Path not found: {req.path}")

        if platform.system() == "Windows":
            os.startfile(str(path))
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])

        return {"ok": True, "opened": str(path)}
    except Exception as e:
        raise HTTPException(500, f"Failed to open: {e}")


# ========== 剪贴板 ==========

@router.get("/clipboard")
async def get_clipboard():
    """获取剪贴板内容"""
    try:
        import pyperclip
        return {"content": pyperclip.paste()}
    except ImportError:
        # Fallback: use platform-specific command
        if platform.system() == "Windows":
            result = subprocess.run(["powershell", "-Command", "Get-Clipboard"], capture_output=True, text=True, timeout=5)
            return {"content": result.stdout.strip()}
        return {"content": "", "note": "clipboard access not available"}


@router.post("/clipboard")
async def set_clipboard(request: Request):
    """设置剪贴板内容"""
    body = await request.json()
    text = body.get("content", "")
    try:
        import pyperclip
        pyperclip.copy(text)
        return {"ok": True}
    except ImportError:
        if platform.system() == "Windows":
            safe_text = text.replace("'", "''")
            subprocess.run(
                ["powershell", "-Command", "Set-Clipboard -Value '" + safe_text + "'"],
                capture_output=True, timeout=5
            )
            return {"ok": True}
        return {"ok": False, "note": "clipboard access not available"}


# ========== 截图 ==========

@router.post("/screenshot")
async def take_screenshot():
    """截取屏幕截图"""
    try:
        import pyautogui
        import tempfile
        screenshot = pyautogui.screenshot()
        tmp_path = os.path.join(tempfile.gettempdir(), f"screenshot_{int(time.time())}.png")
        screenshot.save(tmp_path)
        return {"ok": True, "path": tmp_path, "size": os.path.getsize(tmp_path)}
    except ImportError:
        raise HTTPException(500, "pyautogui not available, install with: pip install pyautogui")
    except Exception as e:
        raise HTTPException(500, f"Screenshot failed: {e}")


# ========== 工具列表与执行 ==========


@router.get("/tools")
async def list_tools():
    """列出所有可用工具"""
    return {
        "tools": [
            {
                "name": t["function"]["name"],
                "description": t["function"]["description"],
                "parameters": t["function"].get("parameters", {}),
            }
            for t in TOOL_DEFINITIONS
        ],
        "total": len(TOOL_DEFINITIONS),
    }


class ToolExecute(BaseModel):
    name: str
    args: dict = {}


@router.post("/tools/execute")
async def execute_tool(req: ToolExecute):
    """执行指定工具"""
    try:
        result = await execute_tool_call(req.name, req.args)
        return {"ok": True, "name": req.name, "result": result}
    except Exception as e:
        return {"ok": False, "name": req.name, "error": str(e)}


# ========== 环境变量 ==========

@router.get("/env")
async def get_env():
    """获取环境变量（安全过滤）"""
    safe_vars = [
        "PATH", "HOME", "USERPROFILE", "TEMP", "TMP",
        "COMPUTERNAME", "USERNAME", "OS", "PROCESSOR_ARCHITECTURE",
        "NUMBER_OF_PROCESSORS",
    ]
    result = {}
    for key in safe_vars:
        if key in os.environ:
            result[key] = os.environ[key]
    return result
