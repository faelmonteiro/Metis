"""Ferramentas do chat de texto: as ações da Metis (as mesmas da voz) + as antigas.

Antes o chat tinha só 7 ferramentas próprias, e tudo que não fosse arquivo
virava comando de terminal. Agora ele usa o catálogo de `agente.acoes`:
abrir apps, janelas, som, brilho, lembretes, navegador, mensagens...

- Por pedido vão só as ações que combinam com a última mensagem do usuário
  (`acoes.escolher`), mais as usadas há pouco na conversa, como na voz.
- Das ferramentas antigas ficam só as que as ações não cobrem (`LEGADO`).
  `executar_comando` e `lembrar_fato` passam a ser as das ações: terminal
  escondido e confirmação Sim/Não na tela, iguais aos da voz.
- O que não tem volta pede confirmação: na janela, o `AIWorker` registra um
  Sim/Não (`acoes.base.nesta_thread`); no terminal, pergunta s/n.
"""

from typing import Optional

from agente import config
from agente.utils import logger

# Ferramentas antigas do chat que nenhuma ação substitui.
LEGADO = ("listar_diretorio", "ler_arquivo", "escrever_arquivo", "editar_arquivo", "gerar_pdf")

# Quantas mensagens para trás procurar ações usadas (a conversa continua).
JANELA_USADAS = 8

URL_GEMINI_OPENAI = "https://generativelanguage.googleapis.com/v1beta/openai"
URL_GROQ_OPENAI = "https://api.groq.com/openai/v1"

# O cérebro do chat responde a ações como programar e resumir: precisa de
# respostas mais longas que as faladas.
MAX_TOKENS_CEREBRO = 4096


def _ultimo_pedido(mensagens: list) -> str:
    for m in reversed(mensagens or []):
        if m.get("role") == "user":
            conteudo = m.get("content", "")
            return conteudo if isinstance(conteudo, str) else str(conteudo)
    return ""


def _usadas(mensagens: list) -> set[str]:
    """Ações chamadas nas últimas mensagens (para "agora clica em Entrar")."""
    nomes = set()
    for m in (mensagens or [])[-JANELA_USADAS:]:
        if m.get("role") == "functionCall":
            nome = (m.get("functionCall") or {}).get("name")
            if nome:
                nomes.add(nome)
    return nomes


def _comando_liberado() -> bool:
    return bool(config.ENABLE_COMMAND_TOOL)


def declaracoes_openai(mensagens: list) -> list[dict]:
    """`tools` no formato OpenAI para este pedido: antigas + ações escolhidas."""
    from agente import acoes
    from agente.services.tools_defs import OPENAI_TOOLS_DECLARATION

    legado = [t for t in OPENAI_TOOLS_DECLARATION if t["function"]["name"] in LEGADO]
    try:
        novas = acoes.escolher(_ultimo_pedido(mensagens), _usadas(mensagens))
    except Exception:  # noqa: BLE001
        logger.exception("Não consegui escolher as ações do chat")
        novas = []
    if not _comando_liberado():
        novas = [t for t in novas if t["function"]["name"] != "executar_comando"]
    return legado + novas


def declaracoes_gemini(mensagens: list) -> list[dict]:
    """As mesmas, no formato `functionDeclarations` do Gemini."""
    from agente.services.voice_live import _ferramentas_gemini

    return _ferramentas_gemini(declaracoes_openai(mensagens))


def eh_acao(nome: str) -> bool:
    """O nome é de uma ação (e não de uma ferramenta antiga do chat)?"""
    if nome in LEGADO:
        return False
    from agente import acoes

    return nome in acoes.carregar()


def confirmar_no_terminal(pergunta: str) -> bool:
    """Confirmação para o chat no terminal (CLI): `/automode` ou s/n."""
    from agente.services import tools_defs

    if tools_defs.auto_approve_habilitado():
        return True
    return tools_defs.pedir_confirmacao_usuario(f"{pergunta} (s/n): ")


def executar_acao(nome: str, args: dict) -> str:
    """Roda uma ação vinda do chat. Sem Sim/Não registrado, pergunta no terminal."""
    from agente import acoes
    from agente.acoes import base

    if nome == "executar_comando" and not _comando_liberado():
        return ("Erro: a ferramenta executar_comando está desabilitada. "
                "Para reativá-la, defina ENABLE_COMMAND_TOOL=1 no .env.")
    if base.tem_confirmador():
        return acoes.executar(nome, args)
    with base.nesta_thread(confirmador=confirmar_no_terminal):
        return acoes.executar(nome, args)


def cerebro_do_servico(service) -> Optional[object]:
    """Cliente (API compatível com OpenAI) no mesmo provedor/modelo do chat.

    Ações que pensam sozinhas (programar, resumir um documento, olhar a tela,
    pesquisar) usam ele. Provedor sem essa API devolve None, e a ação explica
    que não dá.
    """
    from agente.services.voice_service import ClienteVozOpenAI, raiz_openai

    nome = type(service).__name__
    modelo = getattr(service, "model", None) or getattr(service, "modelo", None) or ""
    if nome == "GeminiService":
        url, chave = URL_GEMINI_OPENAI, config.GEMINI_API_KEY
    elif nome == "GroqService":
        url, chave = URL_GROQ_OPENAI, config.GROQ_API_KEY
    elif nome == "OllamaService":
        url, chave = config.OLLAMA_HOST.rstrip("/") + "/v1", ""
    elif nome == "CustomOpenAIService":
        url, chave = raiz_openai(getattr(service, "base_url", "")), service._obter_api_key()
    else:
        return None
    if not url or not modelo:
        return None
    return ClienteVozOpenAI(
        base_url=url, modelo=modelo, api_key=chave,
        nome=getattr(service, "nome_provedor", None) or nome,
        timeout=config.API_TIMEOUT, max_tokens_resposta=MAX_TOKENS_CEREBRO,
    )
