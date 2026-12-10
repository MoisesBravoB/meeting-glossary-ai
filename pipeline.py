"""Real-time audio-to-explanation pipeline using Qt signals and background worker thread."""

from __future__ import annotations

import queue
import threading
import time
from typing import Optional

from PySide6.QtCore import QObject, Signal

from ai.explainer import GroqExplainer
from ai.memory import MeetingMemory, TermExplanation
from ai.transcriber import GroqTranscriber
from audio.capture import LoopbackAudioCapture
from audio.vad_segmenter import SpeechSegmenter
from config import AppConfig, get_app_dir


class AssistantPipeline(QObject):
    """Connects WASAPI Loopback -> SpeechSegmenter -> Groq STT -> Groq LLM -> UI."""

    status_changed = Signal(str, str)  # (state: idle|listening|processing|error, message)
    audio_level = Signal(float)  # normalized RMS 0.0 - 1.0
    transcript_received = Signal(str)
    terms_explained = Signal(list)  # list[TermExplanation]
    term_detail_ready = Signal(str, str)  # (card_id, detailed_text)
    term_detail_error = Signal(str, str)  # (card_id, error_message)
    error_occurred = Signal(str)

    def __init__(self, config: AppConfig, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.config = config
        self.memory = MeetingMemory()

        self._capture: Optional[LoopbackAudioCapture] = None
        self._segmenter: Optional[SpeechSegmenter] = None
        self._transcriber: Optional[GroqTranscriber] = None
        self._explainer: Optional[GroqExplainer] = None

        self._segment_queue: "queue.Queue[Optional[bytes]]" = queue.Queue(maxsize=6)
        self._worker_thread: Optional[threading.Thread] = None
        self._running = threading.Event()
        self._log_file = None

    @property
    def is_running(self) -> bool:
        return self._running.is_set()

    def update_config(self, config: AppConfig) -> None:
        was_running = self.is_running
        if was_running:
            self.stop()
        self.config = config
        if was_running:
            self.start()

    def clear_memory(self) -> None:
        self.memory.clear()

    def request_term_detail(
        self, card_id: str, explanation: TermExplanation
    ) -> None:
        """Fetch a deeper explanation for a term in a background thread without blocking audio."""
        api_key = self.config.groq_api_key.strip()
        if not api_key:
            self.term_detail_error.emit(
                card_id, "Configura tu API Key de Groq en Ajustes."
            )
            return

        model = self.config.llm_model
        recent_context = self.memory.get_recent_context()

        def _fetch() -> None:
            try:
                explainer = GroqExplainer(api_key=api_key, model=model)
                detail = explainer.explain_term_in_detail(
                    term=explanation.term,
                    summary=explanation.summary,
                    context=explanation.context,
                    recent_context=recent_context,
                )
                if detail:
                    self.term_detail_ready.emit(card_id, detail)
                else:
                    self.term_detail_error.emit(
                        card_id, "No se recibió detalle adicional."
                    )
            except Exception as exc:
                self.term_detail_error.emit(
                    card_id, f"No se pudo obtener más info: {str(exc)[:100]}"
                )

        threading.Thread(
            target=_fetch, name=f"DetailWorker-{card_id}", daemon=True
        ).start()

    def start(self) -> None:
        if self._running.is_set():
            return

        if not self.config.groq_api_key.strip():
            msg = "Configura tu API Key de Groq en Ajustes antes de iniciar."
            self.status_changed.emit("error", msg)
            self.error_occurred.emit(msg)
            return

        # Open transcript log file
        try:
            self._log_file = open(get_app_dir() / "transcript.log", "a", encoding="utf-8")
        except Exception:
            self._log_file = None

        # Drain any stale items
        while not self._segment_queue.empty():
            try:
                self._segment_queue.get_nowait()
            except queue.Empty:
                break

        self._segmenter = SpeechSegmenter(
            rms_threshold=self.config.vad_threshold,
            min_speech_seconds=self.config.min_speech_seconds,
            max_speech_seconds=self.config.max_speech_seconds,
            silence_cut_seconds=self.config.silence_cut_seconds,
        )
        self._transcriber = GroqTranscriber(
            api_key=self.config.groq_api_key,
            model=self.config.whisper_model,
            language=self.config.language,
        )
        self._explainer = GroqExplainer(
            api_key=self.config.groq_api_key,
            model=self.config.llm_model,
        )

        self._capture = LoopbackAudioCapture(
            on_audio_chunk=self._handle_audio_chunk,
            device_index=self.config.device_index,
        )

        try:
            device_name = self._capture.start()
        except Exception as exc:
            msg = f"Error al iniciar audio del sistema: {exc}"
            self.status_changed.emit("error", msg)
            self.error_occurred.emit(msg)
            # Close log file if opened
            if self._log_file is not None:
                self._log_file.close()
                self._log_file = None
            return

        self._running.set()
        self._worker_thread = threading.Thread(
            target=self._worker_loop, name="GroqWorker", daemon=True
        )
        self._worker_thread.start()
        self.status_changed.emit("listening", f"Escuchando: {device_name}")

    def stop(self) -> None:
        if not self._running.is_set():
            return

        self._running.clear()

        if self._capture is not None:
            self._capture.stop()
            self._capture = None

        if self._segmenter is not None:
            self._segmenter.reset()

        try:
            self._segment_queue.put_nowait(None)
        except queue.Full:
            pass

        if self._worker_thread is not None:
            self._worker_thread.join(timeout=2.0)
            self._worker_thread = None

        self.audio_level.emit(0.0)
        self.status_changed.emit("idle", "En pausa")

        # Close transcript log file
        if self._log_file is not None:
            try:
                self._log_file.flush()
                self._log_file.close()
            except Exception:
                pass
            self._log_file = None

    def _handle_audio_chunk(self, mono_16k, rms: float) -> None:
        if not self._running.is_set() or self._segmenter is None:
            return

        # Scale RMS gently for visual meter (typical speech RMS is 0.02 - 0.20)
        level = min(1.0, rms * 5.0)
        self.audio_level.emit(level)

        wav_bytes = self._segmenter.feed(mono_16k, rms=rms)
        if wav_bytes is not None:
            try:
                self._segment_queue.put_nowait(wav_bytes)
            except queue.Full:
                # Drop oldest segment to stay real-time
                try:
                    self._segment_queue.get_nowait()
                    self._segment_queue.put_nowait(wav_bytes)
                except queue.Empty:
                    pass

    def _worker_loop(self) -> None:
        while self._running.is_set():
            try:
                wav_bytes = self._segment_queue.get(timeout=0.3)
            except queue.Empty:
                continue

            if wav_bytes is None or not self._running.is_set():
                break

            self._process_segment(wav_bytes)

    def _process_segment(self, wav_bytes: bytes) -> None:
        if self._transcriber is None or self._explainer is None:
            return

        try:
            self.status_changed.emit("processing", "Transcribiendo...")
            text = self._transcriber.transcribe_wav(wav_bytes)
            if not text:
                if self._running.is_set():
                    self.status_changed.emit("listening", "Escuchando...")
                return

            self.transcript_received.emit(text)
            # Escribir en el archivo de transcripción
            if self._log_file is not None:
                try:
                    self._log_file.write(text + "\n")
                    self._log_file.flush()
                except Exception:
                    pass
            recent_context = self.memory.get_recent_context()
            seen_terms = self.memory.get_seen_term_names()
            self.memory.add_transcript(text)

            self.status_changed.emit("processing", "Analizando términos técnicos...")
            candidates = self._explainer.explain_new_terms(
                latest_transcript=text,
                recent_context=recent_context,
                already_explained=seen_terms,
            )
            new_terms = self.memory.filter_and_remember(candidates)
            if new_terms:
                self.terms_explained.emit(new_terms)

            if self._running.is_set():
                self.status_changed.emit("listening", "Escuchando...")

        except Exception as exc:
            err_str = str(exc)
            if "429" in err_str or "rate_limit" in err_str.lower():
                self.status_changed.emit(
                    "error", "Límite temporal de Groq (429). Esperando 5s..."
                )
                time.sleep(5.0)
                if self._running.is_set():
                    self.status_changed.emit("listening", "Escuchando...")
            else:
                self.status_changed.emit("error", f"Error Groq: {err_str[:90]}")
                self.error_occurred.emit(err_str)