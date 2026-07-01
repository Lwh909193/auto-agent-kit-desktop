# -*- coding: utf-8 -*-
"""测试 Qwen3-ASR 转写功能"""
import sys
sys.path.insert(0, '.')
import os
import io
import tempfile
import numpy as np
import soundfile as sf
import torch

# 正确的导入路径
from qwen_asr.inference.qwen3_asr import Qwen3ASRModel

# 生成测试音频（1秒 440Hz 正弦波）
sr = 16000
t = np.linspace(0, 1.0, sr, endpoint=False)
audio = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)

# 保存临时 WAV 文件
with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
    tmp_path = f.name
    sf.write(tmp_path, audio, sr)

try:
    model_path = os.path.join(os.path.expanduser("~"), ".cache", "modelscope", "Qwen", "Qwen3-ASR-0___6B")
    print(f"加载模型: {model_path}")
    
    model = Qwen3ASRModel.from_pretrained(
        model_path,
        torch_dtype=torch.float16,
        device_map="auto",
    )
    print(f"模型加载完成")
    
    # 测试转写
    print(f"转写文件: {tmp_path}")
    result = model.transcribe(audio=tmp_path, language="Chinese")
    print(f"结果类型: {type(result)}")
    print(f"结果: {result}")
    
    # 解析输出
    if isinstance(result, list):
        for i, r in enumerate(result):
            print(f"  [{i}] type={type(r).__name__}")
            print(f"      text={r.text if hasattr(r, 'text') else r}")
            print(f"      attrs={[a for a in dir(r) if not a.startswith('_')]}")
    else:
        print(f"  -> raw: {result}")
        
finally:
    try:
        os.unlink(tmp_path)
    except:
        pass
