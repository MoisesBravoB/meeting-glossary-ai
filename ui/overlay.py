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

APP_STYLESHEET = """
QMainWindow, QDialog, QWidget#CentralWidget {
    background-color: #0c0c10;
    color: #f5f5f7;
}
QWidget {
    font-size: 13px;
}
QLabel {
    background: transparent;
    color: #f5f5f7;
}
QLabel#AppTitle {
    font-size: 22px;
    font-weight: 600;
}
QLabel#BrandBadge {
    background-color: #1d2b3f;
    border: 1px solid #29425f;
    border-radius: 7px;
    color: #70b7ff;
    font-size: 10px;
    font-weight: 700;
    padding: 2px 6px;
}
QLabel#AppSubtitle, QLabel#DialogSubtitle {
    color: #86868b;
    font-size: 12px;
}
QLabel#DialogTitle {
    font-size: 22px;
    font-weight: 600;
}
QFrame#ControlPanel {
    background-color: #15151a;
    border: 1px solid #24242b;
    border-radius: 14px;
}
QLabel#StatusText {
    color: #a1a1a6;
    font-size: 12px;
}
QLabel#SectionTitle {
    font-size: 15px;
    font-weight: 600;
}
QLabel#TermCount {
    color: #6e6e73;
    font-size: 12px;
}
QPushButton {
    background-color: #1d1d23;
    border: 1px solid #2c2c34;
    border-radius: 9px;
    color: #f5f5f7;
    font-weight: 500;
    min-height: 20px;
    padding: 7px 13px;
}
QPushButton:hover {
    background-color: #27272f;
    border-color: #3a3a44;
}
QPushButton:pressed {
    background-color: #303039;
}
QPushButton:focus {
    border: 1px solid #0a84ff;
}
QPushButton:disabled {
    background-color: transparent;
    border-color: transparent;
    color: #48484d;
}
QPushButton#StartButton {
    background-color: #0a84ff;
    border: 1px solid #0a84ff;
    border-radius: 10px;
    color: #ffffff;
    font-size: 14px;
    font-weight: 600;
    padding: 9px 16px;
}
QPushButton#StartButton:hover {
    background-color: #2b96ff;
    border-color: #2b96ff;
}
QPushButton#StartButton:pressed {
    background-color: #0071e3;
    border-color: #0071e3;
}
QPushButton#StartButton[running="true"] {
    background-color: #2c2c32;
    border-color: #3a3a42;
    color: #ff6961;
}
QPushButton#StartButton[running="true"]:hover {
    background-color: #38383f;
    border-color: #4a4a52;
}
QPushButton#SecondaryButton {
    background-color: #1d1d23;
    color: #dcdcde;
}
QPushButton#TextButton, QPushButton#DetailButton {
    background-color: transparent;
    border: none;
    color: #0a84ff;
    font-size: 12px;
    font-weight: 500;
    padding: 5px 7px;
}
QPushButton#TextButton:hover, QPushButton#DetailButton:hover {
    background-color: #192233;
    border: none;
    color: #64aaff;
}
QPushButton#DetailButton:disabled {
    color: #6e6e73;
}
QLineEdit, QComboBox, QDoubleSpinBox {
    background-color: #15151a;
    border: 1px solid #2a2a31;
    border-radius: 9px;
    color: #f5f5f7;
    min-height: 22px;
    padding: 6px 11px;
    selection-background-color: #0a84ff;
}
QLineEdit:hover, QComboBox:hover, QDoubleSpinBox:hover {
    border-color: #3a3a43;
}
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus {
    border: 1px solid #0a84ff;
}
QLineEdit#SearchInput {
    background-color: #15151a;
    padding-left: 13px;
}
QLineEdit:disabled, QComboBox:disabled, QDoubleSpinBox:disabled {
    color: #636366;
}
QComboBox::drop-down {
    border: none;
    width: 26px;
}
QComboBox QAbstractItemView {
    background-color: #1d1d23;
    border: 1px solid #34343c;
    color: #f5f5f7;
    outline: none;
    padding: 5px;
    selection-background-color: #0a84ff;
    selection-color: #ffffff;
}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
    background-color: #202027;
    border: none;
    width: 18px;
}
QScrollArea, QAbstractScrollArea::viewport, QWidget#CardsContainer, QWidget#EmptyState {
    background: transparent;
    border: none;
}
QScrollBar:vertical {
    background: transparent;
    margin: 3px 1px 3px 1px;
    width: 7px;
}
QScrollBar::handle:vertical {
    background-color: #3a3a42;
    border-radius: 3px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background-color: #515159;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
    height: 0;
}
QScrollBar:horizontal {
    height: 0;
}
QFrame#TermCard {
    background-color: #15151a;
    border: 1px solid #25252c;
    border-radius: 13px;
}
QLabel#TermTitle {
    color: #f5f5f7;
    font-size: 16px;
    font-weight: 600;
}
QLabel#CategoryBadge {
    background-color: #1d2b3f;
    border-radius: 7px;
    color: #70b7ff;
    font-size: 10px;
    font-weight: 600;
    padding: 3px 7px;
}
QLabel#TermSummary {
    color: #dcdcde;
    font-size: 13px;
}
QLabel#TermContext {
    color: #86868b;
    font-size: 12px;
}
QLabel#TermDetailBox {
    background-color: #101017;
    border: 1px solid #26364a;
    border-radius: 9px;
    color: #c7ddfa;
    font-size: 12px;
    padding: 11px;
}
QLabel#EmptyTitle {
    color: #dcdcde;
    font-size: 17px;
    font-weight: 600;
}
QLabel#EmptyHint {
    color: #6e6e73;
    font-size: 12px;
}
QFrame#TranscriptBar {
    background-color: #111116;
    border-top: 1px solid #222228;
}
QLabel#TranscriptHeading {
    color: #636366;
    font-size: 10px;
    font-weight: 600;
}
QLabel#TranscriptLabel {
    color: #98989d;
    font-size: 11px;
}
QFrame#Divider {
    background-color: #26262d;
    border: none;
    max-height: 1px;
}
QSlider::groove:horizontal {
    background-color: #34343c;
    border-radius: 2px;
    height: 4px;
}
QSlider::sub-page:horizontal {
    background-color: #0a84ff;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background-color: #f5f5f7;
    border: none;
    border-radius: 7px;
    height: 14px;
    margin: -5px 0;
    width: 14px;
}
QCheckBox {
    color: #dcdcde;
    spacing: 9px;
}
QCheckBox::indicator {
    background-color: #1d1d23;
    border: 1px solid #3a3a43;
    border-radius: 5px;
    height: 17px;
    width: 17px;
}
QCheckBox::indicator:checked {
    background-color: #0a84ff;
    border-color: #0a84ff;
}
QToolTip {
    background-color: #26262d;
    border: 1px solid #3a3a43;
    border-radius: 5px;
    color: #f5f5f7;
    padding: 5px 8px;
}
"""


class OverlayWindow(QMainWindow):
    """Floating window that stays above Zoom and displays explained technical terms."""

    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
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

        self.resize(440, 700)
        self.setMinimumSize(400, 560)

        self._build_ui()
        self._connect_signals()
        self._apply_window_preferences()

    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("CentralWidget")
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QWidget()
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(22, 20, 22, 14)
        header_layout.setSpacing(14)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(12)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(3)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        title = QLabel("Meeting Glossary")
        title.setObjectName("AppTitle")
        badge = QLabel("AI")
        badge.setObjectName("BrandBadge")
        badge.setAlignment(Qt.AlignCenter)
        title_row.addWidget(title)
        title_row.addWidget(badge, 0, Qt.AlignVCenter)
        title_row.addStretch(1)
        brand_text.addLayout(title_row)

        subtitle = QLabel("Tu intérprete técnico en tiempo real")
        subtitle.setObjectName("AppSubtitle")
        brand_text.addWidget(subtitle)
        brand_row.addLayout(brand_text, 1)

        self.settings_btn = QPushButton("Ajustes")
        self.settings_btn.setObjectName("SecondaryButton")
        self.settings_btn.setCursor(Qt.PointingHandCursor)
        self.settings_btn.clicked.connect(self._open_settings)
        brand_row.addWidget(self.settings_btn, 0, Qt.AlignTop)
        header_layout.addLayout(brand_row)

        control_panel = QFrame()
        control_panel.setObjectName("ControlPanel")
        control_layout = QVBoxLayout(control_panel)
        control_layout.setContentsMargins(15, 13, 15, 15)
        control_layout.setSpacing(12)

        status_row = QHBoxLayout()
        status_row.setSpacing(9)
        self.status_dot = QLabel()
        self.status_dot.setFixedSize(8, 8)
        self.status_dot.setStyleSheet("background-color: #636366; border-radius: 4px;")
        self.status_label = QLabel("Listo para escuchar")
        self.status_label.setObjectName("StatusText")
        self.audio_bar = AudioLevelBar()
        status_row.addWidget(self.status_dot)
        status_row.addWidget(self.status_label, 1)
        status_row.addWidget(self.audio_bar, 0, Qt.AlignVCenter)
        control_layout.addLayout(status_row)

        self.start_btn = QPushButton("Comenzar a escuchar")
        self.start_btn.setObjectName("StartButton")
        self.start_btn.setProperty("running", "false")
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.setMinimumHeight(40)
        self.start_btn.clicked.connect(self._toggle_listening)
        control_layout.addWidget(self.start_btn)
        header_layout.addWidget(control_panel)
        root.addWidget(header)

        search_wrap = QWidget()
        search_layout = QHBoxLayout(search_wrap)
        search_layout.setContentsMargins(22, 0, 22, 13)
        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchInput")
        self.search_input.setPlaceholderText("Buscar en el glosario")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setMinimumHeight(36)
        self.search_input.textChanged.connect(self._filter_cards)
        search_layout.addWidget(self.search_input)
        root.addWidget(search_wrap)

        section_wrap = QWidget()
        section_layout = QHBoxLayout(section_wrap)
        section_layout.setContentsMargins(22, 0, 17, 7)
        section_layout.setSpacing(8)
        section_title = QLabel("Glosario")
        section_title.setObjectName("SectionTitle")
        self.term_count = QLabel("0 términos")
        self.term_count.setObjectName("TermCount")
        self.clear_btn = QPushButton("Limpiar")
        self.clear_btn.setObjectName("TextButton")
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.setEnabled(False)
        self.clear_btn.clicked.connect(self._clear_cards)
        section_layout.addWidget(section_title)
        section_layout.addWidget(self.term_count, 0, Qt.AlignBottom)
        section_layout.addStretch(1)
        section_layout.addWidget(self.clear_btn)
        root.addWidget(section_wrap)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.cards_container = QWidget()
        self.cards_container.setObjectName("CardsContainer")
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setContentsMargins(22, 5, 17, 16)
        self.cards_layout.setSpacing(10)
        self.cards_layout.setAlignment(Qt.AlignTop)

        self.empty_state = QWidget()
        self.empty_state.setObjectName("EmptyState")
        empty_layout = QVBoxLayout(self.empty_state)
        empty_layout.setContentsMargins(16, 54, 16, 40)
        empty_layout.setSpacing(10)
        empty_title = QLabel("Tu glosario aparecerá aquí")
        empty_title.setObjectName("EmptyTitle")
        empty_title.setAlignment(Qt.AlignCenter)
        self.empty_hint = QLabel(
            "Configura tu API Key en Ajustes y comienza a escuchar.\n"
            "Explicaremos los conceptos técnicos automáticamente."
        )
        self.empty_hint.setObjectName("EmptyHint")
        self.empty_hint.setWordWrap(True)
        self.empty_hint.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(empty_title)
        empty_layout.addWidget(self.empty_hint)
        self.cards_layout.addWidget(self.empty_state)

        self.scroll.setWidget(self.cards_container)
        root.addWidget(self.scroll, 1)

        transcript_bar = QFrame()
        transcript_bar.setObjectName("TranscriptBar")
        transcript_layout = QVBoxLayout(transcript_bar)
        transcript_layout.setContentsMargins(22, 11, 22, 13)
        transcript_layout.setSpacing(4)
        transcript_heading = QLabel("ÚLTIMA TRANSCRIPCIÓN")
        transcript_heading.setObjectName("TranscriptHeading")
        self.transcript_label = QLabel("Aún no se ha capturado audio")
        self.transcript_label.setObjectName("TranscriptLabel")
        self.transcript_label.setWordWrap(True)
        self.transcript_label.setMaximumHeight(48)
        transcript_layout.addWidget(transcript_heading)
        transcript_layout.addWidget(self.transcript_label)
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
            return

        if not self.config.groq_api_key.strip():
            self._open_settings()
            if not self.config.groq_api_key.strip():
                return
        self.pipeline.start()
        self._set_running_button(self.pipeline.is_running)

    def _set_running_button(self, running: bool) -> None:
        self.start_btn.setText("Detener escucha" if running else "Comenzar a escuchar")
        self.start_btn.setProperty("running", "true" if running else "false")
        self.start_btn.style().unpolish(self.start_btn)
        self.start_btn.style().polish(self.start_btn)

    def _on_status_changed(self, state: str, message: str) -> None:
        colors = {
            "idle": "#636366",
            "listening": "#30d158",
            "processing": "#0a84ff",
            "error": "#ff453a",
        }
        color = colors.get(state, "#636366")
        self.status_dot.setStyleSheet(
            f"background-color: {color}; border-radius: 4px;"
        )
        self.status_label.setText(message)
        if state == "idle":
            self._set_running_button(False)

    def _on_transcript(self, text: str) -> None:
        snippet = text if len(text) <= 140 else text[:137] + "..."
        self.transcript_label.setText(f"“{snippet}”")

    def _on_terms_explained(self, terms: List[TermExplanation]) -> None:
        if not terms:
            return
        self.empty_state.hide()
        query = self.search_input.text().strip().lower()

        for item in terms:
            card = TermCard(item)
            card.detail_requested.connect(self.pipeline.request_term_detail)
            self._cards.insert(0, card)
            self._cards_by_id[card.card_id] = card
            self.cards_layout.insertWidget(0, card)
            if query:
                card.setVisible(self._card_matches(card, query))

        self._update_term_count()
        self.scroll.verticalScrollBar().setValue(0)

    def _update_term_count(self) -> None:
        count = len(self._cards)
        self.term_count.setText(f"{count} término" if count == 1 else f"{count} términos")
        self.clear_btn.setEnabled(count > 0)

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
        explanation = card.explanation
        haystack = (
            f"{explanation.term} {explanation.category} "
            f"{explanation.summary} {explanation.context}"
        ).lower()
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
        self.empty_state.show()
        self._update_term_count()
        self.transcript_label.setText("Aún no se ha capturado audio")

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
