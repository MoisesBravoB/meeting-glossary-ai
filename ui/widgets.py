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
    """Compact audio meter that confirms system audio is being captured."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._level = 0.0
        self.setFixedSize(64, 4)
        self.setToolTip("Nivel de audio del sistema")

    def set_level(self, level: float) -> None:
        self._level = max(0.0, min(1.0, float(level)))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#34343c"))
        painter.drawRoundedRect(rect, 2, 2)

        fill_width = int(rect.width() * self._level)
        if fill_width > 0:
            color = QColor("#30d158") if self._level < 0.75 else QColor("#ff9f0a")
            painter.setBrush(color)
            painter.drawRoundedRect(0, 0, fill_width, rect.height(), 2, 2)


class TermCard(QFrame):
    """Visual card showing a technical term and its expandable explanation."""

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
        layout.setContentsMargins(15, 14, 15, 10)
        layout.setSpacing(9)

        header = QHBoxLayout()
        header.setSpacing(10)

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

        self.detail_box = QLabel("")
        self.detail_box.setObjectName("TermDetailBox")
        self.detail_box.setWordWrap(True)
        self.detail_box.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.detail_box.hide()
        layout.addWidget(self.detail_box)

        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 0, 0)
        self.detail_btn = QPushButton("Más información")
        self.detail_btn.setObjectName("DetailButton")
        self.detail_btn.setCursor(Qt.PointingHandCursor)
        self.detail_btn.clicked.connect(self._on_detail_clicked)
        footer.addWidget(self.detail_btn)
        footer.addStretch(1)
        layout.addLayout(footer)

    def _on_detail_clicked(self) -> None:
        if self._detail_loaded:
            self._detail_visible = not self._detail_visible
            self.detail_box.setVisible(self._detail_visible)
            self.detail_btn.setText(
                "Ocultar detalle" if self._detail_visible else "Más información"
            )
            return

        self.detail_btn.setEnabled(False)
        self.detail_btn.setText("Consultando…")
        self.detail_requested.emit(self.card_id, self.explanation)

    def set_detail(self, text: str) -> None:
        self._detail_loaded = True
        self._detail_visible = True
        self.detail_box.setText(text)
        self.detail_box.show()
        self.detail_btn.setEnabled(True)
        self.detail_btn.setText("Ocultar detalle")

    def set_detail_error(self, message: str) -> None:
        self.detail_box.setText(message)
        self.detail_box.show()
        self.detail_btn.setEnabled(True)
        self.detail_btn.setText("Reintentar")


class SettingsDialog(QDialog):
    """Modal dialog for Groq, audio, model, and overlay preferences."""

    def __init__(
        self, config: AppConfig, parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Ajustes — Meeting Glossary AI")
        self.setMinimumWidth(520)
        self._config = config

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 22)
        layout.setSpacing(16)

        title = QLabel("Ajustes")
        title.setObjectName("DialogTitle")
        subtitle = QLabel("Personaliza la escucha y la experiencia del asistente")
        subtitle.setObjectName("DialogSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        divider = QFrame()
        divider.setObjectName("Divider")
        layout.addWidget(divider)

        form = QFormLayout()
        form.setHorizontalSpacing(22)
        form.setVerticalSpacing(15)
        form.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        # Field growth policy removed for PySide6 compatibility

        key_row = QHBoxLayout()
        key_row.setSpacing(8)
        self.api_key_edit = QLineEdit(config.groq_api_key)
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        self.api_key_edit.setPlaceholderText("gsk_...")
        self.api_key_edit.setMinimumHeight(36)
        self.toggle_key_btn = QPushButton("Mostrar")
        self.toggle_key_btn.setObjectName("SecondaryButton")
        self.toggle_key_btn.setFixedWidth(78)
        self.toggle_key_btn.clicked.connect(self._toggle_key_visibility)
        key_row.addWidget(self.api_key_edit, 1)
        key_row.addWidget(self.toggle_key_btn)
        form.addRow("Groq API Key", key_row)

        device_row = QHBoxLayout()
        device_row.setSpacing(8)
        self.device_combo = QComboBox()
        self.device_combo.setMinimumHeight(36)
        refresh_btn = QPushButton("Actualizar")
        refresh_btn.setObjectName("SecondaryButton")
        refresh_btn.setFixedWidth(86)
        refresh_btn.setToolTip("Actualizar dispositivos de audio")
        refresh_btn.clicked.connect(self._populate_devices)
        device_row.addWidget(self.device_combo, 1)
        device_row.addWidget(refresh_btn)
        form.addRow("Audio del sistema", device_row)
        self._populate_devices()

        self.lang_combo = QComboBox()
        self.lang_combo.setMinimumHeight(36)
        self.lang_combo.addItem("Español (recomendado + Spanglish)", "es")
        self.lang_combo.addItem("Detección automática", "auto")
        self.lang_combo.addItem("Inglés (English)", "en")
        language_index = self.lang_combo.findData(config.language)
        if language_index >= 0:
            self.lang_combo.setCurrentIndex(language_index)
        form.addRow("Idioma de la reunión", self.lang_combo)

        self.llm_combo = QComboBox()
        self.llm_combo.setMinimumHeight(36)
        self.llm_combo.addItem(
            "openai/gpt-oss-20b · Rápido", "openai/gpt-oss-20b"
        )
        self.llm_combo.addItem(
            "openai/gpt-oss-120b · Más detallado", "openai/gpt-oss-120b"
        )
        model_index = self.llm_combo.findData(config.llm_model)
        if model_index >= 0:
            self.llm_combo.setCurrentIndex(model_index)
        form.addRow("Modelo de IA", self.llm_combo)

        self.vad_spin = QDoubleSpinBox()
        self.vad_spin.setMinimumHeight(36)
        self.vad_spin.setRange(0.002, 0.100)
        self.vad_spin.setSingleStep(0.002)
        self.vad_spin.setDecimals(3)
        self.vad_spin.setValue(config.vad_threshold)
        self.vad_spin.setToolTip(
            "Umbral de volumen para detectar voz. Redúcelo si el audio es muy bajo."
        )
        form.addRow("Umbral de voz (VAD)", self.vad_spin)

        opacity_row = QHBoxLayout()
        opacity_row.setSpacing(12)
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(55, 100)
        self.opacity_slider.setValue(int(round(config.opacity * 100)))
        self.opacity_value = QLabel(f"{self.opacity_slider.value()}%")
        self.opacity_value.setObjectName("TermCount")
        self.opacity_value.setFixedWidth(38)
        self.opacity_value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.opacity_slider.valueChanged.connect(
            lambda value: self.opacity_value.setText(f"{value}%")
        )
        opacity_row.addWidget(self.opacity_slider, 1)
        opacity_row.addWidget(self.opacity_value)
        form.addRow("Opacidad de la ventana", opacity_row)

        self.top_checkbox = QCheckBox(
            "Mantener visible sobre las demás ventanas"
        )
        self.top_checkbox.setChecked(config.always_on_top)
        form.addRow("", self.top_checkbox)

        layout.addLayout(form)
        layout.addSpacing(4)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        save_button = buttons.button(QDialogButtonBox.Save)
        cancel_button = buttons.button(QDialogButtonBox.Cancel)
        save_button.setText("Guardar cambios")
        save_button.setObjectName("StartButton")
        save_button.setDefault(True)
        save_button.setCursor(Qt.PointingHandCursor)
        cancel_button.setText("Cancelar")
        cancel_button.setObjectName("SecondaryButton")
        cancel_button.setCursor(Qt.PointingHandCursor)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _toggle_key_visibility(self) -> None:
        if self.api_key_edit.echoMode() == QLineEdit.Password:
            self.api_key_edit.setEchoMode(QLineEdit.Normal)
            self.toggle_key_btn.setText("Ocultar")
        else:
            self.api_key_edit.setEchoMode(QLineEdit.Password)
            self.toggle_key_btn.setText("Mostrar")

    def _populate_devices(self) -> None:
        self.device_combo.clear()
        self.device_combo.addItem("Salida predeterminada de Windows", None)
        try:
            devices = list_loopback_devices()
            for device in devices:
                suffix = " · Predeterminado" if device.is_default else ""
                self.device_combo.addItem(f"{device.name}{suffix}", device.index)
        except Exception as exc:
            self.device_combo.addItem(f"Sin dispositivos WASAPI: {exc}", None)

        if self._config.device_index is not None:
            device_index = self.device_combo.findData(self._config.device_index)
            if device_index >= 0:
                self.device_combo.setCurrentIndex(device_index)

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
