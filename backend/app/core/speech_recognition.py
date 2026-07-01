"""
语音识别引擎 — Qwen3-ASR（主）+ Vosk 备选 + Whisper 备选 + 百度 API 备选
Qwen3-ASR 是阿里开源的最新语音识别模型，Apache 2.0，中文效果 SOTA
"""
import os
import io
import json
import time
import base64
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# ===== Qwen3-ASR 引擎（主） =====
QWEN_MODEL_DIR = os.environ.get(
    "QWEN_ASR_MODEL_DIR",
    os.path.join(os.path.expanduser("~"), ".cache", "modelscope", "Qwen", "Qwen3-ASR-0___6B")
)
QWEN_MODEL_NAME = os.environ.get("QWEN_ASR_MODEL_NAME", "Qwen/Qwen3-ASR-0.6B")

_qwen_model = None
_qwen_model_loaded = False


def _find_qwen_model() -> Optional[str]:
    """查找本地 Qwen3-ASR 模型"""
    # 检查 ModelScope 缓存（直接目录）
    if os.path.isdir(QWEN_MODEL_DIR):
        if os.path.isfile(os.path.join(QWEN_MODEL_DIR, "config.json")):
            if os.path.isfile(os.path.join(QWEN_MODEL_DIR, "model.safetensors")) or \
               os.path.isfile(os.path.join(QWEN_MODEL_DIR, "model.safetensors.index.json")):
                return QWEN_MODEL_DIR
        # 也可能是 ModelScope 的 snapshot 结构
        snapshots = os.path.join(QWEN_MODEL_DIR, "snapshots")
        if os.path.isdir(snapshots):
            for d in os.listdir(snapshots):
                snap_dir = os.path.join(snapshots, d)
                if os.path.isdir(snap_dir) and os.path.isfile(os.path.join(snap_dir, "config.json")):
                    return snap_dir
    # 也检查 huggingface 缓存
    hf_cache = os.path.join(os.path.expanduser("~"), ".cache", "huggingface", "hub")
    if os.path.isdir(hf_cache):
        for root, dirs, files in os.walk(hf_cache):
            if "config.json" in files and ("model.safetensors" in files or "model.safetensors.index.json" in files):
                return root
    return None


def _load_qwen_model(model_size: str = "0.6B") -> dict:
    """加载 Qwen3-ASR 模型"""
    global _qwen_model, _qwen_model_loaded

    if _qwen_model_loaded:
        return {"status": "loaded", "model": QWEN_MODEL_NAME}

    model_path = _find_qwen_model()
    model_id = model_path if model_path else QWEN_MODEL_NAME

    logger.info(f"加载 Qwen3-ASR 模型: {model_id}...")
    start = time.time()

    try:
        from qwen_asr import Qwen3ASRModel
        import torch

        _qwen_model = Qwen3ASRModel.from_pretrained(
            model_id,
            dtype=torch.float16,
            device_map="auto",
        )
        _qwen_model_loaded = True
        elapsed = time.time() - start
        logger.info(f"Qwen3-ASR 模型加载完成 ({elapsed:.1f}s)")
        return {
            "status": "loaded",
            "model": model_id,
            "elapsed": elapsed,
            "device": str(_qwen_model.device) if hasattr(_qwen_model, 'device') else "auto",
        }
    except Exception as e:
        logger.error(f"Qwen3-ASR 加载失败: {e}")
        return {"error": f"Qwen3-ASR 加载失败: {e}"}


def _unload_qwen_model():
    """卸载 Qwen3-ASR 模型释放显存"""
    global _qwen_model, _qwen_model_loaded
    _qwen_model = None
    _qwen_model_loaded = False
    import gc
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except:
        pass


def _qwen_transcribe(audio_data: bytes, language: str = "zh") -> dict:
    """用 Qwen3-ASR 转写"""
    global _qwen_model

    if not _qwen_model_loaded:
        load_result = _load_qwen_model()
        if "error" in load_result:
            return load_result

    try:
        import soundfile as sf
        import numpy as np

        # 解析音频
        data, sr = sf.read(io.BytesIO(audio_data))
        duration = len(data) / sr

        # 转 mono
        if len(data.shape) > 1:
            data = data.mean(axis=1)

        # 重采样到 16kHz（Qwen3-ASR 要求）
        if sr != 16000:
            import scipy.signal
            data = scipy.signal.resample(data, int(len(data) * 16000 / sr))
            sr = 16000

        # 直接传递 (np.ndarray, sr) 元组，避免写临时文件
        result = _qwen_model.transcribe(
            audio=(data, sr),
            language="Chinese" if language == "zh" else language,
        )

        if isinstance(result, list) and len(result) > 0:
            text = result[0].text if hasattr(result[0], 'text') else str(result[0])
        elif hasattr(result, 'text'):
            text = result.text
        else:
            text = str(result)

        return {
            "text": text.strip(),
            "language": language,
            "duration": round(duration, 2),
            "provider": "qwen3-asr",
            "model": QWEN_MODEL_NAME,
        }

    except Exception as e:
        logger.error(f"Qwen3-ASR 转写失败: {e}")
        return {"error": f"Qwen3-ASR 转写失败: {e}"}


# ===== Vosk 离线引擎（备选） =====
VOSK_MODEL_DIR = os.environ.get(
    "VOSK_MODEL_DIR",
    os.path.join(os.path.expanduser("~"), ".cache", "vosk")
)
VOSK_MODEL_SMALL_CN = os.path.join(VOSK_MODEL_DIR, "vosk-model-small-cn-0.22")
VOSK_MODEL_CN = os.path.join(VOSK_MODEL_DIR, "vosk-model-cn-0.22")

_vosk_model = None
_vosk_model_name = None


def _find_vosk_model() -> Optional[str]:
    """查找可用的 Vosk 模型"""
    if os.path.isdir(VOSK_MODEL_SMALL_CN):
        return VOSK_MODEL_SMALL_CN
    if os.path.isdir(VOSK_MODEL_CN):
        return VOSK_MODEL_CN
    return None


def _load_vosk_model(model_size: str = "small") -> dict:
    """加载 Vosk 模型"""
    global _vosk_model, _vosk_model_name

    if _vosk_model is not None:
        return {"status": "loaded", "model": _vosk_model_name}

    model_path = _find_vosk_model()
    if not model_path:
        return {"error": "Vosk 模型未找到"}

    from vosk import Model
    logger.info(f"加载 Vosk 模型: {model_path}...")
    start = time.time()
    _vosk_model = Model(model_path)
    _vosk_model_name = model_path
    elapsed = time.time() - start
    logger.info(f"Vosk 模型加载完成 ({elapsed:.1f}s)")
    return {"status": "loaded", "model": model_path, "elapsed": elapsed}


def _unload_vosk_model():
    """卸载 Vosk 模型"""
    global _vosk_model, _vosk_model_name
    _vosk_model = None
    _vosk_model_name = None
    import gc
    gc.collect()


def _vosk_transcribe(audio_data: bytes, language: str = "zh") -> dict:
    """用 Vosk 离线转写"""
    global _vosk_model

    load_result = _load_vosk_model("small")
    if "error" in load_result:
        return load_result

    from vosk import KaldiRecognizer
    import soundfile as sf
    import numpy as np

    try:
        data, sr = sf.read(io.BytesIO(audio_data))
    except Exception as e:
        try:
            data = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32767.0
            sr = 16000
        except:
            return {"error": f"音频解析失败: {e}"}

    if sr != 16000:
        import scipy.signal
        data = scipy.signal.resample(data, int(len(data) * 16000 / sr))
        sr = 16000

    if len(data.shape) > 1:
        data = data.mean(axis=1)

    data_int16 = (data * 32767).astype(np.int16)
    pcm_bytes = data_int16.tobytes()
    duration = len(data) / sr

    rec = KaldiRecognizer(_vosk_model, 16000)
    rec.SetWords(False)

    chunk_size = 8000
    for i in range(0, len(pcm_bytes), chunk_size):
        chunk = pcm_bytes[i:i + chunk_size]
        if len(chunk) < chunk_size:
            rec.AcceptWaveform(chunk)
        else:
            rec.AcceptWaveform(chunk)

    result = json.loads(rec.FinalResult())
    text = result.get("text", "").strip()

    return {
        "text": text,
        "language": language,
        "duration": round(duration, 2),
        "provider": "vosk",
        "model": _vosk_model_name,
    }


# ===== 百度语音识别（备选） =====
BAIDU_APP_ID = os.environ.get("BAIDU_ASR_APP_ID", "")
BAIDU_API_KEY = os.environ.get("BAIDU_ASR_API_KEY", "")
BAIDU_SECRET_KEY = os.environ.get("BAIDU_ASR_SECRET_KEY", "")

_baidu_token = None
_baidu_token_expire = 0


def _get_baidu_token() -> str:
    """获取百度 access_token（自动缓存）"""
    global _baidu_token, _baidu_token_expire
    if time.time() < _baidu_token_expire and _baidu_token:
        return _baidu_token

    import urllib.request
    url = f"https://aip.baidubce.com/oauth/2.0/token?grant_type=client_credentials&client_id={BAIDU_API_KEY}&client_secret={BAIDU_SECRET_KEY}"
    req = urllib.request.Request(url)
    resp = json.loads(urllib.request.urlopen(req, timeout=10).read())
    _baidu_token = resp.get("access_token", "")
    _baidu_token_expire = time.time() + resp.get("expires_in", 2592000) - 3600
    return _baidu_token


def _baidu_asr(audio_data: bytes, language: str = "zh") -> dict:
    """调用百度语音识别 API"""
    import urllib.request

    token = _get_baidu_token()
    if not token:
        return {"error": "百度 API token 获取失败"}

    import soundfile as sf
    import numpy as np

    try:
        data, sr = sf.read(io.BytesIO(audio_data))
    except Exception as e:
        return {"error": f"音频解析失败: {e}"}

    if sr != 16000:
        import scipy.signal
        data = scipy.signal.resample(data, int(len(data) * 16000 / sr))
        sr = 16000

    if len(data.shape) > 1:
        data = data.mean(axis=1)
    data_int16 = (data * 32767).astype(np.int16)
    pcm_bytes = data_int16.tobytes()

    duration = len(data) / sr
    if duration > 55:
        return {"error": f"音频过长 ({duration:.1f}s)，百度 API 限制 60s"}

    url = f"https://vop.baidubce.com/server_api?dev_pid={80001 if language == 'zh' else 80002}&token={token}"
    headers = {"Content-Type": "application/json"}
    body = json.dumps({
        "format": "pcm",
        "rate": 16000,
        "channel": 1,
        "cuid": "lynx-ai-desktop",
        "token": token,
        "speech": base64.b64encode(pcm_bytes).decode(),
        "len": len(pcm_bytes),
    }).encode()

    req = urllib.request.Request(url, data=body, headers=headers)
    resp = json.loads(urllib.request.urlopen(req, timeout=30).read())

    if resp.get("err_no") != 0:
        return {"error": f"百度 API 错误: {resp.get('err_msg', 'unknown')}"}

    text = resp.get("result", [""])[0]
    return {
        "text": text,
        "language": language,
        "duration": round(duration, 2),
        "provider": "baidu",
    }


# ===== Whisper 离线备选 =====
_WHISPER_MODEL = None
_WHISPER_PROCESSOR = None
_WHISPER_MODEL_NAME = None


def get_available_models() -> dict:
    """列出所有可用模型"""
    models = {
        "qwen3-asr-0.6b": {
            "name": "Qwen3-ASR-0.6B",
            "size": "~2GB",
            "speed": "快",
            "status": "离线可用",
            "downloaded": _find_qwen_model() is not None,
            "recommended": True,
        },
        "qwen3-asr-1.7b": {
            "name": "Qwen3-ASR-1.7B",
            "size": "~3.5GB",
            "speed": "中等",
            "status": "需下载",
            "downloaded": False,
            "recommended": False,
        },
        "vosk-small-cn": {
            "name": "Vosk 中文小模型",
            "size": "~42MB",
            "speed": "最快",
            "status": "离线可用",
            "downloaded": _find_vosk_model() is not None,
            "recommended": False,
        },
        "vosk-cn": {
            "name": "Vosk 中文大模型",
            "size": "~1.8GB",
            "speed": "中等",
            "status": "离线可用",
            "downloaded": os.path.isdir(VOSK_MODEL_CN),
            "recommended": False,
        },
    }

    # Whisper 模型
    whisper_models = {
        "tiny": {"name": "Whisper Tiny", "size": "~150MB", "speed": "快"},
        "base": {"name": "Whisper Base", "size": "~290MB", "speed": "中等"},
        "small": {"name": "Whisper Small", "size": "~970MB", "speed": "慢"},
    }
    for key, info in whisper_models.items():
        models[f"whisper-{key}"] = {**info, "status": "需联网下载", "downloaded": False}

    # 百度 API
    models["baidu"] = {
        "name": "百度语音识别 API",
        "size": "0",
        "speed": "快",
        "status": "需配置 API Key",
        "configured": bool(BAIDU_API_KEY and BAIDU_SECRET_KEY),
        "downloaded": False,
    }

    return models


def load_model(model_size: str = "qwen3-asr-0.6b", device: str = "auto") -> dict:
    """加载语音识别模型"""
    if model_size.startswith("qwen3-asr"):
        return _load_qwen_model(model_size)
    elif model_size.startswith("vosk"):
        return _load_vosk_model(model_size)
    elif model_size.startswith("whisper"):
        return _load_whisper_model(model_size.replace("whisper-", ""))
    else:
        return _load_qwen_model("0.6B")


def unload_model():
    """卸载模型释放内存"""
    _unload_qwen_model()
    _unload_vosk_model()
    _unload_whisper_model()
    return {"status": "unloaded"}


# ===== Whisper 加载 =====
def _load_whisper_model(model_size: str = "small") -> dict:
    global _WHISPER_MODEL, _WHISPER_PROCESSOR, _WHISPER_MODEL_NAME

    whisper_ids = {
        "tiny": "openai/whisper-tiny",
        "base": "openai/whisper-base",
        "small": "openai/whisper-small",
    }
    model_id = whisper_ids.get(model_size, "openai/whisper-small")

    if _WHISPER_MODEL is not None and _WHISPER_MODEL_NAME == model_id:
        return {"status": "loaded", "model": model_id}

    from transformers import WhisperProcessor, WhisperForConditionalGeneration

    if not os.environ.get("HF_ENDPOINT"):
        os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

    logger.info(f"加载 Whisper 模型: {model_id}...")
    start = time.time()

    _WHISPER_PROCESSOR = WhisperProcessor.from_pretrained(model_id)
    _WHISPER_MODEL = WhisperForConditionalGeneration.from_pretrained(model_id)

    if device == "auto":
        try:
            import torch
            if torch.cuda.is_available():
                _WHISPER_MODEL = _WHISPER_MODEL.to("cuda")
                device = "cuda"
            else:
                device = "cpu"
        except:
            device = "cpu"

    _WHISPER_MODEL_NAME = model_id
    elapsed = time.time() - start
    logger.info(f"Whisper 模型加载完成: {model_id} ({elapsed:.1f}s, device={device})")

    return {"status": "loaded", "model": model_id, "device": device, "elapsed": elapsed}


def _unload_whisper_model():
    global _WHISPER_MODEL, _WHISPER_PROCESSOR, _WHISPER_MODEL_NAME
    _WHISPER_MODEL = None
    _WHISPER_PROCESSOR = None
    _WHISPER_MODEL_NAME = None


def _whisper_transcribe(audio_data: bytes, model_size: str = "small",
                        language: str = "zh", task: str = "transcribe") -> dict:
    """用 Whisper 离线转写"""
    _load_whisper_model(model_size)

    import torch
    import soundfile as sf
    import numpy as np

    data, samplerate = sf.read(io.BytesIO(audio_data))
    if len(data.shape) > 1:
        data = data.mean(axis=1)
    data = data.astype(np.float32)
    duration = len(data) / samplerate

    input_features = _WHISPER_PROCESSOR(
        data, sampling_rate=samplerate, return_tensors="pt"
    ).input_features

    if torch.cuda.is_available():
        input_features = input_features.to("cuda")

    forced_decoder_ids = None
    if language:
        forced_decoder_ids = _WHISPER_PROCESSOR.get_decoder_prompt_ids(
            language=language, task=task
        )

    generated_ids = _WHISPER_MODEL.generate(
        input_features, forced_decoder_ids=forced_decoder_ids
    )

    transcription = _WHISPER_PROCESSOR.batch_decode(
        generated_ids, skip_special_tokens=True
    )[0].strip()

    return {
        "text": transcription,
        "language": language or "auto",
        "duration": round(duration, 2),
        "model": _WHISPER_MODEL_NAME,
        "provider": "whisper",
    }


# ===== 统一入口 =====

def transcribe(
    audio_data: bytes,
    model_size: str = "qwen3-asr-0.6b",
    language: str = "zh",
    task: str = "transcribe",
    return_timestamps: bool = False,
    prefer: str = "qwen3-asr",
) -> dict:
    """
    语音识别统一入口

    Args:
        audio_data: WAV/WebM 音频字节
        model_size: 模型大小
        language: 语言代码
        task: transcribe/translate
        return_timestamps: 是否返回时间戳
        prefer: 优先用哪个引擎 ("qwen3-asr" / "vosk" / "baidu" / "whisper")

    Returns:
        {"text": "...", "language": "zh", "duration": 12.3, "provider": "qwen3-asr"}
    """
    errors = []

    # 1. 优先 Qwen3-ASR（离线，SOTA 中文精度）
    if prefer == "qwen3-asr" or prefer == "auto":
        qwen_path = _find_qwen_model()
        if qwen_path:
            try:
                result = _qwen_transcribe(audio_data, language)
                if "error" not in result:
                    return result
                errors.append(f"Qwen3-ASR: {result['error']}")
            except Exception as e:
                errors.append(f"Qwen3-ASR异常: {e}")
        else:
            errors.append("Qwen3-ASR 模型未下载")

    # 2. Vosk（备选）
    if prefer == "vosk" or (prefer == "auto" and not qwen_path):
        vosk_path = _find_vosk_model()
        if vosk_path:
            try:
                result = _vosk_transcribe(audio_data, language)
                if "error" not in result:
                    return result
                errors.append(f"Vosk: {result['error']}")
            except Exception as e:
                errors.append(f"Vosk异常: {e}")
        else:
            errors.append("Vosk 模型未下载")

    # 3. 百度 API
    if prefer == "baidu" or (prefer == "auto" and BAIDU_API_KEY and BAIDU_SECRET_KEY):
        try:
            result = _baidu_asr(audio_data, language)
            if "error" not in result:
                return result
            errors.append(f"百度: {result['error']}")
        except Exception as e:
            errors.append(f"百度异常: {e}")

    # 4. Whisper（超大，备选）
    if prefer == "whisper" or (prefer == "auto" and not errors):
        try:
            result = _whisper_transcribe(audio_data, "small", language, task)
            if "error" not in result:
                return result
            errors.append(f"Whisper: {result['error']}")
        except Exception as e:
            errors.append(f"Whisper异常: {e}")

    return {"error": "; ".join(errors) if errors else "无可用语音识别引擎"}


def transcribe_file(
    file_path: str,
    model_size: str = "qwen3-asr-0.6b",
    language: str = "zh",
    task: str = "transcribe",
    prefer: str = "qwen3-asr",
) -> dict:
    """从文件路径转写"""
    with open(file_path, "rb") as f:
        audio_data = f.read()
    return transcribe(audio_data, model_size, language, task, prefer=prefer)
