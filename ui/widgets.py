"""Reusable PySide6 UI widgets for Meeting Glossary AI."""

from __future__ import annotations

import uuid
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ai.memory import TermExplanation
from audio.capture import list_loopback_devices
from config import AppConfig


class AudioLevelBar(QWidget):
    """Compact horizontal audio level meter so the user sees Zoom audio is being captured."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._level = 0.0
        self.setFixedHeight(6)
        self.setMinimumWidth(80)

    def set_level(self, level: float) -> None:
        self._level = max(0.0, min(1.0, float(level)))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#232734"))
        painter.drawRoundedRect(rect, 3, 3)

        fill_w = int(rect.width() * self._level)
        if fill_w > 0:
            color = QColor("#22c55e") if self._level < 0.75 else QColor("#f59e0b")
            painter.setBrush(color)
            painter.drawRoundedRect(0, 0, fill_w, rect.height(), 3, 3)


class TermCard(QFrame):
    """Visual card showing a single explained technical term with an expandable 'Más info' section."""

    detail_requested = Signal(str, object)  # (card_id, TermExplanation)

    def __init__(
        self, explanation: TermExplanation, parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.card_id = uuid.uuid4().hex[:10]
        self.explanation = explanation
        self._detail_loaded = False
        self._detail_visible = False

        self.setObjectName("TermCard")
        self.setFrameShape(QFrame.StyledPanel)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        header = QHBoxLayout()
        header.setSpacing(8)

        title = QLabel(explanation.term)
        title.setObjectName("TermTitle")
        title.setWordWrap(True)
        title.setTextInteractionFlags(Qt.TextSelectableByMouse)

        badge = QLabel(explanation.category)
        badge.setObjectName("CategoryBadge")
        badge.setAlignment(Qt.AlignCenter)

        header.addWidget(title, 1)
        header.addWidget(badge, 0, Qt.AlignTop)
        layout.addLayout(header)

        summary = QLabel(explanation.summary)
        summary.setObjectName("TermSummary")
        summary.setWordWrap(True)
        summary.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(summary)

        if explanation.context:
            context = QLabel(f"En la reunión: {explanation.context}")
            context.setObjectName("TermContext")
            context.setWordWrap(True)
            context.setTextInteractionFlags(Qt.TextSelectableByMouse)
            layout.addWidget(context)

        # Expandable detail container (hidden until requested)
        self.detail_box = QLabel("")
        self.detail_box.setObjectName("TermDetailBox")
        self.detail_box.setWordWrap(True)
        self.detail_box.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.detail_box.hide()
        layout.addWidget(self.detail_box)

        # Footer action row
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 2, 0, 0)
        footer.addStretch(1)

        self.detail_btn = QPushButton("🔍 Más info")
        self.detail_btn.setObjectName("DetailButton")
        self.detail_btn.setCursor(Qt.PointingHandCursor)
        self.detail_btn.clicked.connect(self._on_detail_clicked)
        footer.addWidget(self.detail_btn)
        layout.addLayout(footer)

    def _on_detail_clicked(self) -> None:
        if self._detail_loaded:
            self._detail_visible = not self._detail_visible
            self.detail_box.setVisible(self._detail_visible)
            self.detail_btn.setText(
                "▲ Ocultar detalle" if self._detail_visible else "▼ Ver detalle"
            )
            return

        self.detail_btn.setEnabled(False)
        self.detail_btn.setText("Consultando IA...")
        self.detail_requested.emit(self.card_id, self.explanation)

    def set_detail(self, text: str) -> None:
        self._detail_loaded = True
        self._detail_visible = True
        self.detail_box.setText(text)
        self.detail_box.show()
        self.detail_btn.setEnabled(True)
        self.detail_btn.setText("▲ Ocultar detalle")

    def set_detail_error(self, message: str) -> None:
        self.detail_box.setText(message)
        self.detail_box.show()
        self.detail_btn.setEnabled(True)
        self.detail_btn.setText("↻ Reintentar más info")


class SettingsDialog(QDialog):
    """Modal dialog to configure Groq API Key, audio output device, models, and overlay options."""

    def __init__(
        self, config: AppConfig, parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Ajustes — Meeting Glossary AI")
        self.setMinimumWidth(460)
        self._config = config

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        # Groq API Key
        key_row = QHBoxLayout()
        self.api_key_edit = QLineEdit(config.groq_api_key)
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        self.api_key_edit.setPlaceholderText("gsk_...")
        toggle_btn = QPushButton("Ver")
        toggle_btn.setFixedWidth(48)
        toggle_btn.clicked.connect(self._toggle_key_visibility)
        key_row.addWidget(self.api_key_edit, 1)
        key_row.addWidget(toggle_btn)
        form.addRow("Groq API Key:", key_row)

        # Audio Loopback Device
        dev_row = QHBoxLayout()
        self.device_combo = QComboBox()
        refresh_btn = QPushButton("↻")
        refresh_btn.setFixedWidth(34)
        refresh_btn.setToolTip("Actualizar dispositivos de audio")
        refresh_btn.clicked.connect(self._populate_devices)
        dev_row.addWidget(self.device_combo, 1)
        dev_row.addWidget(refresh_btn)
        form.addRow("Audio del sistema:", dev_row)
        self._populate_devices()

        # Language
        self.lang_combo = QComboBox()
        self.lang_combo.addItem("Español (recomendado + Spanglish)", "es")
        self.lang_combo.addItem("Auto-detectar idioma", "auto")
        self.lang_combo.addItem("Inglés (English)", "en")
        idx = self.lang_combo.findData(config.language)
        if idx >= 0:
            self.lang_combo.setCurrentIndex(idx)
        form.addRow("Idioma reunión:", self.lang_combo)

        # LLM Model
        self.llm_combo = QComboBox()
        self.llm_combo.addItem("openai/gpt-oss-20b (Ultra rápido / gratis)", "openai/gpt-oss-20b")
        self.llm_combo.addItem("openai/gpt-oss-120b (Más detallado / gratis)", "openai/gpt-oss-120b")
        llm_idx = self.llm_combo.findData(config.llm_model)
        if llm_idx >= 0:
            self.llm_combo.setCurrentIndex(llm_idx)
        form.addRow("Modelo IA:", self.llm_combo)

        # VAD sensitivity
        self.vad_spin = QDoubleSpinBox()
        self.vad_spin.setRange(0.002, 0.100)
        self.vad_spin.setSingleStep(0.002)
        self.vad_spin.setDecimals(3)
        self.vad_spin.setValue(config.vad_threshold)
        self.vad_spin.setToolTip(
            "Umbral de volumen para detectar voz. Bájalo si el audio de Zoom está muy bajo."
        )
        form.addRow("Umbral de voz (VAD):", self.vad_spin)

        # Opacity
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(55, 100)
        self.opacity_slider.setValue(int(round(config.opacity * 100)))
        form.addRow("Opacidad ventana:", self.opacity_slider)

        # Always on top
        self.top_checkbox = QCheckBox("Mantener siempre visible sobre Zoom y otras ventanas")
        self.top_checkbox.setChecked(config.always_on_top)
        form.addRow("", self.top_checkbox)

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _toggle_key_visibility(self) -> None:
        if self.api_key_edit.echoMode() == QLineEdit.Password:
            self.api_key_edit.setEchoMode(QLineEdit.Normal)
        else:
            self.api_key_edit.setEchoMode(QLineEdit.Password)

    def _populate_devices(self) -> None:
        self.device_combo.clear()
        self.device_combo.addItem("Salida predeterminada de Windows (automático)", None)
        try:
            devices = list_loopback_devices()
            for dev in devices:
                suffix = " ★" if dev.is_default else ""
                self.device_combo.addItem(f"{dev.name}{suffix}", dev.index)
        except Exception as exc:
            self.device_combo.addItem(f"(Sin dispositivos WASAPI: {exc})", None)

        if self._config.device_index is not None:
            idx = self.device_combo.findData(self._config.device_index)
            if idx >= 0:
                self.device_combo.setCurrentIndex(idx)

    def build_updated_config(self) -> AppConfig:
        return AppConfig(
            groq_api_key=self.api_key_edit.text().strip(),
            language=self.lang_combo.currentData(),
            whisper_model=self._config.whisper_model,
            llm_model=self.llm_combo.currentData(),
            device_index=self.device_combo.currentData(),
            opacity=self.opacity_slider.value() / 100.0,
            always_on_top=self.top_checkbox.isChecked(),
            vad_threshold=float(self.vad_spin.value()),
            min_speech_seconds=self._config.min_speech_seconds,
            max_speech_seconds=self._config.max_speech_seconds,
            silence_cut_seconds=self._config.silence_cut_seconds,
        )
