"""Modo voz no chat: botao 🎤, conversa falada continua e historico em texto.

Estado compartilhado com os outros mixins (ver `pages/__init__.py`):
le `self.chat_layout`, `self.page_chat`, `self.history_manager`,
`self._chat_input_layout` (criado em `ChatMixin._build_chat_input_bar`) e
`self._ia_ocupada()` (de `AiMixin`).

O modelo de audio tem configuracao propria, separada do modelo de texto:
preferencia `voice_audio_model` (escolhida na GUI) ou `OLLAMA_AUDIO_MODEL`
no `.env`. Trocar o modelo de texto nao mexe no de voz, e vice-versa.

Cada parte da conversa (ouvido, cerebro, voz) pode ainda usar outro servidor
cadastrado no Metis: preferencia `voice_roles` (dialogo "Configurar modelos
de voz…"). O que nao estiver la usa o modelo de audio acima no Ollama.

Durante a conversa a tela de voz cobre o chat; ao encerrar, entra no chat UM
cartao-resumo com a transcricao recolhida. O historico da sessao recebe cada
fala em texto, na hora.
"""

import time

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtWidgets import (
    QInputDialog,
    QMenu,
    QMessageBox,
    QPushButton,
    QToolTip,
)

from agente import config
from agente.gui.dialogs.voice_models import PAPEIS_INFO, DialogoModelosDeVoz
from agente.gui.widgets.voice import CartaoConversaVoz
from agente.gui.widgets.voice_screen import TelaDeVoz
from agente.gui.workers import VoiceWorker
from agente.providers_manager import (
    obter_preferencia,
    obter_servidor_customizado,
    obter_servidores_customizados,
    salvar_preferencia,
)
from agente.services.voice_service import (
    SERVIDOR_HANDY,
    SERVIDOR_OLLAMA,
    completar_papeis,
    handy_disponivel,
    listar_modelos_de_audio,
    listar_modelos_handy,
    listar_modelos_ollama,
    listar_modelos_servidor,
)
from agente.utils import logger

AVISO_SEM_MODELO = "escolha um modelo de áudio"

# Ajuste do painel ⚙️ -> chave da preferencia salva.
PREFERENCIAS_VOZ = {
    "voz": "voice_tts_voice",
    "sensibilidade": "voice_sensitivity",
    "legendas": "voice_captions",
    "som": "voice_earcon",
}
# Os que a sessao aplica (legendas sao so da tela).
AJUSTES_DA_SESSAO = ("voz", "sensibilidade", "som")


class VoiceMixin:
    """Conversa por voz estilo ChatGPT dentro da pagina de chat."""

    # -- construcao ----------------------------------------------------------
    def _build_voice_button(self):
        """O 🎤 da barra de digitacao (lado direito, junto do enviar)."""
        self.btn_voice = QPushButton("🎤")
        self.btn_voice.setProperty("class", "SecondaryBtn")
        self.btn_voice.setToolTip("Conversar por voz (clique direito: modelos de voz)")
        self.btn_voice.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_voice.setFixedWidth(38)
        self.btn_voice.clicked.connect(self.toggle_voice_mode)
        self.btn_voice.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.btn_voice.customContextMenuRequested.connect(self.show_voice_button_menu)
        return self.btn_voice

    # -- configuracao do modelo de voz -----------------------------------------
    def voice_model(self) -> str:
        return obter_preferencia("voice_audio_model", "") or config.OLLAMA_AUDIO_MODEL

    def voice_roles(self) -> dict:
        """Papeis salvos no dialogo (podem estar incompletos ou vazios)."""
        papeis = obter_preferencia("voice_roles", {})
        return papeis if isinstance(papeis, dict) else {}

    def ready_voice_roles(self):
        """Os tres papeis prontos para a sessao, ou None se falta escolher."""
        try:
            return completar_papeis(self.voice_roles(), self.voice_model(), config.VOICE_BRAIN_MODEL)
        except RuntimeError:
            return None

    def configure_voice_models(self):
        """Dialogo de servidor + modelo por papel. Devolve os papeis ou None."""
        atuais = self.ready_voice_roles() or self.voice_roles()
        dlg = DialogoModelosDeVoz(
            atuais, obter_servidores_customizados(),
            listar_modelos_ollama(config.OLLAMA_HOST), self,
            buscar_modelos=listar_modelos_servidor,
            modelos_handy=listar_modelos_handy() if handy_disponivel() else {},
        )
        if not dlg.exec():
            return None
        papeis = dlg.papeis()
        salvar_preferencia("voice_roles", papeis)
        return papeis

    def change_voice_models(self):
        """⚙️ da tela de voz: troca os modelos e recomeça a conversa com eles."""
        if self.configure_voice_models() is None:
            return
        if self.voice_mode_active():
            self._voice_restart = True
            self.stop_voice_mode()

    def choose_voice_model(self) -> str:
        """Atalho: um so modelo de audio do Ollama para ouvir, pensar e falar.

        Devolve "" se nao houver/cancelar. Escolher aqui desfaz os papeis do
        dialogo de modelos de voz (ficam os tres com este modelo).
        """
        modelos = listar_modelos_de_audio(config.OLLAMA_HOST)
        if not modelos:
            QMessageBox.information(
                self, "Modo voz",
                f"{AVISO_SEM_MODELO.capitalize()}.\n\n"
                "Nenhum modelo do Ollama que ouve e fala foi encontrado "
                "(precisa das capacidades 'audio' e 'speech'), "
                "ou o Ollama não está rodando.\n\n"
                "Dá também para usar um servidor cadastrado: clique com o "
                "botão direito no 🎤 → Configurar modelos de voz.",
            )
            return ""
        atual = self.voice_model()
        indice = modelos.index(atual) if atual in modelos else 0
        modelo, ok = QInputDialog.getItem(
            self, "Modo voz", f"{AVISO_SEM_MODELO.capitalize()}:", modelos, indice, False
        )
        if not ok or not modelo:
            return ""
        salvar_preferencia("voice_audio_model", modelo)
        salvar_preferencia("voice_roles", {})
        return modelo

    def _nome_servidor(self, servidor: str) -> str:
        if servidor == SERVIDOR_OLLAMA:
            return "Ollama"
        if servidor == SERVIDOR_HANDY:
            return "Handy"
        info = obter_servidor_customizado(servidor) or {}
        return info.get("nome") or servidor

    def show_voice_button_menu(self, pos: QPoint):
        menu = QMenu(self)
        papeis = self.ready_voice_roles()
        if papeis is None:
            info = menu.addAction("Modelos de voz: nenhum")
            info.setEnabled(False)
        else:
            for papel, p in papeis.items():
                titulo = PAPEIS_INFO[papel][0]
                info = menu.addAction(f"{titulo}: {p['modelo']} ({self._nome_servidor(p['servidor'])})")
                info.setEnabled(False)
        menu.addSeparator()
        menu.addAction("Configurar modelos de voz…", self.configure_voice_models)
        menu.addAction("Usar um só modelo de áudio do Ollama…", self.choose_voice_model)
        menu.exec(self.btn_voice.mapToGlobal(pos))

    # -- ciclo de vida -------------------------------------------------------
    def voice_mode_active(self) -> bool:
        return getattr(self, "voice_worker", None) is not None

    def toggle_voice_mode(self):
        if self.voice_mode_active():
            self.stop_voice_mode()
            return
        if self._ia_ocupada():
            QToolTip.showText(
                self.btn_voice.mapToGlobal(QPoint(0, -30)),
                "Aguarde a resposta atual terminar.", self.btn_voice,
            )
            return
        papeis = self.ready_voice_roles() or self.configure_voice_models()
        if not papeis:
            QToolTip.showText(self.btn_voice.mapToGlobal(QPoint(0, -30)), AVISO_SEM_MODELO, self.btn_voice)
            return
        self.start_voice_mode(self.voice_model(), papeis)

    def voice_settings(self) -> dict:
        """Ajustes do modo voz: preferencias salvas por cima do `.env`."""
        padrao = {
            "voz": config.VOICE_TTS_VOICE,
            "sensibilidade": "media",
            "legendas": False,
            "som": config.VOICE_EARCON,
        }
        return {
            chave: obter_preferencia(pref, padrao[chave])
            for chave, pref in PREFERENCIAS_VOZ.items()
        }

    def start_voice_mode(self, modelo: str, papeis: dict = None):
        historico = [
            {"role": m["role"], "content": m["content"]}
            for m in self.history_manager.obter_contexto()
            if m.get("role") in {"user", "assistant"} and isinstance(m.get("content"), str)
        ]
        ajustes = self.voice_settings()
        # As vozes do ⚙️ sao do lfm3: com a voz em outro servidor, vale a do dialogo.
        voz_no_ollama = (papeis or {}).get("voz", {}).get("servidor", SERVIDOR_OLLAMA) == SERVIDOR_OLLAMA
        da_sessao = [k for k in AJUSTES_DA_SESSAO if voz_no_ollama or k != "voz"]
        try:
            worker = VoiceWorker(
                modelo, historico,
                ajustes={k: ajustes[k] for k in da_sessao},
                parent=self,
                papeis=papeis,
            )
        except Exception as e:  # noqa: BLE001
            logger.exception("Falha ao iniciar o modo voz")
            QMessageBox.warning(self, "Modo voz", f"Não foi possível iniciar o modo voz:\n{e}")
            return

        self.voice_worker = worker
        self._voice_history = self.history_manager
        self._voice_turns = []           # (role, texto, interrompido) -> cartao
        self._voice_started_at = time.monotonic()
        self._voice_metis_speaking = False
        self._voice_last_error = ""
        self._voice_cancelled = False
        self._voice_state = "aquecendo"

        worker.state_changed.connect(self._on_voice_state)
        worker.user_spoke.connect(self._on_voice_user)
        worker.metis_spoke.connect(self._on_voice_metis)
        worker.error_occurred.connect(self._on_voice_error)
        worker.level_changed.connect(self._on_voice_level)
        worker.sentence_started.connect(self._on_voice_sentence)
        worker.finished.connect(self._on_voice_finished)

        self._show_voice_screen(True)
        self.voice_screen.definir_ajustes(ajustes, com_vozes=voz_no_ollama)
        worker.start()

    def stop_voice_mode(self):
        worker = getattr(self, "voice_worker", None)
        if worker is None:
            return
        self._voice_cancelled = True
        worker.stop()

    def interrupt_voice(self):
        """Corta a resposta falada atual sem sair do modo voz."""
        worker = getattr(self, "voice_worker", None)
        if worker is not None:
            worker.interrupt()

    def toggle_voice_mute(self, mudo: bool):
        worker = getattr(self, "voice_worker", None)
        if worker is not None:
            worker.set_muted(mudo)

    def _on_voice_setting(self, chave: str, valor):
        """Painel ⚙️: salva a escolha e, se for da sessao, aplica na hora."""
        salvar_preferencia(PREFERENCIAS_VOZ[chave], valor)
        worker = getattr(self, "voice_worker", None)
        if worker is not None and chave in AJUSTES_DA_SESSAO:
            worker.set_setting(chave, valor)

    # -- troca entre o chat e a tela de voz --------------------------------------
    def _show_voice_screen(self, ativo: bool):
        """Troca as mensagens + barra de digitacao pela tela imersiva (e volta)."""
        layout = self._chat_input_layout
        if ativo:
            # Mensagens, anexos e cada widget da barra de digitacao. O
            # cabecalho fica: "← Voltar" e o modelo continuam a mao.
            alvos = [self.chat_scroll, self.attachment_bar]
            alvos += [layout.itemAt(i).widget() for i in range(layout.count())]
            self._voice_hidden_inputs = []
            for w in alvos:
                # isHidden, nao isVisible: com a janela minimizada/oculta tudo
                # e "invisivel", e nada seria escondido (nem restaurado).
                if w is not None and not w.isHidden():
                    self._voice_hidden_inputs.append(w)
                    w.setVisible(False)
            if getattr(self, "voice_screen", None) is None:
                # Criada sob demanda: fora do modo voz a arvore de widgets do
                # chat fica como era (ver tests/gui_impressao_digital.txt).
                self.voice_screen = TelaDeVoz()
                self.voice_screen.cancelar.connect(self.stop_voice_mode)
                self.voice_screen.interromper.connect(self.interrupt_voice)
                self.voice_screen.silenciar.connect(self.toggle_voice_mute)
                self.voice_screen.ajuste_mudou.connect(self._on_voice_setting)
                self.voice_screen.trocar_modelos.connect(self.change_voice_models)
                self.page_chat.layout().addWidget(self.voice_screen, 1)
            if self.voice_screen.silenciado:
                self.voice_screen.btn_mudo.setChecked(False)  # cada conversa começa ouvindo
            self.voice_screen.definir_estado("aquecendo")
            self.voice_screen.setVisible(True)
            self.voice_screen.setFocus()  # Espaço / M / Esc
        else:
            if getattr(self, "voice_screen", None) is not None:
                self.voice_screen.setVisible(False)
            for w in getattr(self, "_voice_hidden_inputs", []):
                w.setVisible(True)
            self._voice_hidden_inputs = []
            self.scroll_chat_to_bottom()
            self.chat_input.setFocus()

    # -- cartao-resumo -----------------------------------------------------------
    def _close_metis_turn(self):
        """Fala do Metis cortada antes de completar uma frase: entra como interrompida."""
        if self._voice_metis_speaking:
            self._voice_turns.append(("assistant", "", True))
            self._voice_metis_speaking = False

    def _add_voice_card(self):
        if not self._voice_turns:
            return
        cartao = CartaoConversaVoz(self._voice_turns, time.monotonic() - self._voice_started_at)
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, cartao)
        self.scroll_chat_to_bottom()

    # -- sinais da sessao --------------------------------------------------------
    def _voice_session_changed(self) -> bool:
        """A sessao de chat mudou com o modo voz ativo? Entao encerra."""
        if self.history_manager is not self._voice_history:
            self.stop_voice_mode()
            return True
        return False

    def _on_voice_level(self, fonte: str, nivel: float):
        """O avatar segue o som real: o seu ao ouvir, o dele ao falar."""
        esperado = {"ouvindo": "usuario", "falando": "metis"}.get(self._voice_state)
        if fonte == esperado and getattr(self, "voice_screen", None) is not None:
            self.voice_screen.empurrar_nivel(nivel)

    def _on_voice_state(self, estado: str):
        self._voice_state = estado
        if getattr(self, "voice_screen", None) is not None and estado != "encerrado":
            self.voice_screen.definir_estado(estado)
        if estado == "falando":
            self._voice_metis_speaking = True
        elif estado in {"ouvindo", "pensando", "encerrado"}:
            self._close_metis_turn()

    def _on_voice_sentence(self, texto: str):
        if getattr(self, "voice_screen", None) is not None:
            self.voice_screen.mostrar_legenda("assistant", texto)

    def _on_voice_user(self, texto: str):
        if self._voice_session_changed():
            return
        self._voice_turns.append(("user", texto, False))
        if getattr(self, "voice_screen", None) is not None:
            self.voice_screen.mostrar_legenda("user", texto)
        self.history_manager.adicionar_mensagem("user", texto)

    def _on_voice_metis(self, texto: str, interrompido: bool):
        self._voice_metis_speaking = False
        if self._voice_session_changed():
            return
        self._voice_turns.append(("assistant", texto, interrompido))
        self.history_manager.adicionar_mensagem("assistant", texto)
        self.refresh_telemetry()

    def _on_voice_error(self, mensagem: str):
        self._voice_last_error = mensagem
        if getattr(self, "voice_screen", None) is not None:
            self.voice_screen.mostrar_erro(mensagem)

    def _on_voice_finished(self):
        worker = self.voice_worker
        self.voice_worker = None
        self._close_metis_turn()
        self._show_voice_screen(False)
        # Trocou de sessao no meio? O cartao seria da conversa anterior.
        if self.history_manager is self._voice_history:
            self._add_voice_card()
        if worker is not None:
            worker.deleteLater()
        if self._voice_last_error and not self._voice_cancelled:
            QMessageBox.warning(
                self, "Modo voz",
                f"A conversa por voz foi encerrada:\n{self._voice_last_error}",
            )
        if getattr(self, "_voice_restart", False):  # trocou os modelos pelo ⚙️
            self._voice_restart = False
            self.toggle_voice_mode()
