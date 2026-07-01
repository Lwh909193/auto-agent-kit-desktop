"""本地 LLM 引擎 — 基于 llama-server 子进程

用 llama.cpp 的 HTTP 服务器（llama-server.exe）做本地推理，
通过子进程启动，走 HTTP API 通信，不需要编译任何 C++ 扩展。
"""
import json
import time
import os
import glob
import subprocess
import socket
import urllib.request
import urllib.error
import shutil
import zipfile
import io
import platform
import atexit
from pathlib import Path
from typing import Optional, List, Dict, Any, AsyncGenerator

# ========== 路径常量 ==========
BASE_DIR = Path(__file__).parent.parent.parent
MODELS_DIR = BASE_DIR / "models"
BIN_DIR = BASE_DIR / "bin"

# llama-server 版本
LLAMA_SERVER_VERSION = "b4999"
LLAMA_SERVER_FILENAME = "llama-server.exe"
LLAMA_SERVER_PATH = BIN_DIR / LLAMA_SERVER_FILENAME

# GitHub Release 下载 URL
GITHUB_RELEASE_BASE = "https://github.com/ggml-org/llama.cpp/releases/download"


def _find_free_port() -> int:
    """找一个空闲端口"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def get_models_dir() -> str:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    return str(MODELS_DIR)


def scan_gguf_files() -> List[Dict[str, Any]]:
    """扫描 models/ 目录下的所有 GGUF 文件"""
    models_dir = get_models_dir()
    files = []
    for f in sorted(glob.glob(os.path.join(models_dir, "**", "*.gguf"), recursive=True)):
        rel = os.path.relpath(f, models_dir)
        size = os.path.getsize(f)
        files.append({
            "path": f,
            "filename": os.path.basename(f),
            "relative_path": rel,
            "size": size,
            "size_gb": round(size / (1024**3), 2),
        })
    return files


def is_server_available() -> bool:
    """检查 llama-server 二进制是否存在"""
    return LLAMA_SERVER_PATH.is_file()


# ========== 推荐模型下载 ==========

RECOMMENDED_MODELS = [
    {
        "name": "Qwen2.5-0.5B-Instruct-Q4_K_M",
        "url": "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "filename": "qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "size_mb": 352,
        "description": "轻量模型（352MB），适合任何硬件，快速下载",
    },
    {
        "name": "Qwen2.5-1.5B-Instruct-Q4_K_M",
        "url": "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf",
        "filename": "qwen2.5-1.5b-instruct-q4_k_m.gguf",
        "size_mb": 986,
        "description": "中等模型（986MB），质量更好，RTX 2060 可流畅运行",
    },
    {
        "name": "Qwen2.5-3B-Instruct-Q4_K_M",
        "url": "https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/main/qwen2.5-3b-instruct-q4_k_m.gguf",
        "filename": "qwen2.5-3b-instruct-q4_k_m.gguf",
        "size_mb": 1880,
        "description": "较大模型（1.8GB），效果更好，RTX 2060 可运行",
    },
]


def get_recommended_models() -> list:
    """获取推荐模型列表"""
    return RECOMMENDED_MODELS


def download_model_stream(url: str, dest_path: str, chunk_callback=None):
    """流式下载模型文件，支持进度回调
    
    Args:
        url: 下载 URL
        dest_path: 目标文件路径
        chunk_callback: 可选回调函数，参数 (downloaded_bytes, total_bytes, pct)
    
    Returns:
        dict: {"status": "ok"} 或 {"error": "..."}
    """
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Lynx-AI/0.1.0"
        })
        with urllib.request.urlopen(req, timeout=600) as resp:
            total = int(resp.headers.get('Content-Length', 0))
            downloaded = 0
            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
            with open(dest_path + '.tmp', 'wb') as f:
                while True:
                    chunk = resp.read(65536)  # 64KB chunks
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if chunk_callback:
                        pct = (downloaded * 100 // total) if total > 0 else 0
                        chunk_callback(downloaded, total, pct)
            # 下载完成，重命名
            os.replace(dest_path + '.tmp', dest_path)
        return {"status": "ok", "path": dest_path, "size": downloaded}
    except Exception as e:
        # 清理临时文件
        if os.path.exists(dest_path + '.tmp'):
            try:
                os.remove(dest_path + '.tmp')
            except:
                pass
        return {"error": str(e)}


def download_server() -> Dict[str, Any]:
    """下载 llama-server 预编译二进制"""
    BIN_DIR.mkdir(parents=True, exist_ok=True)

    arch = platform.machine().lower()
    if "amd64" in arch or "x64" in arch or "x86_64" in arch:
        arch_str = "amd64"
    elif "arm64" in arch or "aarch64" in arch:
        arch_str = "arm64"
    else:
        return {"error": f"不支持的架构: {arch}"}

    # llama.cpp Release 的 zip 包名
    zip_url = f"{GITHUB_RELEASE_BASE}/b{LLAMA_SERVER_VERSION}/llama-b{LLAMA_SERVER_VERSION}-bin-win-{arch_str}-cuda-cu12.4.7z"

    try:
        print(f"[local_llm] 下载 llama-server 从 {zip_url}")
        req = urllib.request.Request(zip_url, headers={
            "User-Agent": "Lynx-AI/0.1.0"
        })
        with urllib.request.urlopen(req, timeout=120) as response:
            data = response.read()

        # 7z 格式，用 Python 的 zipfile 解不开，改用直接下载 exe
        # 尝试直接下载 exe（部分 Release 提供）
        return {"error": "需要手动下载 llama-server，或使用 7z 解压工具"}
    except Exception as e:
        return {"error": f"下载失败: {str(e)}"}


class DownloadProgress:
    """下载进度追踪器"""
    def __init__(self):
        self.downloaded = 0
        self.total = 0
        self.pct = 0
        self.done = False
        self.error = None
        self.result = None


class LlamaServerEngine:
    """本地 LLM 推理引擎 — 基于 llama-server 子进程

    用法：
        1. 下载 llama-server.exe 放到 backend/bin/
        2. 下载 GGUF 模型放到 backend/models/
        3. 调用 start_server(model_path) 启动服务
        4. 通过 OpenAI 兼容 API 调用推理
    """

    def __init__(self):
        self._process: Optional[subprocess.Popen] = None
        self._port: Optional[int] = None
        self._model_path: Optional[str] = None
        self._model_config: Optional[dict] = None
        self._started_at: Optional[float] = None

    # ========== 服务管理 ==========

    def is_running(self) -> bool:
        """检查服务是否在运行"""
        if self._process is None:
            return False
        ret = self._process.poll()
        return ret is None  # None = 还在运行

    def get_status(self) -> Dict[str, Any]:
        """获取服务状态"""
        return {
            "running": self.is_running(),
            "port": self._port,
            "model_path": self._model_path,
            "model_filename": os.path.basename(self._model_path) if self._model_path else None,
            "started_at": self._started_at,
            "uptime_seconds": (time.time() - self._started_at) if self._started_at else None,
            "server_available": is_server_available(),
            "config": self._model_config,
        }

    def start_server(
        self,
        model_path: str,
        n_ctx: int = 2048,
        n_gpu_layers: int = 99,  # 全部放 GPU
        host: str = "127.0.0.1",
    ) -> Dict[str, Any]:
        """启动 llama-server 子进程"""
        if self.is_running():
            self.stop_server()

        if not os.path.isfile(model_path):
            return {"error": f"模型文件不存在: {model_path}"}

        if not is_server_available():
            return {"error": f"llama-server 未找到，请下载后放到 {LLAMA_SERVER_PATH}"}

        port = _find_free_port()
        cmd = [
            str(LLAMA_SERVER_PATH),
            "-m", model_path,
            "--host", host,
            "--port", str(port),
            "-c", str(n_ctx),
            "-ngl", str(n_gpu_layers),
            "--no-mmap",  # 避免内存映射问题
        ]

        try:
            self._process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0,
            )
            self._port = port
            self._model_path = model_path
            self._model_config = {
                "n_ctx": n_ctx,
                "n_gpu_layers": n_gpu_layers,
            }
            self._started_at = time.time()

            # 等待服务就绪（最多 30 秒）
            ready = self._wait_for_ready(timeout=30)
            if not ready:
                self.stop_server()
                return {"error": "llama-server 启动超时"}

            return {
                "status": "started",
                "port": port,
                "model": os.path.basename(model_path),
                "model_path": model_path,
            }
        except FileNotFoundError:
            return {"error": f"llama-server 未找到: {LLAMA_SERVER_PATH}"}
        except Exception as e:
            return {"error": f"启动失败: {str(e)}"}

    def stop_server(self) -> Dict[str, Any]:
        """停止 llama-server 子进程"""
        if self._process is not None:
            try:
                self._process.terminate()
                self._process.wait(timeout=5)
            except:
                try:
                    self._process.kill()
                except:
                    pass
            self._process = None

        self._port = None
        self._model_path = None
        self._model_config = None
        self._started_at = None
        return {"status": "stopped"}

    def _wait_for_ready(self, timeout: int = 30) -> bool:
        """等待服务就绪（轮询 /health）"""
        if not self._port:
            return False
        start = time.time()
        while time.time() - start < timeout:
            try:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{self._port}/health",
                    headers={"User-Agent": "AutoAgentKit/0.1.0"},
                )
                with urllib.request.urlopen(req, timeout=2) as resp:
                    if resp.status == 200:
                        return True
            except:
                pass
            time.sleep(0.5)
        return False

    # ========== OpenAI 兼容推理接口 ==========

    def _api_post(self, path: str, body: dict) -> Optional[dict]:
        """向 llama-server 发送 POST 请求"""
        if not self._port:
            return None
        data = json.dumps(body).encode("utf-8")
        try:
            req = urllib.request.Request(
                f"http://127.0.0.1:{self._port}{path}",
                data=data,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "AutoAgentKit/0.1.0",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            try:
                err_body = e.read().decode("utf-8")
                return {"error": f"HTTP {e.code}: {err_body[:200]}"}
            except:
                return {"error": f"HTTP {e.code}"}
        except Exception as e:
            return {"error": str(e)}

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """OpenAI 兼容聊天补全"""
        if not self.is_running():
            return {"error": "llama-server 未运行，请先加载模型"}

        body = {
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }

        result = self._api_post("/v1/chat/completions", body)
        if result is None:
            return {"error": "无法连接到 llama-server"}

        if "error" in result:
            return result

        try:
            content = result["choices"][0]["message"]["content"]
            return {
                "content": content,
                "model": os.path.basename(self._model_path) if self._model_path else "local",
                "usage": result.get("usage", {}),
            }
        except (KeyError, IndexError) as e:
            return {"error": f"解析响应失败: {str(e)}", "raw": str(result)[:500]}

    # ========== 模型管理 ==========

    def get_available_models(self) -> List[Dict[str, Any]]:
        """获取可用的 GGUF 模型列表"""
        return scan_gguf_files()

    def get_loaded_model(self) -> Optional[Dict[str, Any]]:
        """获取当前加载的模型信息"""
        if not self.is_running() or not self._model_path:
            return None
        return {
            "path": self._model_path,
            "filename": os.path.basename(self._model_path),
            "config": self._model_config,
            "port": self._port,
            "uptime_seconds": (time.time() - self._started_at) if self._started_at else 0,
        }

    def unload_all(self):
        """卸载所有模型（停止服务）"""
        self.stop_server()


# 注册退出时清理
def _cleanup():
    pass  # 由 lifespan 处理


atexit.register(_cleanup)
