"""桌面自动化 API — 让灵犀像人一样操作电脑"""

import asyncio
import json
import base64
import io
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.system_tools import (
    _mouse_click, _mouse_move, _mouse_drag,
    _keyboard_type, _keyboard_press,
    _window_list, _window_focus, _window_resize,
    _screen_ocr, _screen_locate, _scroll,
    _take_screenshot,
)

router = APIRouter(prefix="/api/desktop", tags=["desktop"])


# ========== 请求模型 ==========

class MouseClickRequest(BaseModel):
    x: int
    y: int
    button: str = "left"
    clicks: int = 1

class MouseMoveRequest(BaseModel):
    x: int
    y: int
    duration: float = 0.5

class MouseDragRequest(BaseModel):
    start_x: int
    start_y: int
    end_x: int
    end_y: int
    duration: float = 0.5

class KeyboardTypeRequest(BaseModel):
    text: str
    interval: float = 0.05

class KeyboardPressRequest(BaseModel):
    keys: str

class WindowFocusRequest(BaseModel):
    title: str

class WindowResizeRequest(BaseModel):
    title: str
    x: int
    y: int
    width: int
    height: int

class OcrRequest(BaseModel):
    x: int = 0
    y: int = 0
    width: int = 0
    height: int = 0
    language: str = "chi_sim+eng"

class LocateRequest(BaseModel):
    image_path: str
    confidence: float = 0.8

class ScrollRequest(BaseModel):
    clicks: int = -3
    x: int = 0
    y: int = 0

class ScreenshotRequest(BaseModel):
    x: int = 0
    y: int = 0
    width: int = 0
    height: int = 0


# ========== API 端点 ==========

@router.post("/mouse/click")
async def api_mouse_click(req: MouseClickRequest):
    """鼠标点击"""
    result = await _mouse_click(req.x, req.y, req.button, req.clicks)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.post("/mouse/move")
async def api_mouse_move(req: MouseMoveRequest):
    """鼠标移动"""
    result = await _mouse_move(req.x, req.y, req.duration)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.post("/mouse/drag")
async def api_mouse_drag(req: MouseDragRequest):
    """鼠标拖拽"""
    result = await _mouse_drag(req.start_x, req.start_y, req.end_x, req.end_y, req.duration)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.post("/keyboard/type")
async def api_keyboard_type(req: KeyboardTypeRequest):
    """键盘输入"""
    result = await _keyboard_type(req.text, req.interval)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.post("/keyboard/press")
async def api_keyboard_press(req: KeyboardPressRequest):
    """键盘快捷键"""
    result = await _keyboard_press(req.keys)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.get("/windows")
async def api_window_list(filter: str = ""):
    """列出窗口"""
    result = await _window_list(filter)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.post("/windows/focus")
async def api_window_focus(req: WindowFocusRequest):
    """聚焦窗口"""
    result = await _window_focus(req.title)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.post("/windows/resize")
async def api_window_resize(req: WindowResizeRequest):
    """调整窗口"""
    result = await _window_resize(req.title, req.x, req.y, req.width, req.height)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.post("/ocr")
async def api_screen_ocr(req: OcrRequest):
    """屏幕 OCR"""
    result = await _screen_ocr(req.x, req.y, req.width, req.height, req.language)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.post("/locate")
async def api_screen_locate(req: LocateRequest):
    """查找图片位置"""
    result = await _screen_locate(req.image_path, req.confidence)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.post("/scroll")
async def api_scroll(req: ScrollRequest):
    """滚动滚轮"""
    result = await _scroll(req.clicks, req.x, req.y)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.post("/screenshot")
async def api_screenshot(req: ScreenshotRequest):
    """截图并返回 base64"""
    kwargs = {}
    if req.width > 0 and req.height > 0:
        kwargs["region"] = (req.x, req.y, req.width, req.height)
    result = await _take_screenshot(**kwargs)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result

@router.get("/tools")
async def api_get_tools():
    """获取所有桌面自动化工具定义"""
    from app.core.system_tools import TOOL_DEFINITIONS
    desktop_tools = [t for t in TOOL_DEFINITIONS if t["function"]["name"] in [
        "mouse_click", "mouse_move", "mouse_drag",
        "keyboard_type", "keyboard_press",
        "window_list", "window_focus", "window_resize",
        "screen_ocr", "screen_locate", "scroll",
    ]]
    return {"tools": desktop_tools, "total": len(desktop_tools)}
