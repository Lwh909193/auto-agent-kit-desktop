"""TTS (Text-to-Speech) API using edge-tts"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import edge_tts
import os
import uuid
import base64

router = APIRouter(prefix="/api/tts", tags=["tts"])

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "tts_output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


class SynthesizeRequest(BaseModel):
    text: str
    voice: str = "zh-CN-XiaoxiaoNeural"


@router.get("/voices")
async def list_voices():
    """List all available edge-tts voices."""
    try:
        voices = await edge_tts.list_voices()
        result = []
        for v in voices:
            result.append({
                "name": v["ShortName"],
                "locale": v["Locale"],
                "gender": v["Gender"],
                "friendly_name": v["FriendlyName"],
                "locale_name": v.get("LocaleName", ""),
            })
        # Sort: Chinese voices first, then by locale
        result.sort(key=lambda x: (0 if x["locale"].startswith("zh") else 1, x["locale"], x["name"]))
        return {"voices": result, "count": len(result)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list voices: {str(e)}")


@router.post("/synthesize")
async def synthesize(body: SynthesizeRequest):
    """Synthesize speech and return base64 audio data."""
    if not body.text or not body.text.strip():
        raise HTTPException(status_code=400, detail="Text is required")
    try:
        filename = f"{uuid.uuid4()}.mp3"
        output_path = os.path.join(OUTPUT_DIR, filename)
        communicate = edge_tts.Communicate(body.text.strip(), body.voice)
        await communicate.save(output_path)

        with open(output_path, "rb") as f:
            audio_data = base64.b64encode(f.read()).decode("utf-8")

        # Clean up temp file
        try:
            os.remove(output_path)
        except Exception:
            pass

        return {
            "audio_base64": audio_data,
            "mime_type": "audio/mpeg",
            "voice": body.voice,
            "text": body.text.strip(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {str(e)}")
