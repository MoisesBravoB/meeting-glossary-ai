"""Voice Activity Detection (VAD) and speech chunk segmentation in pure NumPy."""

from __future__ import annotations

import io
import wave
from typing import List, Optional

import numpy as np

from audio.capture import TARGET_SAMPLE_RATE


def float32_to_wav_bytes(
    audio: np.ndarray, sample_rate: int = TARGET_SAMPLE_RATE
) -> bytes:
    """Encode mono float32 [-1.0, 1.0] numpy array to 16-bit PCM WAV bytes in memory."""
    clipped = np.clip(audio, -1.0, 1.0)
    pcm16 = (clipped * 32767.0).astype(np.int16)

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16.tobytes())
    return buffer.getvalue()


class SpeechSegmenter:
    """Accumulates 16kHz mono audio and emits WAV segments on natural pauses or max length.

    Designed for clean system loopback audio (Zoom, Meet, Teams, videos) so it avoids
    sending silence to Groq Whisper and keeps request frequency within free-tier limits.
    """

    def __init__(
        self,
        sample_rate: int = TARGET_SAMPLE_RATE,
        rms_threshold: float = 0.012,
        min_speech_seconds: float = 2.0,
        max_speech_seconds: float = 9.0,
        silence_cut_seconds: float = 0.85,
        pre_roll_seconds: float = 0.3,
    ) -> None:
        self.sample_rate = sample_rate
        self.rms_threshold = rms_threshold
        self.min_speech_samples = int(min_speech_seconds * sample_rate)
        self.max_speech_samples = int(max_speech_seconds * sample_rate)
        self.silence_cut_samples = int(silence_cut_seconds * sample_rate)
        self.pre_roll_samples = int(pre_roll_seconds * sample_rate)

        self._pre_roll: List[np.ndarray] = []
        self._pre_roll_len: int = 0
        self._speech_chunks: List[np.ndarray] = []
        self._speech_len: int = 0
        self._trailing_silence_samples: int = 0
        self._in_speech: bool = False

    def reset(self) -> None:
        self._pre_roll.clear()
        self._pre_roll_len = 0
        self._speech_chunks.clear()
        self._speech_len = 0
        self._trailing_silence_samples = 0
        self._in_speech = False

    def feed(self, chunk: np.ndarray, rms: Optional[float] = None) -> Optional[bytes]:
        """Feed a mono 16kHz float32 chunk. Returns WAV bytes when a full segment is ready."""
        if len(chunk) == 0:
            return None

        if rms is None:
            rms = float(np.sqrt(np.mean(chunk * chunk)))

        is_voice = rms >= self.rms_threshold

        if not self._in_speech:
            if is_voice:
                self._in_speech = True
                if self._pre_roll:
                    self._speech_chunks.extend(self._pre_roll)
                    self._speech_len += self._pre_roll_len
                    self._pre_roll.clear()
                    self._pre_roll_len = 0
                self._speech_chunks.append(chunk)
                self._speech_len += len(chunk)
                self._trailing_silence_samples = 0
            else:
                self._pre_roll.append(chunk)
                self._pre_roll_len += len(chunk)
                while self._pre_roll_len > self.pre_roll_samples and len(self._pre_roll) > 1:
                    removed = self._pre_roll.pop(0)
                    self._pre_roll_len -= len(removed)
            return None

        # Currently inside a speech segment
        self._speech_chunks.append(chunk)
        self._speech_len += len(chunk)

        if is_voice:
            self._trailing_silence_samples = 0
        else:
            self._trailing_silence_samples += len(chunk)

        reached_max = self._speech_len >= self.max_speech_samples
        paused_long_enough = (
            self._trailing_silence_samples >= self.silence_cut_samples
            and self._speech_len >= self.min_speech_samples
        )
        abandoned_short_noise = (
            self._trailing_silence_samples >= self.silence_cut_samples
            and self._speech_len < self.min_speech_samples
        )

        if abandoned_short_noise:
            self.reset()
            return None

        if reached_max or paused_long_enough:
            return self.flush()

        return None

    def flush(self) -> Optional[bytes]:
        """Force-emit whatever speech is currently buffered if it meets minimum length."""
        if not self._speech_chunks or self._speech_len < self.min_speech_samples:
            self.reset()
            return None

        combined = np.concatenate(self._speech_chunks)
        self.reset()
        return float32_to_wav_bytes(combined, sample_rate=self.sample_rate)
