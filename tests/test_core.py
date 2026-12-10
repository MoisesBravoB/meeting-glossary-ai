"""Unit tests for core audio, VAD, memory, transcriber, and explainer modules."""

from __future__ import annotations

import io
import json
import sys
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai.explainer import GroqExplainer, parse_explainer_response
from ai.memory import MeetingMemory, TermExplanation, normalize_term
from ai.transcriber import GroqTranscriber, is_likely_hallucination
from audio.capture import TARGET_SAMPLE_RATE, downmix_and_resample
from audio.vad_segmenter import SpeechSegmenter, float32_to_wav_bytes


class TestAudioAndVAD(unittest.TestCase):
    def test_downmix_and_resample_48k_stereo_to_16k_mono(self) -> None:
        # 0.5 seconds of 48kHz stereo int16 constant tone
        frames = 24000
        left = np.full(frames, 10000, dtype=np.int16)
        right = np.full(frames, 20000, dtype=np.int16)
        interleaved = np.empty(frames * 2, dtype=np.int16)
        interleaved[0::2] = left
        interleaved[1::2] = right

        mono_16k = downmix_and_resample(
            interleaved.tobytes(), channels=2, orig_sample_rate=48000
        )
        self.assertEqual(len(mono_16k), 8000)
        expected = 15000.0 / 32768.0
        self.assertAlmostEqual(float(np.mean(mono_16k)), expected, places=3)

    def test_wav_bytes_encoding(self) -> None:
        audio = np.zeros(1600, dtype=np.float32)
        wav_data = float32_to_wav_bytes(audio, sample_rate=TARGET_SAMPLE_RATE)
        with wave.open(io.BytesIO(wav_data), "rb") as wf:
            self.assertEqual(wf.getnchannels(), 1)
            self.assertEqual(wf.getsampwidth(), 2)
            self.assertEqual(wf.getframerate(), TARGET_SAMPLE_RATE)
            self.assertEqual(wf.getnframes(), 1600)

    def test_segmenter_ignores_silence_and_cuts_after_pause(self) -> None:
        seg = SpeechSegmenter(
            rms_threshold=0.05,
            min_speech_seconds=0.4,
            max_speech_seconds=2.0,
            silence_cut_seconds=0.2,
            pre_roll_seconds=0.1,
        )
        chunk_len = 1600  # 0.1s at 16kHz
        silence = np.zeros(chunk_len, dtype=np.float32)
        voice = np.full(chunk_len, 0.2, dtype=np.float32)

        # Pure silence emits nothing
        for _ in range(5):
            self.assertIsNone(seg.feed(silence))

        # 0.5s of voice (still speaking -> no emit yet)
        for _ in range(5):
            self.assertIsNone(seg.feed(voice))

        # 0.1s silence -> not enough yet
        self.assertIsNone(seg.feed(silence))
        # 0.2s silence -> triggers emit!
        wav_bytes = seg.feed(silence)
        self.assertIsNotNone(wav_bytes)
        assert wav_bytes is not None
        self.assertGreater(len(wav_bytes), 44)

    def test_segmenter_forces_cut_at_max_duration(self) -> None:
        seg = SpeechSegmenter(
            rms_threshold=0.05,
            min_speech_seconds=0.2,
            max_speech_seconds=0.5,
            silence_cut_seconds=0.3,
        )
        voice = np.full(1600, 0.2, dtype=np.float32)  # 0.1s
        emitted = None
        for _ in range(6):
            res = seg.feed(voice)
            if res is not None:
                emitted = res
                break
        self.assertIsNotNone(emitted)


class TestMemoryAndAI(unittest.TestCase):
    def test_memory_deduplicates_case_and_accents(self) -> None:
        self.assertEqual(normalize_term("Laténcia"), normalize_term("latencia"))
        mem = MeetingMemory(max_transcript_lines=3)
        t1 = TermExplanation("Kubernetes", "Cloud", "Orquestador", "Deploy")
        t2 = TermExplanation("kubernetes", "Cloud", "Repetido", "Otro")
        t3 = TermExplanation("CI/CD", "DevOps", "Integración continua", "Pipeline")

        first = mem.filter_and_remember([t1, t2, t3])
        self.assertEqual([t.term for t in first], ["Kubernetes", "CI/CD"])

        second = mem.filter_and_remember([t3])
        self.assertEqual(second, [])

    def test_hallucination_filter(self) -> None:
        self.assertTrue(is_likely_hallucination("Gracias por ver."))
        self.assertTrue(is_likely_hallucination("ok"))
        self.assertFalse(
            is_likely_hallucination("Vamos a migrar el backend a Kubernetes hoy.")
        )

    def test_transcriber_with_mock_client(self) -> None:
        fake_client = MagicMock()
        fake_client.audio.transcriptions.create.return_value = SimpleNamespace(
            text="Necesitamos revisar la latencia del webhook."
        )
        transcriber = GroqTranscriber(api_key="test", client=fake_client)
        result = transcriber.transcribe_wav(b"RIFF....")
        self.assertEqual(result, "Necesitamos revisar la latencia del webhook.")

    def test_explainer_parses_structured_json(self) -> None:
        raw = json.dumps(
            {
                "terms": [
                    {
                        "term": "Webhook",
                        "category": "Backend",
                        "summary": "Aviso automático que una app envía a otra cuando pasa un evento.",
                        "context": "Están revisando la demora de sus avisos automáticos.",
                    }
                ]
            }
        )
        parsed = parse_explainer_response(raw)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0].term, "Webhook")

        fake_client = MagicMock()
        fake_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=raw))]
        )
        explainer = GroqExplainer(api_key="test", client=fake_client)
        terms = explainer.explain_new_terms(
            latest_transcript="Revisemos la latencia del webhook",
            recent_context="",
            already_explained=[],
        )
        self.assertEqual(len(terms), 1)
        self.assertEqual(terms[0].category, "Backend")

    def test_explainer_handles_fenced_json_and_400_fallback(self) -> None:
        fenced = (
            'Aquí tienes:\n```json\n{"terms": [{"term": "Zustand", '
            '"category": "Frontend", "summary": "Librería ligera de estado en React.", '
            '"context": "Mencionada en state management."}]}\n```'
        )
        fake_client = MagicMock()
        fake_client.chat.completions.create.side_effect = [
            RuntimeError("Error code: 400 - Failed to validate JSON."),
            SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=fenced))]
            ),
        ]
        explainer = GroqExplainer(api_key="test", client=fake_client)
        terms = explainer.explain_new_terms(
            latest_transcript="Tenemos Zustand para state management",
            recent_context="",
            already_explained=[],
        )
        self.assertEqual(len(terms), 1)
        self.assertEqual(terms[0].term, "Zustand")
        self.assertEqual(fake_client.chat.completions.create.call_count, 2)

    def test_explainer_term_in_detail(self) -> None:
        fake_client = MagicMock()
        fake_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="• Qué es: Un gestor de estado ligero.\n• Ejemplo real: Como una pizarra compartida."
                    )
                )
            ]
        )
        explainer = GroqExplainer(api_key="test", client=fake_client)
        detail = explainer.explain_term_in_detail(
            term="Zustand",
            summary="Librería de estado en React.",
            context="State management",
        )
        self.assertIn("Qué es:", detail)
        self.assertIn("Ejemplo real:", detail)


if __name__ == "__main__":
    unittest.main()
