"""Janela de voz rápida: só o holograma da Metis, para uma ação rápida.

Aberta pelo atalho do sistema (`gui.py --voz`, Super+Shift+V no Hyprland),
sem mostrar a janela principal. Usa a mesma sessão de voz do chat; quem
liga, encerra e passa os sinais é o `VoiceMixin` (ver `pages/voice.py`).

Atalhos: Espaço interrompe, M silencia, Esc encerra. O ⤢ passa a conversa
para o Metis completo.

O título "Voz rápida" não pode conter "Metis": a janela principal se acha
pelo título (`toggle_or_focus`) e confundiria as duas. É também por ele que a
regra do Hyprland deixa esta janela flutuante, fixa e no alto da tela.
"""

import html

from PyQt6.QtCore import QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from agente.gui.widgets.voice import ESTADOS_VOZ
from agente.gui.widgets.voice_confirm import BarraDeConfirmacao
from agente.gui.widgets.voice_hologram import HologramaDeVoz

TITULO = "Voz rápida"
LARGURA, ALTURA = 340, 420

_QSS_BOTAO = """
QPushButton {
    background: transparent; border: none; color: #94a3b8;
    font-size: 15px; padding: 2px 6px;
}
QPushButton:hover { color: #fad094; }
QPushButton:checked { color: #f87171; }
"""


def _botao(texto: str, dica: str) -> QPushButton:
    btn = QPushButton(texto)
    btn.setToolTip(dica)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # Espaço é da janela
    btn.setStyleSheet(_QSS_BOTAO)
    return btn


class JanelaVozRapida(QWidget):
    cancelar = pyqtSignal()
    interromper = pyqtSignal()
    silenciar = pyqtSignal(bool)
    expandir = pyqtSignal()
    confirmacao = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle(TITULO)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(LARGURA, ALTURA)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._estado = "aquecendo"
        self._erro = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 10, 14)
        layout.setSpacing(4)

        topo = QHBoxLayout()
        nome = QLabel("METIS · voz")
        nome.setFont(QFont("Sans Serif", 8, QFont.Weight.DemiBold))
        nome.setStyleSheet("color: rgba(250,208,148,0.75); background: transparent; letter-spacing: 2px;")
        topo.addWidget(nome)
        topo.addStretch(1)
        self.btn_mudo = _botao("🎤", "Silenciar o microfone (M)")
        self.btn_mudo.setCheckable(True)
        self.btn_mudo.toggled.connect(self._alternar_mudo)
        self.btn_expandir = _botao("⤢", "Abrir no Metis completo")
        self.btn_expandir.clicked.connect(self.expandir.emit)
        self.btn_fechar = _botao("✕", "Encerrar (Esc)")
        self.btn_fechar.clicked.connect(self.cancelar.emit)
        for btn in (self.btn_mudo, self.btn_expandir, self.btn_fechar):
            topo.addWidget(btn)
        layout.addLayout(topo)

        self.avatar = HologramaDeVoz()
        self.avatar.setMinimumSize(200, 200)
        self.avatar.cantos = False
        self.avatar.clicado.connect(self._pedir_interrupcao)
        layout.addWidget(self.avatar, 1)

        self.lbl_legenda = QLabel()
        self.lbl_legenda.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_legenda.setWordWrap(True)
        self.lbl_legenda.setTextFormat(Qt.TextFormat.RichText)
        self.lbl_legenda.setFont(QFont("Sans Serif", 10))
        self.lbl_legenda.setStyleSheet("color: #e2e8f0; background: transparent; padding: 0 6px;")
        self.lbl_legenda.setMinimumHeight(38)
        self.lbl_legenda.setMaximumHeight(54)
        layout.addWidget(self.lbl_legenda)

        self.lbl_estado = QLabel()
        self.lbl_estado.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_estado.setFont(QFont("Sans Serif", 10, QFont.Weight.Medium))
        layout.addWidget(self.lbl_estado)

        self.barra_confirmacao = BarraDeConfirmacao()
        self.barra_confirmacao.respondido.connect(self.confirmacao.emit)
        layout.addWidget(self.barra_confirmacao)

        self.definir_estado("aquecendo")

    # -- mesma interface que a TelaDeVoz usa no VoiceMixin ---------------------
    @property
    def silenciado(self) -> bool:
        return self.btn_mudo.isChecked()

    def definir_estado(self, estado: str):
        self._estado = estado
        self._erro = ""
        if estado == "aquecendo":
            self.lbl_legenda.clear()
        if estado in {"aquecendo", "encerrado"}:
            self.barra_confirmacao.esconder()
        self.avatar.set_estado(estado)
        self._atualizar_rotulo()

    def definir_ajustes(self, _ajustes: dict, com_vozes: bool = True):
        """Aqui as legendas ficam sempre ligadas: é o único retorno em texto."""

    def mostrar_legenda(self, quem: str, texto: str):
        if quem == "user":
            rotulo = "<span style='color:#67e8f9'>Você:</span>"
        else:
            rotulo = "<span style='color:#fad094'>Metis:</span>"
        self.lbl_legenda.setText(f"{rotulo} {html.escape(texto)}")

    def mostrar_acao(self, texto: str):
        self.lbl_estado.setText(f"⚙️ {texto}")
        self.lbl_estado.setStyleSheet("color: #fad094; background: transparent;")

    def pedir_confirmacao(self, pergunta: str):
        self.barra_confirmacao.perguntar(pergunta)
        self.raise_()
        self.activateWindow()
        self.setFocus()

    def empurrar_nivel(self, nivel: float):
        self.avatar.set_nivel(nivel)

    def mostrar_erro(self, mensagem: str):
        self._erro = mensagem
        self._atualizar_rotulo()

    def reiniciar(self):
        """Cada chamada começa ouvindo e sem legenda antiga."""
        if self.silenciado:
            self.btn_mudo.setChecked(False)
        self.definir_estado("aquecendo")

    # -- interno -----------------------------------------------------------------
    def _atualizar_rotulo(self):
        if self._erro:
            texto, cor = f"⚠️ {self._erro}", "#fca5a5"
        elif self.silenciado and self._estado == "ouvindo":
            texto, cor = "🔇 Microfone silenciado", "#fca5a5"
        else:
            texto, cor = ESTADOS_VOZ.get(self._estado, self._estado), "#cbd5e1"
        self.lbl_estado.setText(texto)
        self.lbl_estado.setStyleSheet(f"color: {cor}; background: transparent;")

    def _alternar_mudo(self, mudo: bool):
        self.btn_mudo.setText("🔇" if mudo else "🎤")
        self.avatar.set_mudo(mudo)
        self._atualizar_rotulo()
        self.silenciar.emit(mudo)

    def _pedir_interrupcao(self):
        if self._estado in {"pensando", "falando"}:
            self.interromper.emit()

    def keyPressEvent(self, event):
        tecla = event.key()
        if self.barra_confirmacao.tratar_tecla(tecla):
            return
        if tecla == Qt.Key.Key_Space:
            self._pedir_interrupcao()
        elif tecla == Qt.Key.Key_Escape:
            self.cancelar.emit()
        elif tecla == Qt.Key.Key_M:
            self.btn_mudo.toggle()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, _event):
        """Cartão escuro de cantos arredondados, com borda dourada fina."""
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        caminho = QPainterPath()
        caminho.addRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 18, 18)
        p.fillPath(caminho, QColor(11, 16, 30, 238))
        p.setPen(QPen(QColor(250, 208, 148, 70), 1.2))
        p.drawPath(caminho)
        p.end()
