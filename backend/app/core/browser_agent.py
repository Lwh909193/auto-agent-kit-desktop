"""
浏览器自动化代理 — Playwright 驱动

替代截图 OCR 的浏览器 DOM 直接操作方案。
比 OCR 快 10 倍，精度高 100 倍。
"""
import asyncio
import json
import os
import base64
import logging
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# Playwright 浏览器工具定义（OpenAI function calling 格式）
BROWSER_TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "browser_navigate",
            "description": "导航到指定 URL，等待页面加载完成",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "完整 URL，例如 https://www.baidu.com"},
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_click",
            "description": "点击页面上的元素（通过 CSS 选择器定位）",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string", "description": "CSS 选择器，例如 '#search-button' 或 'button.submit'"},
                },
                "required": ["selector"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_type",
            "description": "在输入框中输入文字",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string", "description": "CSS 选择器定位输入框"},
                    "text": {"type": "string", "description": "要输入的文字"},
                    "clear_first": {"type": "boolean", "description": "是否先清空输入框", "default": True},
                },
                "required": ["selector", "text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_get_text",
            "description": "获取页面可见文本内容",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string", "description": "CSS 选择器，留空则获取整个页面文本"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_get_html",
            "description": "获取页面 HTML 内容",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string", "description": "CSS 选择器，留空则获取整个页面 HTML"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_screenshot",
            "description": "截取当前页面截图（返回 base64）",
            "parameters": {
                "type": "object",
                "properties": {
                    "full_page": {"type": "boolean", "description": "是否截取整页（含滚动部分）", "default": False},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_evaluate",
            "description": "在浏览器中执行 JavaScript 代码",
            "parameters": {
                "type": "object",
                "properties": {
                    "script": {"type": "string", "description": "要执行的 JavaScript 代码"},
                },
                "required": ["script"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_get_url",
            "description": "获取当前页面 URL",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_go_back",
            "description": "浏览器后退",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_go_forward",
            "description": "浏览器前进",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_refresh",
            "description": "刷新当前页面",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_new_tab",
            "description": "打开新标签页并导航到 URL",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "新标签页的 URL"},
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_close_tab",
            "description": "关闭当前标签页",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_list_tabs",
            "description": "列出所有打开的标签页",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_switch_tab",
            "description": "切换到指定标签页",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer", "description": "标签页索引（从 0 开始）"},
                },
                "required": ["index"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_wait_for_selector",
            "description": "等待页面元素出现",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string", "description": "CSS 选择器"},
                    "timeout": {"type": "integer", "description": "超时毫秒", "default": 10000},
                },
                "required": ["selector"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_select_option",
            "description": "选择下拉框选项",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string", "description": "下拉框 CSS 选择器"},
                    "value": {"type": "string", "description": "选项值"},
                },
                "required": ["selector", "value"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_hover",
            "description": "悬停在元素上",
            "parameters": {
                "type": "object",
                "properties": {
                    "selector": {"type": "string", "description": "CSS 选择器"},
                },
                "required": ["selector"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_press_key",
            "description": "按下键盘按键",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {"type": "string", "description": "按键名，例如 'Enter', 'Escape', 'Tab', 'ArrowDown'"},
                },
                "required": ["key"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "browser_scroll",
            "description": "滚动页面",
            "parameters": {
                "type": "object",
                "properties": {
                    "delta_x": {"type": "integer", "description": "水平滚动像素", "default": 0},
                    "delta_y": {"type": "integer", "description": "垂直滚动像素", "default": 300},
                },
                "required": [],
            },
        },
    },
]


class BrowserAgent:
    """Playwright 浏览器自动化代理"""

    def __init__(self):
        self._browser = None
        self._context = None
        self._page = None
        self._playwright = None
        self._headless = False  # 默认有头模式，用户可见

    async def _ensure_browser(self):
        """确保浏览器已启动"""
        if self._browser and self._browser.is_connected():
            return True

        try:
            import traceback
            logger.info("正在启动 Playwright 浏览器...")
            from playwright.async_api import async_playwright
            logger.info("async_playwright 导入成功")
            self._playwright = await async_playwright().start()
            logger.info("playwright 引擎启动成功")
            self._browser = await self._playwright.chromium.launch(
                headless=self._headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-gpu",
                ],
            )
            logger.info("Chromium 浏览器启动成功")
            self._context = await self._browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/148.0.0.0 Safari/537.36"
                ),
            )
            self._page = await self._context.new_page()
            logger.info("Playwright 浏览器已启动")
            return True
        except Exception as e:
            logger.error(f"启动 Playwright 浏览器失败: {e}")
            logger.error(traceback.format_exc())
            return False

    async def _ensure_page(self):
        """确保有活动页面"""
        if not self._page:
            if not await self._ensure_browser():
                return False
        return True

    async def navigate(self, url: str) -> dict:
        """导航到 URL"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            await self._page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await self._page.wait_for_load_state("networkidle", timeout=10000)
            return {
                "url": self._page.url,
                "title": await self._page.title(),
                "status": "loaded",
            }
        except Exception as e:
            return {"error": f"导航失败: {e}", "url": url}

    async def click(self, selector: str) -> dict:
        """点击元素"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            await self._page.wait_for_selector(selector, timeout=10000)
            await self._page.click(selector)
            return {"success": True, "selector": selector}
        except Exception as e:
            return {"error": f"点击失败: {e}", "selector": selector}

    async def type_text(self, selector: str, text: str, clear_first: bool = True) -> dict:
        """输入文字"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            await self._page.wait_for_selector(selector, timeout=10000)
            if clear_first:
                await self._page.fill(selector, "")
                await self._page.type(selector, text, delay=20)
            else:
                await self._page.type(selector, text, delay=20)
            return {"success": True, "selector": selector}
        except Exception as e:
            return {"error": f"输入失败: {e}"}

    async def get_text(self, selector: str = "") -> dict:
        """获取页面文本"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            if selector:
                elements = await self._page.query_selector_all(selector)
                texts = []
                for el in elements:
                    t = await el.inner_text()
                    texts.append(t)
                return {"text": "\n".join(texts), "elements": len(texts)}
            else:
                text = await self._page.inner_text("body")
                return {"text": text[:50000], "truncated": len(text) > 50000}
        except Exception as e:
            return {"error": f"获取文本失败: {e}"}

    async def get_html(self, selector: str = "") -> dict:
        """获取页面 HTML"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            if selector:
                el = await self._page.query_selector(selector)
                if el:
                    html = await el.inner_html()
                else:
                    return {"error": f"选择器 '{selector}' 未找到"}
            else:
                html = await self._page.content()
            return {"html": html[:50000], "truncated": len(html) > 50000}
        except Exception as e:
            return {"error": f"获取 HTML 失败: {e}"}

    async def screenshot(self, full_page: bool = False) -> dict:
        """截图"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            screenshot_bytes = await self._page.screenshot(
                full_page=full_page,
                type="png",
            )
            b64 = base64.b64encode(screenshot_bytes).decode()
            return {
                "screenshot_base64": b64,
                "size": len(screenshot_bytes),
                "mime": "image/png",
            }
        except Exception as e:
            return {"error": f"截图失败: {e}"}

    async def evaluate(self, script: str) -> dict:
        """执行 JavaScript"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            result = await self._page.evaluate(script)
            return {"result": str(result)[:10000]}
        except Exception as e:
            return {"error": f"JS 执行失败: {e}"}

    async def get_url(self) -> dict:
        """获取当前 URL"""
        if not self._ensure_page():
            return {"error": "浏览器未启动"}
        return {"url": self._page.url, "title": await self._page.title()}

    async def go_back(self) -> dict:
        """后退"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            await self._page.go_back()
            return {"url": self._page.url, "title": await self._page.title()}
        except Exception as e:
            return {"error": f"后退失败: {e}"}

    async def go_forward(self) -> dict:
        """前进"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            await self._page.go_forward()
            return {"url": self._page.url, "title": await self._page.title()}
        except Exception as e:
            return {"error": f"前进失败: {e}"}

    async def refresh(self) -> dict:
        """刷新"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            await self._page.reload()
            return {"url": self._page.url, "title": await self._page.title()}
        except Exception as e:
            return {"error": f"刷新失败: {e}"}

    async def new_tab(self, url: str = "about:blank") -> dict:
        """新标签页"""
        if not await self._ensure_browser():
            return {"error": "浏览器未启动"}
        try:
            page = await self._context.new_page()
            self._page = page
            if url and url != "about:blank":
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            tabs = len(self._context.pages)
            return {"url": page.url, "title": await page.title(), "total_tabs": tabs}
        except Exception as e:
            return {"error": f"新建标签页失败: {e}"}

    async def close_tab(self) -> dict:
        """关闭当前标签页"""
        if not self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            pages = self._context.pages
            if len(pages) <= 1:
                return {"error": "只剩一个标签页，无法关闭"}
            current = self._page
            idx = pages.index(current)
            await current.close()
            # 切换到前一个标签页
            pages = self._context.pages
            self._page = pages[min(idx, len(pages) - 1)]
            return {"url": self._page.url, "title": await self._page.title(), "total_tabs": len(pages)}
        except Exception as e:
            return {"error": f"关闭标签页失败: {e}"}

    async def list_tabs(self) -> dict:
        """列出所有标签页"""
        if not self._ensure_browser():
            return {"error": "浏览器未启动"}
        try:
            pages = self._context.pages
            tabs = []
            for i, p in enumerate(pages):
                try:
                    tabs.append({
                        "index": i,
                        "url": p.url,
                        "title": await p.title(),
                        "active": p == self._page,
                    })
                except:
                    tabs.append({"index": i, "url": "closed?", "title": "?", "active": False})
            return {"tabs": tabs, "total": len(tabs)}
        except Exception as e:
            return {"error": f"列出标签页失败: {e}"}

    async def switch_tab(self, index: int) -> dict:
        """切换到指定标签页"""
        if not self._ensure_browser():
            return {"error": "浏览器未启动"}
        try:
            pages = self._context.pages
            if index < 0 or index >= len(pages):
                return {"error": f"标签页索引 {index} 超出范围 (0-{len(pages)-1})"}
            self._page = pages[index]
            return {"url": self._page.url, "title": await self._page.title(), "index": index}
        except Exception as e:
            return {"error": f"切换标签页失败: {e}"}

    async def wait_for_selector(self, selector: str, timeout: int = 10000) -> dict:
        """等待元素出现"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            await self._page.wait_for_selector(selector, timeout=timeout)
            return {"success": True, "selector": selector}
        except Exception as e:
            return {"error": f"等待元素超时: {e}"}

    async def select_option(self, selector: str, value: str) -> dict:
        """选择下拉框"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            await self._page.select_option(selector, value)
            return {"success": True}
        except Exception as e:
            return {"error": f"选择失败: {e}"}

    async def hover(self, selector: str) -> dict:
        """悬停"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            await self._page.hover(selector)
            return {"success": True}
        except Exception as e:
            return {"error": f"悬停失败: {e}"}

    async def press_key(self, key: str) -> dict:
        """按键"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            await self._page.keyboard.press(key)
            return {"success": True, "key": key}
        except Exception as e:
            return {"error": f"按键失败: {e}"}

    async def scroll(self, delta_x: int = 0, delta_y: int = 300) -> dict:
        """滚动"""
        if not await self._ensure_page():
            return {"error": "浏览器未启动"}
        try:
            await self._page.evaluate(f"window.scrollBy({delta_x}, {delta_y})")
            return {"success": True, "delta_x": delta_x, "delta_y": delta_y}
        except Exception as e:
            return {"error": f"滚动失败: {e}"}

    async def close(self):
        """关闭浏览器"""
        if self._browser:
            try:
                await self._browser.close()
            except:
                pass
            self._browser = None
            self._context = None
            self._page = None
        if self._playwright:
            try:
                await self._playwright.stop()
            except:
                pass
            self._playwright = None
        logger.info("Playwright 浏览器已关闭")

    def get_status(self) -> dict:
        """获取浏览器状态"""
        return {
            "running": self._browser is not None and self._browser.is_connected(),
            "headless": self._headless,
            "url": self._page.url if self._page else None,
            "title": None,  # 异步获取需要 await
        }

    async def call_tool(self, name: str, args: dict) -> dict:
        """统一工具调用入口"""
        tool_map = {
            "browser_navigate": lambda: self.navigate(args.get("url", "")),
            "browser_click": lambda: self.click(args.get("selector", "")),
            "browser_type": lambda: self.type_text(args.get("selector", ""), args.get("text", ""), args.get("clear_first", True)),
            "browser_get_text": lambda: self.get_text(args.get("selector", "")),
            "browser_get_html": lambda: self.get_html(args.get("selector", "")),
            "browser_screenshot": lambda: self.screenshot(args.get("full_page", False)),
            "browser_evaluate": lambda: self.evaluate(args.get("script", "")),
            "browser_get_url": lambda: self.get_url(),
            "browser_go_back": lambda: self.go_back(),
            "browser_go_forward": lambda: self.go_forward(),
            "browser_refresh": lambda: self.refresh(),
            "browser_new_tab": lambda: self.new_tab(args.get("url", "about:blank")),
            "browser_close_tab": lambda: self.close_tab(),
            "browser_list_tabs": lambda: self.list_tabs(),
            "browser_switch_tab": lambda: self.switch_tab(args.get("index", 0)),
            "browser_wait_for_selector": lambda: self.wait_for_selector(args.get("selector", ""), args.get("timeout", 10000)),
            "browser_select_option": lambda: self.select_option(args.get("selector", ""), args.get("value", "")),
            "browser_hover": lambda: self.hover(args.get("selector", "")),
            "browser_press_key": lambda: self.press_key(args.get("key", "")),
            "browser_scroll": lambda: self.scroll(args.get("delta_x", 0), args.get("delta_y", 300)),
        }
        handler = tool_map.get(name)
        if not handler:
            return {"error": f"未知工具: {name}"}
        return await handler()
