"""
浏览器自动化 API — Playwright 驱动

提供 REST API 接口，让前端和 AI Agent 可以直接操控浏览器。
"""
import json
import logging
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/browser", tags=["browser"])


class NavigateRequest(BaseModel):
    url: str


class ClickRequest(BaseModel):
    selector: str


class TypeRequest(BaseModel):
    selector: str
    text: str
    clear_first: bool = True


class GetContentRequest(BaseModel):
    selector: str = ""


class ScreenshotRequest(BaseModel):
    full_page: bool = False


class EvaluateRequest(BaseModel):
    script: str


class NewTabRequest(BaseModel):
    url: str = "about:blank"


class SwitchTabRequest(BaseModel):
    index: int


class WaitForRequest(BaseModel):
    selector: str
    timeout: int = 10000


class SelectOptionRequest(BaseModel):
    selector: str
    value: str


class HoverRequest(BaseModel):
    selector: str


class PressKeyRequest(BaseModel):
    key: str


class ScrollRequest(BaseModel):
    delta_x: int = 0
    delta_y: int = 300


@router.get("/status")
async def get_status(request: Request):
    """获取浏览器状态"""
    agent = request.app.state.browser_agent
    return agent.get_status()


@router.post("/start")
async def start_browser(request: Request):
    """启动浏览器"""
    agent = request.app.state.browser_agent
    import traceback
    try:
        success = await agent._ensure_browser()
        if not success:
            raise HTTPException(status_code=500, detail="启动浏览器失败")
        return {"status": "started", "headless": agent._headless}
    except Exception as e:
        logger.error(f"启动浏览器异常: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"启动浏览器失败: {e}")


@router.post("/stop")
async def stop_browser(request: Request):
    """关闭浏览器"""
    agent = request.app.state.browser_agent
    await agent.close()
    return {"status": "stopped"}


@router.post("/navigate")
async def navigate(req: NavigateRequest, request: Request):
    """导航到 URL"""
    result = await request.app.state.browser_agent.navigate(req.url)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/click")
async def click_element(req: ClickRequest, request: Request):
    """点击元素"""
    result = await request.app.state.browser_agent.click(req.selector)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/type")
async def type_text(req: TypeRequest, request: Request):
    """输入文字"""
    result = await request.app.state.browser_agent.type_text(
        req.selector, req.text, req.clear_first
    )
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/get-text")
async def get_text(req: GetContentRequest, request: Request):
    """获取页面文本"""
    result = await request.app.state.browser_agent.get_text(req.selector)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/get-html")
async def get_html(req: GetContentRequest, request: Request):
    """获取页面 HTML"""
    result = await request.app.state.browser_agent.get_html(req.selector)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/screenshot")
async def screenshot(req: ScreenshotRequest, request: Request):
    """截图（返回 base64）"""
    result = await request.app.state.browser_agent.screenshot(req.full_page)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/evaluate")
async def evaluate(req: EvaluateRequest, request: Request):
    """执行 JavaScript"""
    result = await request.app.state.browser_agent.evaluate(req.script)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.get("/url")
async def get_url(request: Request):
    """获取当前 URL"""
    result = await request.app.state.browser_agent.get_url()
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/back")
async def go_back(request: Request):
    """后退"""
    result = await request.app.state.browser_agent.go_back()
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/forward")
async def go_forward(request: Request):
    """前进"""
    result = await request.app.state.browser_agent.go_forward()
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/refresh")
async def refresh(request: Request):
    """刷新"""
    result = await request.app.state.browser_agent.refresh()
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/new-tab")
async def new_tab(req: NewTabRequest, request: Request):
    """新标签页"""
    result = await request.app.state.browser_agent.new_tab(req.url)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/close-tab")
async def close_tab(request: Request):
    """关闭当前标签页"""
    result = await request.app.state.browser_agent.close_tab()
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.get("/tabs")
async def list_tabs(request: Request):
    """列出所有标签页"""
    result = await request.app.state.browser_agent.list_tabs()
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/switch-tab")
async def switch_tab(req: SwitchTabRequest, request: Request):
    """切换标签页"""
    result = await request.app.state.browser_agent.switch_tab(req.index)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/wait-for")
async def wait_for(req: WaitForRequest, request: Request):
    """等待元素出现"""
    result = await request.app.state.browser_agent.wait_for_selector(req.selector, req.timeout)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/select")
async def select_option(req: SelectOptionRequest, request: Request):
    """选择下拉框"""
    result = await request.app.state.browser_agent.select_option(req.selector, req.value)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/hover")
async def hover_element(req: HoverRequest, request: Request):
    """悬停"""
    result = await request.app.state.browser_agent.hover(req.selector)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/press-key")
async def press_key(req: PressKeyRequest, request: Request):
    """按键"""
    result = await request.app.state.browser_agent.press_key(req.key)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.post("/scroll")
async def scroll(req: ScrollRequest, request: Request):
    """滚动"""
    result = await request.app.state.browser_agent.scroll(req.delta_x, req.delta_y)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result


@router.get("/tool-definitions")
async def get_tool_definitions(request: Request):
    """获取 OpenAI function calling 格式的工具定义"""
    from app.core.browser_agent import BROWSER_TOOL_DEFINITIONS
    return {"definitions": BROWSER_TOOL_DEFINITIONS, "count": len(BROWSER_TOOL_DEFINITIONS)}


@router.post("/call")
async def call_tool(request: Request):
    """统一工具调用入口"""
    body = await request.json()
    name = body.get("name", "")
    args = body.get("arguments", {})
    result = await request.app.state.browser_agent.call_tool(name, args)
    if "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return result
