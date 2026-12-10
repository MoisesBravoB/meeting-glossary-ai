"""Main floating always-on-top overlay window for Meeting Glossary AI."""

from __future__ import annotations

from typing import Dict, List

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ai.memory import TermExplanation
from config import AppConfig, get_resource_path
from pipeline import AssistantPipeline
from ui.widgets import AudioLevelBar, SettingsDialog, TermCard

_STYLESHEET = """
QMainWindow, QWidget#CentralWidget {
    background-color: #11141d;
    color: #e5e7eb;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
QFrame#TopBar {
    background-color: #181c28;
    border-bottom: 1px solid #262c3d;
}
QLabel#StatusText {
    color: #9ca3af;
    font-size: 12px;
}
QPushButton {
    background-color: #232838;
    color: #f3f4f6;
    border: 1px solid #32394f;
    border-radius: 6px;
    padding: 6px 10px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #2d3448;
}
QPushButton#StartButton {
    background-color: #16a34a;
    border-color: #15803d;
    color: #ffffff;
}
QPushButton#StartButton:hover {
    background-color: #15803d;
}
QPushButton#StartButton[running="true"] {
    background-color: #dc2626;
    border-color: #b91c1c;
}
QPushButton#DetailButton {
    background-color: #1f293d;
    color: #93c5fd;
    border: 1px solid #2e4063;
    border-radius: 5px;
    padding: 3px 9px;
    font-size: 11px;
    font-weight: 600;
}
QPushButton#DetailButton:hover {
    background-color: #283652;
    color: #bfdbfe;
}
QPushButton#DetailButton:disabled {
    color: #6b7280;
    border-color: #262c3d;
}
QLineEdit#SearchInput {
    background-color: #181c28;
    border: 1px solid #2a3145;
    border-radius: 6px;
    padding: 6px 10px;
    color: #e5e7eb;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QWidget#CardsContainer {
    background-color: transparent;
}
QFrame#TermCard {
    background-color: #191e2b;
    border: 1px solid #293146;
    border-radius: 10px;
}
QLabel#TermTitle {
    color: #60a5fa;
    font-size: 15px;
    font-weight: 700;
}
QLabel#CategoryBadge {
    background-color: #24304a;
    color: #93c5fd;
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#TermSummary {
    color: #f3f4f6;
    font-size: 13px;
}
QLabel#TermContext {
    color: #9ca3af;
    font-size: 12px;
    font-style: italic;
}
QLabel#TermDetailBox {
    background-color: #121723;
    border: 1px solid #28334d;
    border-radius: 7px;
    padding: 8px 10px;
    color: #dbeafe;
    font-size: 12px;
}
QFrame#TranscriptBar {
    background-color: #151924;
    border-top: 1px solid #262c3d;
}
QLabel#TranscriptLabel {
    color: #9ca3af;
    font-size: 11px;
}
QLabel#EmptyHint {
    color: #6b7280;
    font-size: 13px;
    padding: 24px;
}
"""


class OverlayWindow(QMainWindow):
    """Floating window that stays above Zoom and displays explained technical terms."""

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self.config = config
        self.pipeline = AssistantPipeline(config, parent=self)
        self._cards: List[TermCard] = []
        self._cards_by_id: Dict[str, TermCard] = {}

        self.setWindowTitle("Meeting Glossary AI")
        icon_path = get_resource_path("assets/icon.ico")
        if not icon_path.exists():
            icon_path = get_resource_path("assets/icon.png")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.resize(420, 640)
        self.setStyleSheet(_STYLESHEET)

        self._build_ui()
        self._connect_signals()
        self._apply_window_preferences()

    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("CentralWidget")
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Top control bar
        top_bar = QFrame()
        top_bar.setObjectName("TopBar")
        top_layout = QVBoxLayout(top_bar)
        top_layout.setContentsMargins(12, 10, 12, 10)
        top_layout.setSpacing(8)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.start_btn = QPushButton("▶ Escuchar")
        self.start_btn.setObjectName("StartButton")
        self.start_btn.setProperty("running", "false")
        self.start_btn.clicked.connect(self._toggle_listening)

        self.clear_btn = QPushButton("Limpiar")
        self.clear_btn.clicked.connect(self._clear_cards)

        self.settings_btn = QPushButton("⚙ Ajustes")
        self.settings_btn.clicked.connect(self._open_settings)

        btn_row.addWidget(self.start_btn, 1)
        btn_row.addWidget(self.clear_btn)
        btn_row.addWidget(self.settings_btn)
        top_layout.addLayout(btn_row)

        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet("color: #6b7280; font-size: 12px;")
        self.status_label = QLabel("Listo. Presiona 'Escuchar' para comenzar.")
        self.status_label.setObjectName("StatusText")
        self.audio_bar = AudioLevelBar()

        status_row.addWidget(self.status_dot)
        status_row.addWidget(self.status_label, 1)
        status_row.addWidget(self.audio_bar)
        top_layout.addLayout(status_row)

        root.addWidget(top_bar)

        # Search filter
        search_wrap = QWidget()
        search_layout = QHBoxLayout(search_wrap)
        search_layout.setContentsMargins(12, 10, 12, 4)
        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchInput")
        self.search_input.setPlaceholderText("Filtrar términos explicados...")
        self.search_input.textChanged.connect(self._filter_cards)
        search_layout.addWidget(self.search_input)
        root.addWidget(search_wrap)

        # Scrollable cards area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.cards_container = QWidget()
        self.cards_container.setObjectName("CardsContainer")
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setContentsMargins(12, 8, 12, 12)
        self.cards_layout.setSpacing(10)
        self.cards_layout.setAlignment(Qt.AlignTop)

        self.empty_hint = QLabel(
            "Aquí aparecerán automáticamente las explicaciones de los términos "
            "técnicos que se mencionen en tu reunión.\n\n"
            "1. Abre ⚙ Ajustes y pega tu API Key gratuita de Groq.\n"
            "2. Presiona ▶ Escuchar mientras estás en Zoom, Meet o Teams."
        )
        self.empty_hint.setObjectName("EmptyHint")
        self.empty_hint.setWordWrap(True)
        self.empty_hint.setAlignment(Qt.AlignCenter)
        self.cards_layout.addWidget(self.empty_hint)

        self.scroll.setWidget(self.cards_container)
        root.addWidget(self.scroll, 1)

        # Bottom live transcript bar
        transcript_bar = QFrame()
        transcript_bar.setObjectName("TranscriptBar")
        t_layout = QVBoxLayout(transcript_bar)
        t_layout.setContentsMargins(12, 6, 12, 8)
        self.transcript_label = QLabel("Último audio escuchado: —")
        self.transcript_label.setObjectName("TranscriptLabel")
        self.transcript_label.setWordWrap(True)
        t_layout.addWidget(self.transcript_label)
        root.addWidget(transcript_bar)

        self.setCentralWidget(central)

    def _connect_signals(self) -> None:
        self.pipeline.status_changed.connect(self._on_status_changed)
        self.pipeline.audio_level.connect(self.audio_bar.set_level)
        self.pipeline.transcript_received.connect(self._on_transcript)
        self.pipeline.terms_explained.connect(self._on_terms_explained)
        self.pipeline.term_detail_ready.connect(self._on_term_detail_ready)
        self.pipeline.term_detail_error.connect(self._on_term_detail_error)
        self.pipeline.error_occurred.connect(self._on_error)

    def _apply_window_preferences(self) -> None:
        self.setWindowOpacity(self.config.opacity)
        flags = self.windowFlags()
        if self.config.always_on_top:
            flags |= Qt.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()

    def _toggle_listening(self) -> None:
        if self.pipeline.is_running:
            self.pipeline.stop()
            self._set_running_button(False)
        else:
            if not self.config.groq_api_key.strip():
                self._open_settings()
                if not self.config.groq_api_key.strip():
                    return
            self.pipeline.start()
            self._set_running_button(self.pipeline.is_running)

    def _set_running_button(self, running: bool) -> None:
        self.start_btn.setText("■ Pausar" if running else "▶ Escuchar")
        self.start_btn.setProperty("running", "true" if running else "false")
        self.start_btn.style().unpolish(self.start_btn)
        self.start_btn.style().polish(self.start_btn)

    def _on_status_changed(self, state: str, message: str) -> None:
        colors = {
            "idle": "#6b7280",
            "listening": "#22c55e",
            "processing": "#3b82f6",
            "error": "#ef4444",
        }
        color = colors.get(state, "#6b7280")
        self.status_dot.setStyleSheet(f"color: {color}; font-size: 12px;")
        self.status_label.setText(message)
        if state == "idle":
            self._set_running_button(False)

    def _on_transcript(self, text: str) -> None:
        snippet = text if len(text) <= 140 else text[:137] + "..."
        self.transcript_label.setText(f"Escuchado: “{snippet}”")

    def _on_terms_explained(self, terms: List[TermExplanation]) -> None:
        if not terms:
            return
        self.empty_hint.hide()
        query = self.search_input.text().strip().lower()

        for item in terms:
            card = TermCard(item)
            card.detail_requested.connect(self.pipeline.request_term_detail)
            self._cards.insert(0, card)
            self._cards_by_id[card.card_id] = card
            self.cards_layout.insertWidget(0, card)
            if query:
                card.setVisible(self._card_matches(card, query))

        self.scroll.verticalScrollBar().setValue(0)

    def _on_term_detail_ready(self, card_id: str, detail_text: str) -> None:
        card = self._cards_by_id.get(card_id)
        if card is not None:
            card.set_detail(detail_text)

    def _on_term_detail_error(self, card_id: str, error_msg: str) -> None:
        card = self._cards_by_id.get(card_id)
        if card is not None:
            card.set_detail_error(error_msg)

    def _on_error(self, message: str) -> None:
        if not self.pipeline.is_running:
            QMessageBox.warning(self, "Meeting Glossary AI", message)

    def _card_matches(self, card: TermCard, query: str) -> bool:
        e = card.explanation
        haystack = f"{e.term} {e.category} {e.summary} {e.context}".lower()
        return query in haystack

    def _filter_cards(self, text: str) -> None:
        query = text.strip().lower()
        for card in self._cards:
            card.setVisible(True if not query else self._card_matches(card, query))

    def _clear_cards(self) -> None:
        for card in self._cards:
            self.cards_layout.removeWidget(card)
            card.deleteLater()
        self._cards.clear()
        self._cards_by_id.clear()
        self.pipeline.clear_memory()
        self.empty_hint.show()
        self.transcript_label.setText("Último audio escuchado: —")

    def _open_settings(self) -> None:
        dialog = SettingsDialog(self.config, parent=self)
        if dialog.exec():
            self.config = dialog.build_updated_config()
            self.config.save()
            self._apply_window_preferences()
            self.pipeline.update_config(self.config)

    def closeEvent(self, event) -> None:  # noqa: N802
        self.pipeline.stop()
        super().closeEvent(event)
