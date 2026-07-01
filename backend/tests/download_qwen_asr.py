"""用 ModelScope 下载 Qwen3-ASR-0.6B 模型"""
import os
import sys
import time

# 设置 ModelScope 国内镜像
os.environ["MODELSCOPE_CACHE"] = os.path.join(os.path.expanduser("~"), ".cache", "modelscope")
os.environ["MODELSCOPE_DOWNLOAD_TIMEOUT"] = "600"

print("=" * 60)
print("下载 Qwen3-ASR-0.6B 模型...")
print(f"缓存目录: {os.environ['MODELSCOPE_CACHE']}")
print("=" * 60)

start = time.time()

try:
    from modelscope import snapshot_download
    model_dir = snapshot_download(
        "Qwen/Qwen3-ASR-0.6B",
        cache_dir=os.environ["MODELSCOPE_CACHE"],
    )
    elapsed = time.time() - start
    print(f"\n✅ 下载完成！耗时: {elapsed:.1f}s")
    print(f"模型路径: {model_dir}")
    
    # 列出文件
    files = os.listdir(model_dir)
    print(f"\n文件列表 ({len(files)} 个):")
    for f in sorted(files):
        fpath = os.path.join(model_dir, f)
        size = os.path.getsize(fpath)
        print(f"  {f:40s} {size/1024/1024:.1f}MB")
except ImportError:
    print("❌ modelscope 未安装，正在安装...")
    os.system(f"{sys.executable} -m pip install modelscope")
    print("\n请重新运行此脚本")
except Exception as e:
    print(f"\n❌ 下载失败: {e}")
    print("\n尝试用 huggingface 镜像...")
