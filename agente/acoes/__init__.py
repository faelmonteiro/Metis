"""Ações da Metis no computador: as habilidades que o modo voz pode usar.

Cada habilidade é um arquivo neste pacote (sem "_" no começo do nome) com uma
lista `ACOES`. Cada item é um dicionário:

    {
        "nome": "controlar_som",                 # nome da ferramenta
        "descricao": "Muda o volume ...",        # o modelo lê isto para decidir
        "parametros": {...},                     # JSON Schema dos argumentos
        "executar": funcao,                      # funcao(**args) -> str curta
    }

`executar` devolve uma frase curta (a IA transforma em fala) e não pode criar
widgets Qt: roda numa thread da sessão de voz. Para o que não tem volta, use
`base.confirmar(...)`; para o que tem, `base.guardar_desfazer(...)`.

Arquivo novo aqui = habilidade nova, sem mexer em mais nada.
"""

import importlib
import pkgutil

from agente.acoes.base import ErroDeAcao
from agente.utils import logger

_catalogo: dict[str, dict] = {}


def carregar(recarregar: bool = False) -> dict[str, dict]:
    """{nome: ação} de todos os módulos do pacote (um módulo quebrado é pulado)."""
    if _catalogo and not recarregar:
        return _catalogo
    _catalogo.clear()
    for info in pkgutil.iter_modules(__path__):
        if info.name.startswith("_") or info.name == "base":
            continue
        try:
            modulo = importlib.import_module(f"{__name__}.{info.name}")
        except Exception:  # noqa: BLE001
            logger.exception("Ação '%s' não carregou", info.name)
            continue
        for acao in getattr(modulo, "ACOES", []):
            _catalogo[acao["nome"]] = acao
    return _catalogo


def declaracoes_openai() -> list[dict]:
    """As ações no formato `tools` da API compatível com OpenAI."""
    return [
        {
            "type": "function",
            "function": {
                "name": nome,
                "description": acao["descricao"],
                "parameters": acao.get("parametros") or {"type": "object", "properties": {}},
            },
        }
        for nome, acao in carregar().items()
    ]


def descrever(nome: str, args: dict) -> str:
    """Frase curta para a tela enquanto a ação roda: "abrir app: firefox"."""
    valores = [str(v) for v in (args or {}).values() if v not in ("", None, 0)]
    texto = nome.replace("_", " ")
    return f"{texto}: {', '.join(valores)}" if valores else texto


def executar(nome: str, args: dict) -> str:
    """Roda uma ação. Nunca levanta: qualquer falha vira texto para a IA."""
    acao = carregar().get(nome)
    if acao is None:
        return f"Erro: não existe a ação '{nome}'."
    try:
        return str(acao["executar"](**(args if isinstance(args, dict) else {})))
    except ErroDeAcao as e:
        return f"Erro: {e}"
    except TypeError as e:
        return f"Erro nos argumentos de '{nome}': {e}"
    except Exception as e:  # noqa: BLE001
        logger.exception("Ação '%s' falhou", nome)
        return f"Erro ao executar '{nome}': {e}"
