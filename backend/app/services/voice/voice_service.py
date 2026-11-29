"""Modular ASR and TTS voice service with honest provider/fallback status reporting."""
import base64
from typing import Any, Dict

import httpx

from app.core.config import get_settings
from app.services.jarvis.mistake_corrector import MistakeCorrectionEngine


class VoiceService:
    """
    Supports configurable ASR (lemuralabs/tamil-asr-qwen3) and TTS (sulabhkatiyar/indic-tiny-tts-tamil)
    endpoints, while transparently reporting browser fallback when inference endpoints are not configured.
    """

    def get_capabilities(self) -> Dict[str, Any]:
        settings = get_settings()
        return {
            "asr": {
                "configured_provider": settings.ASR_PROVIDER,
                "candidate_model": settings.ASR_MODEL,
                "model_url": "https://huggingface.co/lemuralabs/tamil-asr-qwen3",
                "remote_endpoint_active": settings.is_live_asr_configured,
                "mode": "remote_neural_asr" if settings.is_live_asr_configured else "browser_speech_fallback",
                "note": (
                    f"Connected to remote ASR endpoint ({settings.ASR_MODEL})."
                    if settings.is_live_asr_configured
                    else "Remote Tamil ASR endpoint not configured. Using browser Web Speech API fallback when supported; otherwise use typed Tamil/Tanglish input."
                ),
            },
            "tts": {
                "configured_provider": settings.TTS_PROVIDER,
                "candidate_model": settings.TTS_MODEL,
                "model_url": "https://huggingface.co/sulabhkatiyar/indic-tiny-tts-tamil",
                "remote_endpoint_active": settings.is_live_tts_configured,
                "mode": "remote_neural_tts" if settings.is_live_tts_configured else "browser_speech_synthesis",
                "note": (
                    f"Connected to remote Tamil neural TTS endpoint ({settings.TTS_MODEL})."
                    if settings.is_live_tts_configured
                    else "Remote neural Tamil TTS not configured. Browser speechSynthesis is used only as a fallback and is never claimed to be indic-tiny-tts-tamil."
                ),
            },
        }

    def transcribe_audio(self, audio_bytes: bytes, content_type: str = "audio/webm") -> Dict[str, Any]:
        settings = get_settings()
        if not settings.is_live_asr_configured:
            return {
                "success": False,
                "mode": "browser_speech_fallback",
                "transcript": None,
                "message": (
                    "Remote ASR (lemuralabs/tamil-asr-qwen3) is not configured in backend environment. "
                    "Use browser speech recognition or typed input."
                ),
            }

        headers = {"Content-Type": content_type}
        if settings.ASR_API_KEY.strip():
            headers["Authorization"] = f"Bearer {settings.ASR_API_KEY.strip()}"

        try:
            resp = httpx.post(
                settings.ASR_BASE_URL.strip(),
                headers=headers,
                content=audio_bytes,
                timeout=30,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data.get("text") or data.get("transcript")
            if not text:
                return {
                    "success": False,
                    "mode": "remote_neural_asr",
                    "transcript": None,
                    "message": "ASR endpoint returned empty transcript.",
                }
            return {
                "success": True,
                "mode": "remote_neural_asr",
                "model": settings.ASR_MODEL,
                "transcript": text,
            }
        except Exception as exc:
            return {
                "success": False,
                "mode": "remote_asr_error",
                "transcript": None,
                "message": f"Remote ASR error ({type(exc).__name__}). Never fabricating transcript.",
            }

    def transcribe_audio_candidates(
        self, audio_bytes: bytes, content_type: str = "audio/webm", current_route: str = ""
    ) -> Dict[str, Any]:
        """Provider-independent ASR adapter -> Correction Engine pipeline."""
        raw_res = self.transcribe_audio(audio_bytes, content_type=content_type)
        if not raw_res.get("success") or not raw_res.get("transcript"):
            return {
                **raw_res,
                "candidates": [],
                "corrected_transcript": None,
                "applied_corrections": [],
            }
        corr = MistakeCorrectionEngine().correct(raw_res["transcript"], current_route=current_route)
        return {
            **raw_res,
            "candidates": [raw_res["transcript"]],
            "original_transcript": corr["original_transcript"],
            "corrected_transcript": corr["corrected_transcript"],
            "applied_corrections": corr["applied_corrections"],
        }

    def synthesize_speech(self, text: str, language: str = "ta") -> Dict[str, Any]:
        settings = get_settings()
        if not settings.is_live_tts_configured:
            return {
                "success": False,
                "mode": "browser_speech_synthesis",
                "audio_base64": None,
                "message": (
                    "Remote TTS (sulabhkatiyar/indic-tiny-tts-tamil) is not configured. "
                    "Frontend should use browser speechSynthesis fallback."
                ),
            }

        headers = {"Content-Type": "application/json"}
        if settings.TTS_API_KEY.strip():
            headers["Authorization"] = f"Bearer {settings.TTS_API_KEY.strip()}"

        try:
            resp = httpx.post(
                settings.TTS_BASE_URL.strip(),
                headers=headers,
                json={"inputs": text, "language": language},
                timeout=30,
            )
            resp.raise_for_status()
            audio_b64 = base64.b64encode(resp.content).decode("ascii")
            return {
                "success": True,
                "mode": "remote_neural_tts",
                "model": settings.TTS_MODEL,
                "content_type": resp.headers.get("content-type", "audio/wav"),
                "audio_base64": audio_b64,
            }
        except Exception as exc:
            return {
                "success": False,
                "mode": "remote_tts_error",
                "audio_base64": None,
                "message": f"Remote TTS failed ({type(exc).__name__}); use browser speechSynthesis fallback.",
            }
