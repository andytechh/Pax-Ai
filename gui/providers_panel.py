"""Gemini Live settings. Alternative engines are not offered."""
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout

from gui.overlays import _HudOverlay
from gui.style import hud_font
from gui.theme import C


class ProvidersOverlay(_HudOverlay):
    changed = pyqtSignal()
    _OW = 560

    def __init__(self, parent=None):
        super().__init__(parent)
        from memory.config_manager import get_gemini_key
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(f"ProvidersOverlay {{ background: #00060a; border: 1px solid {C.BORDER_B}; border-radius: 8px; }}")
        self.setFixedWidth(self._OW)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        title = QLabel("GEMINI LIVE")
        title.setFont(hud_font(13, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {C.PRI};")
        layout.addWidget(title)
        detail = QLabel("Enter a Gemini API key from a Google AI Studio Free tier project with billing disabled. Saving the key connects directly to Gemini Live; no other AI engines are used.")
        detail.setWordWrap(True)
        detail.setStyleSheet(f"color: {C.TEXT_DIM};")
        layout.addWidget(detail)
        self._key = QLineEdit(str(get_gemini_key() or ""))
        self._key.setEchoMode(QLineEdit.EchoMode.Password)
        self._key.setPlaceholderText("Free-tier Gemini API key")
        self._key.setFixedHeight(35)
        layout.addWidget(self._key)
        self._status = QLabel("Use a key from an unbilled project. PAX does not enable or inspect billing.")
        self._status.setWordWrap(True)
        self._status.setStyleSheet(f"color: {C.TEXT_DIM};")
        layout.addWidget(self._status)
        buttons = QHBoxLayout()
        save = QPushButton("SAVE FREE-TIER KEY & CONNECT")
        save.clicked.connect(self._apply)
        close = QPushButton("CLOSE")
        close.clicked.connect(self.hide)
        buttons.addWidget(save)
        buttons.addWidget(close)
        layout.addLayout(buttons)

    def _apply(self):
        from memory.config_manager import save_free_tier_gemini_key
        from core import gemini
        if not self._key.text().strip():
            self._status.setText("Enter your Gemini API key first.")
            return
        try:
            save_free_tier_gemini_key(self._key.text())
            gemini.api_key(refresh=True)
        except Exception:
            self._status.setText("Cannot save settings. Check write permissions and try again.")
            return
        self.hide()
        self.changed.emit()
