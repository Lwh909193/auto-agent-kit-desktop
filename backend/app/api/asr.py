"""ASR (Automatic Speech Recognition) API — 语音识别"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional
import base64
import io
import wave
import json

router = APIRouter(prefix="/api/asr", tags=["asr"])

# 模型状态
_model_loaded = False
_current_model = None


class TranscribeRequest(BaseModel):
    audio_base64: str
    model_size: str = "small"
    language: str = "zh"
    task: str = "transcribe"
    return_timestamps: bool = False


class LoadModelRequest(BaseModel):
    model_size: str = "small"


@router.get("/models")
async def list_models():
    """列出可用语音识别模型"""
    from app.core.speech_recognition import get_available_models
    return {"models": get_available_models()}


@router.get("/status")
async def get_status():
    """获取语音识别引擎状态"""
    global _model_loaded, _current_model
    return {
        "loaded": _model_loaded,
        "model": _current_model,
    }


@router.post("/load")
async def load_model(body: LoadModelRequest):
    """加载语音识别模型"""
    global _model_loaded, _current_model
    from app.core.speech_recognition import load_model
    try:
        result = load_model(body.model_size)
        _model_loaded = True
        _current_model = body.model_size
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"模型加载失败: {str(e)}")


@router.post("/unload")
async def unload_model():
    """卸载模型释放内存"""
    global _model_loaded, _current_model
    from app.core.speech_recognition import unload_model
    result = unload_model()
    _model_loaded = False
    _current_model = None
    return result


@router.post("/transcribe")
async def transcribe(body: TranscribeRequest):
    """将 base64 音频转写为文字"""
    from app.core.speech_recognition import transcribe
    try:
        audio_bytes = base64.b64decode(body.audio_base64)
        result = transcribe(
            audio_data=audio_bytes,
            model_size=body.model_size,
            language=body.language,
            task=body.task,
            return_timestamps=body.return_timestamps,
        )
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"语音识别失败: {str(e)}")


@router.post("/transcribe-file")
async def transcribe_file(file: UploadFile = File(...), model_size: str = Form("small"),
                          language: str = Form("zh"), task: str = Form("transcribe")):
    """上传音频文件并转写"""
    from app.core.speech_recognition import transcribe
    try:
        audio_bytes = await file.read()
        result = transcribe(
            audio_data=audio_bytes,
            model_size=model_size,
            language=language,
            task=task,
        )
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"语音识别失败: {str(e)}")
