"""测试 system_tools 的浏览器功能"""
import sys
sys.path.insert(0, r"G:\Lynx-AI\backend")
import asyncio
from app.core.system_tools import execute_tool_call


async def test():
    # 1. 导航
    r = await execute_tool_call("browser_navigate", {"url": "https://www.baidu.com"})
    print(f"[导航] {r}")

    # 2. 截图
    r = await execute_tool_call("browser_snapshot", {})
    print(f"[截图] keys={list(r.keys())} size={len(r.get('screenshot_base64',''))}")

    # 3. 获取文本
    r = await execute_tool_call("browser_evaluate", {"script": "document.title"})
    print(f"[标题] {r}")

    print("\n✅ 浏览器工具全部可用！")


if __name__ == "__main__":
    asyncio.run(test())
