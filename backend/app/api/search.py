"""搜索 API — 通过本地 SearXNG 实现搜索"""

import json
import urllib.request
import urllib.parse
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/search", tags=["search"])

SEARXNG_URL = "http://127.0.0.1:8888"


@router.get("/query")
async def search(
    q: str = Query(..., description="搜索关键词"),
    engines: Optional[str] = Query(None, description="搜索引擎，逗号分隔，如 baidu,sogou"),
    limit: int = Query(10, description="返回结果数"),
    timeout: int = Query(15, description="超时秒数"),
):
    """通过 SearXNG 搜索"""
    params = {
        "format": "json",
        "q": q,
        "language": "zh-CN",
    }
    if engines:
        params["engines"] = engines

    url = f"{SEARXNG_URL}/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "LynxAI/1.0", "Accept": "application/json"},
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as e:
        raise HTTPException(status_code=502, detail=f"SearXNG 不可用: {e.reason}")
    except json.JSONDecodeError:
        raise HTTPException(status_code=502, detail="SearXNG 返回了无效 JSON")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    results = data.get("results", [])
    engines_used = list(data.get("engines", {}).keys()) if data.get("engines") else []

    # 截取
    results = results[:limit]

    return {
        "query": q,
        "total": len(results),
        "engines": engines_used,
        "results": [
            {
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", ""),
                "engine": r.get("engine", ""),
            }
            for r in results
        ],
        "engine_errors": data.get("engine_errors", {}),
    }


@router.get("/engines")
async def list_engines():
    """获取 SearXNG 可用引擎列表"""
    try:
        url = f"{SEARXNG_URL}/search?format=json&q=test"
        req = urllib.request.Request(url, headers={"User-Agent": "LynxAI/1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        engines = list(data.get("engines", {}).keys()) if data.get("engines") else []
        return {"engines": engines, "total": len(engines)}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"无法连接 SearXNG: {e}")


@router.get("/status")
async def search_status():
    """检查 SearXNG 运行状态"""
    try:
        url = f"{SEARXNG_URL}/search?format=json&q=test&engines=sogou"
        req = urllib.request.Request(url, headers={"User-Agent": "LynxAI/1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return {
            "online": True,
            "results": len(data.get("results", [])),
            "engines": list(data.get("engines", {}).keys()),
        }
    except Exception as e:
        return {"online": False, "error": str(e)}
