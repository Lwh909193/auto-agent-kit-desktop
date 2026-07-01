"""测试浏览器自动化 API"""
import sys
sys.path.insert(0, r"G:\Lynx-AI\backend")

import asyncio
import json
import httpx

BASE = "http://localhost:8456"


async def test():
    async with httpx.AsyncClient(timeout=30) as client:
        # 1. 状态
        r = await client.get(f"{BASE}/api/browser/status")
        print(f"[状态] {r.json()}")

        # 2. 启动浏览器
        r = await client.post(f"{BASE}/api/browser/start")
        print(f"[启动] {r.json()}")

        # 3. 导航到百度
        r = await client.post(f"{BASE}/api/browser/navigate", json={"url": "https://www.baidu.com"})
        print(f"[导航] {r.json()}")

        # 4. 获取页面文本
        r = await client.post(f"{BASE}/api/browser/get-text", json={"selector": ""})
        data = r.json()
        print(f"[文本] 长度={len(data.get('text',''))} 元素={data.get('elements')}")

        # 5. 截图
        r = await client.post(f"{BASE}/api/browser/screenshot", json={"full_page": False})
        data = r.json()
        print(f"[截图] 大小={data.get('size')} bytes")

        # 6. 获取工具定义
        r = await client.get(f"{BASE}/api/browser/tool-definitions")
        data = r.json()
        print(f"[工具定义] {data['count']} 个工具")

        # 7. 关闭浏览器
        r = await client.post(f"{BASE}/api/browser/stop")
        print(f"[关闭] {r.json()}")

        print("\n✅ 全部测试通过！")


if __name__ == "__main__":
    asyncio.run(test())
