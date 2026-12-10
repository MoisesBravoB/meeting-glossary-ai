"""Speech-to-text transcription using Groq Whisper."""

from __future__ import annotations

import re
from typing import Optional

from groq import Groq

# Common Whisper hallucinations on brief or noisy audio segments.
_HALLUCINATION_PATTERNS = (
    "gracias por ver",
    "suscribete",
    "suscríbete",
    "subtitulos realizados por",
    "subtítulos realizados por",
    "amara.org",
    "thank you for watching",
    "thanks for watching",
    "please subscribe",
    "you",
)

_DEFAULT_WHISPER_PROMPT = (
    "Reunión técnica de trabajo. Puede mezclar español con términos técnicos "
    "en inglés como API, Kubernetes, Docker, CI/CD, deploy, latencia, webhook, "
    "microservicios, cache, SQL, OAuth, JWT, cloud."
)


def is_likely_hallucination(text: str) -> bool:
    cleaned = re.sub(r"[^\w\s]", "", text.strip().lower()).strip()
    if len(cleaned) < 4:
        return True
    for pattern in _HALLUCINATION_PATTERNS:
        if cleaned == pattern or cleaned.startswith(pattern + " "):
            return True
    return False


class GroqTranscriber:
    """Transcribes in-memory WAV audio chunks via Groq's Whisper API."""

    def __init__(
        self,
        api_key: str,
        model: str = "whisper-large-v3-turbo",
        language: str = "es",
        client: Optional[Groq] = None,
    ) -> None:
        self.model = model
        self.language = language
        self._client = client or Groq(api_key=api_key)

    def transcribe_wav(self, wav_bytes: bytes) -> str:
        kwargs = {
            "file": ("segment.wav", wav_bytes),
            "model": self.model,
            "prompt": _DEFAULT_WHISPER_PROMPT,
            "temperature": 0.0,
            "response_format": "json",
        }
        if self.language and self.language != "auto":
            kwargs["language"] = self.language

        result = self._client.audio.transcriptions.create(**kwargs)
        text = getattr(result, "text", "") or ""
        text = text.strip()
        if not text or is_likely_hallucination(text):
            return ""
        return text
