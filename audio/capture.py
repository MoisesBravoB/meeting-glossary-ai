"""Windows WASAPI Loopback audio capture using PyAudioWPatch."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional

import numpy as np

TARGET_SAMPLE_RATE = 16000


@dataclass
class AudioDeviceInfo:
    index: int
    name: str
    channels: int
    sample_rate: int
    is_default: bool = False


def downmix_and_resample(
    pcm_bytes: bytes,
    channels: int,
    orig_sample_rate: int,
    target_sample_rate: int = TARGET_SAMPLE_RATE,
) -> np.ndarray:
    """Convert raw int16 interleaved PCM bytes to mono float32 [-1.0, 1.0] at target_sample_rate."""
    audio = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    if channels > 1:
        usable_len = (len(audio) // channels) * channels
        audio = audio[:usable_len].reshape(-1, channels).mean(axis=1)

    if len(audio) == 0 or orig_sample_rate == target_sample_rate:
        return audio

    target_len = int(round(len(audio) * target_sample_rate / orig_sample_rate))
    if target_len <= 0:
        return np.array([], dtype=np.float32)

    old_indices = np.linspace(0.0, len(audio) - 1, num=len(audio), dtype=np.float64)
    new_indices = np.linspace(0.0, len(audio) - 1, num=target_len, dtype=np.float64)
    return np.interp(new_indices, old_indices, audio).astype(np.float32)


def _import_pyaudio():
    try:
        import pyaudiowpatch as pyaudio  # type: ignore
        return pyaudio
    except ImportError as exc:
        raise RuntimeError(
            "PyAudioWPatch no está instalado. Instálalo en Windows con: pip install PyAudioWPatch"
        ) from exc


def list_loopback_devices() -> List[AudioDeviceInfo]:
    """Return available Windows WASAPI loopback devices (system audio outputs)."""
    pyaudio = _import_pyaudio()
    devices: List[AudioDeviceInfo] = []

    with pyaudio.PyAudio() as p:
        try:
            wasapi_info = p.get_host_api_info_by_type(pyaudio.paWASAPI)
        except OSError as exc:
            raise RuntimeError(
                "No se encontró WASAPI en este sistema. La captura loopback requiere Windows."
            ) from exc

        default_out = p.get_device_info_by_index(wasapi_info["defaultOutputDevice"])
        default_name = default_out.get("name", "")

        for loopback in p.get_loopback_device_info_generator():
            name = loopback["name"]
            is_default = default_name and default_name in name
            devices.append(
                AudioDeviceInfo(
                    index=int(loopback["index"]),
                    name=name,
                    channels=max(1, int(loopback["maxInputChannels"])),
                    sample_rate=int(round(loopback["defaultSampleRate"])),
                    is_default=bool(is_default),
                )
            )

    # Put the default output device first for convenience.
    devices.sort(key=lambda d: (not d.is_default, d.name.lower()))
    return devices


class LoopbackAudioCapture:
    """Streams system audio from a Windows WASAPI loopback device."""

    def __init__(
        self,
        on_audio_chunk: Callable[[np.ndarray, float], None],
        device_index: Optional[int] = None,
        chunk_ms: int = 100,
    ) -> None:
        self._on_audio_chunk = on_audio_chunk
        self._device_index = device_index
        self._chunk_ms = chunk_ms
        self._pyaudio = None
        self._stream = None
        self._channels = 2
        self._sample_rate = 48000
        self.active_device_name: str = ""

    def _resolve_device(self, p, pyaudio_mod) -> dict:
        if self._device_index is not None:
            info = p.get_device_info_by_index(self._device_index)
            if info.get("isLoopbackDevice", False):
                return info

        wasapi_info = p.get_host_api_info_by_type(pyaudio_mod.paWASAPI)
        default_speakers = p.get_device_info_by_index(wasapi_info["defaultOutputDevice"])

        if default_speakers.get("isLoopbackDevice", False):
            return default_speakers

        for loopback in p.get_loopback_device_info_generator():
            if default_speakers["name"] in loopback["name"]:
                return loopback

        # Fallback: first available loopback device
        for loopback in p.get_loopback_device_info_generator():
            return loopback

        raise RuntimeError(
            "No se encontró ningún dispositivo de salida WASAPI Loopback disponible."
        )

    def start(self) -> str:
        if self._stream is not None:
            return self.active_device_name

        pyaudio = _import_pyaudio()
        self._pyaudio = pyaudio.PyAudio()
        try:
            device = self._resolve_device(self._pyaudio, pyaudio)
            self._channels = max(1, int(device["maxInputChannels"]))
            self._sample_rate = int(round(device["defaultSampleRate"]))
            self.active_device_name = str(device["name"])
            frames_per_buffer = max(256, int(self._sample_rate * self._chunk_ms / 1000))

            def _callback(in_data, frame_count, time_info, status):
                if in_data:
                    mono_16k = downmix_and_resample(
                        in_data,
                        channels=self._channels,
                        orig_sample_rate=self._sample_rate,
                        target_sample_rate=TARGET_SAMPLE_RATE,
                    )
                    if len(mono_16k) > 0:
                        rms = float(np.sqrt(np.mean(mono_16k * mono_16k)))
                        self._on_audio_chunk(mono_16k, rms)
                return (None, pyaudio.paContinue)

            self._stream = self._pyaudio.open(
                format=pyaudio.paInt16,
                channels=self._channels,
                rate=self._sample_rate,
                input=True,
                input_device_index=int(device["index"]),
                frames_per_buffer=frames_per_buffer,
                stream_callback=_callback,
            )
            self._stream.start_stream()
            return self.active_device_name
        except Exception:
            self.stop()
            raise

    def stop(self) -> None:
        if self._stream is not None:
            try:
                if self._stream.is_active():
                    self._stream.stop_stream()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

        if self._pyaudio is not None:
            try:
                self._pyaudio.terminate()
            except Exception:
                pass
            self._pyaudio = None
