"""Configuration management for Meeting Glossary AI."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


def _is_dir_writable(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_test.tmp"
        probe.write_text("", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def get_app_dir() -> Path:
    """Return persistent directory for config.json.

    In frozen (.exe) mode:
    - If a portable config.json exists next to the executable and the folder is
      writable, keep using that directory.
    - Otherwise store user config in %APPDATA%\\MeetingGlossaryAI so settings
      persist across updates and work even when installed in Program Files.
    """
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        if (exe_dir / "config.json").exists() and _is_dir_writable(exe_dir):
            return exe_dir
        appdata = os.getenv("APPDATA")
        if appdata:
            user_dir = Path(appdata) / "MeetingGlossaryAI"
            user_dir.mkdir(parents=True, exist_ok=True)
            return user_dir
        return exe_dir
    return Path(__file__).resolve().parent


def get_resource_path(relative_path: str) -> Path:
    """Return path to bundled assets (handles PyInstaller _MEIPASS and source mode)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    candidate = base / relative_path
    if candidate.exists():
        return candidate
    if getattr(sys, "frozen", False):
        exe_candidate = Path(sys.executable).resolve().parent / relative_path
        if exe_candidate.exists():
            return exe_candidate
    return get_app_dir() / relative_path


APP_DIR = get_app_dir()
CONFIG_FILE = APP_DIR / "config.json"


_DEPRECATED_MODEL_MAP = {
    "llama-3.1-8b-instant": "openai/gpt-oss-20b",
    "llama-3.3-70b-versatile": "openai/gpt-oss-120b",
}


@dataclass
class AppConfig:
    groq_api_key: str = ""
    language: str = "es"  # "es", "en", or "auto"
    whisper_model: str = "whisper-large-v3-turbo"
    llm_model: str = "openai/gpt-oss-20b"
    device_index: Optional[int] = None  # None = default Windows loopback output
    opacity: float = 0.94
    always_on_top: bool = True
    vad_threshold: float = 0.012  # RMS threshold (0.0 - 1.0)
    min_speech_seconds: float = 2.0
    max_speech_seconds: float = 9.0
    silence_cut_seconds: float = 0.85

    @classmethod
    def load(cls) -> "AppConfig":
        load_dotenv(APP_DIR / ".env")
        data: dict = {}
        if CONFIG_FILE.exists():
            try:
                data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                data = {}

        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        cfg = cls(**filtered)

        if cfg.llm_model in _DEPRECATED_MODEL_MAP:
            cfg.llm_model = _DEPRECATED_MODEL_MAP[cfg.llm_model]

        env_key = os.getenv("GROQ_API_KEY", "").strip()
        if not cfg.groq_api_key and env_key:
            cfg.groq_api_key = env_key

        return cfg

    def save(self) -> None:
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(
            json.dumps(asdict(self), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
