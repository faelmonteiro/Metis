# Prompt: o que falta aplicar no Metis (ideias do Mark-LVIII)

Você vai continuar um trabalho no projeto **Metis** (`/home/reator/Metis`), uma assistente pessoal em Python/PyQt6 para Arch Linux com **Hyprland (Wayland)**, usada principalmente por **voz**. Leia esta página inteira antes de mexer em qualquer coisa.

## 1. Contexto e regras (obrigatório)

- **Branch:** `feat/modo-voz` (local, sem push). Faça um commit por recurso, com mensagem em português e sem acentos, no estilo `feat(acoes): ...`. **Não faça push.**
- **Não inclua nos commits** as mudanças do usuário que não têm relação com o seu trabalho: `agente/models/cli.py`, `config_models.json`, `vision/model_manager.py`, `tests/test_vision_model_manager.py` e `tests/test_api_menu.py`. Use `git add` com os arquivos explícitos.
- **Licença:** o Mark-LVIII (`/home/reator/Exec/Programas do github/Mark-LVIII`) é CC BY-NC e o Metis é MIT. **Reescreva as ideias; não copie código do Mark.**
- **O usuário NÃO quer** palavra de ativação ("Ei, Metis") nem **nada rodando em segundo plano** (daemon, loop de vigilância, servidor sempre ligado). A voz abre pelo atalho Super+Shift+V.
- **RAM é curta** (cerca de 4 GB livres, sem GPU). Não carregue um segundo modelo local junto com o `lfm3`: isso já derrubou o PC uma vez.
- **Hyprland 0.57 usa configuração em Lua.** O `hyprctl dispatch` recebe código Lua, por exemplo `hl.dsp.focus({ window = "address:0x..." })` ou `hl.dsp.cursor.move({ x = 10, y = 20 })`. A sintaxe antiga falha sem mostrar erro.
- **Testes:** `.venv/bin/python -m pytest -q tests/`. Hoje 4 testes em `tests/test_gui_smoke.py` (impressão digital da GUI) já falham antes do seu trabalho; ignore só esses 4. Todo o resto precisa passar.
- **Idioma:** código, comentários e mensagens em português do Brasil.

## 2. Como uma ação funciona (siga este padrão)

As ações ficam em `agente/acoes/`. Cada arquivo tem uma lista `ACOES`; um arquivo novo nessa pasta vira uma habilidade nova sem mexer em mais nada (o carregamento é automático em `agente/acoes/__init__.py`).

```python
from agente.acoes.base import ErroDeAcao, confirmar, guardar_desfazer, rodar, lancar, normalizar, cerebro

def minha_acao(alvo: str, quantidade: int = 1) -> str:
    if not alvo.strip():
        raise ErroDeAcao("diga o alvo")          # vira "Erro: ..." para a IA falar
    if not confirmar("Fazer X com Y?"):          # Sim/Não NA TELA (nunca é o modelo que confirma)
        return "Cancelado."
    rodar(["programa", "arg"], timeout=10)       # subprocess com erro amigável
    guardar_desfazer("fazer X", lambda: rodar(["programa", "--desfazer"]))
    return "Feito: frase curta para a IA falar."

ACOES = [{
    "nome": "minha_acao",
    "descricao": "Quando usar (o modelo lê isto para decidir).",
    "parametros": {"type": "object", "properties": {"alvo": {"type": "string"}}, "required": ["alvo"]},
    "executar": minha_acao,
}]
```

**Regras das ações:**
- Devolvem uma frase curta.
- Nunca criam widgets Qt, porque rodam numa thread.
- O que não tem volta usa `confirmar(...)`.
- O que tem volta registra `guardar_desfazer(...)`.

**Peças que você pode reaproveitar:**
- `agente/acoes/maos.py`: clicar pelo texto que aparece na tela (OCR com tesseract), digitar com `wtype`, apertar atalhos, e o mouse virtual em `/dev/uinput`. Tem também a regex `_ARRISCADO`, com as palavras de botões perigosos.
- `agente/acoes/navegador.py`: um Firefox próprio da Metis, controlado por WebDriver BiDi, com perfil em `~/.config/metis/navegador`. Funções: `_Sessao`, `abrir_no_navegador`, `ver_pagina`, `preencher_campo`, `clicar_na_pagina`, `ler_pagina`.
- `agente/acoes/arquivos.py`: `resumir_texto(origem, texto, pergunta)`, que resume um texto longo usando o cérebro da voz.
- `agente/acoes/tela.py`: `olhar_tela` (print da tela enviado ao modelo de visão) e `_janela_em_uso()`.
- `agente/acoes/terminal.py`: `executar_comando`, com bloqueios de segurança e terminal à vista.
- `agente/acoes/apps.py`: `abrir_app`, `abrir_endereco`.

**Para a voz saber que a ação existe:** cite-a em `PROMPT_ACOES`, em `agente/services/voice_service.py`, numa frase curta.

**Limite de tokens:** hoje são 40 ferramentas, cerca de 6.500 tokens por pedido. O usuário decidiu não enxugar e usar um modelo com limite maior. Mesmo assim, escreva descrições curtas.

**Testes:** crie `tests/test_acoes_<nome>.py` com os comandos do sistema simulados (`mock.patch.object(modulo, "rodar", ...)`). Para o confirmador, use `base.definir_confirmador(lambda q: True)` e desfaça no cleanup com `base.definir_confirmador(None)`. Bons modelos: `tests/test_acoes_ajustes.py` e `tests/test_acoes_arquivos.py`.

## 3. O que já está feito (não refazer)

- Memória de longo prazo (`agente/memoria.py`, `agente/acoes/memoria.py`).
- Mãos na tela (`maos.py`).
- Ajustes do PC (`ajustes.py`: brilho, Wi-Fi, Bluetooth, energia).
- Arquivos (`arquivos.py`).
- Avisos ao abrir a voz (`agente/avisos.py`; nada em segundo plano).
- Navegador próprio (`navegador.py`).
- Já existiam antes: janelas, apps, som, lembretes, sistema, clima, briefing, rotinas, tarefas, olhar a tela e terminal.

## 4. O que falta, em ordem de prioridade

### 4.1 Agente de programação pela voz ("cria um script que...", "conserta esse erro")

O pedido do usuário é criar e consertar código pela voz.

**Sugestão:** um arquivo novo, `agente/acoes/programar.py`, com a ação `programar(pedido, pasta="", arquivo="")`.

- **Pasta:** a pasta de trabalho padrão é `~/Documentos/Metis/Codigo/<nome-curto>`. Só aceite pastas dentro de `~`. Reaproveite `arquivos.pasta()` e `arquivos._seguro()`.
- **Contexto para o modelo:** se `arquivo` existir, leia-o (no máximo cerca de 20.000 caracteres). Se houver uma pasta, monte uma árvore curta dela (no máximo 50 arquivos).
- **Pedido ao cérebro:** chame `cerebro().responder_stream(mensagens)`, como em `agente/acoes/tarefas.py`. Use um prompt de sistema que exija a resposta neste formato, com um ou mais blocos:
  ```
  === ARQUIVO: caminho/relativo.py ===
  <conteúdo completo>
  === FIM ===
  ```
  seguido de uma linha `RESUMO: ...`.
- **Gravar:** analise os blocos e grave os arquivos. Recuse caminhos com `..` ou absolutos. Antes de sobrescrever, guarde uma cópia em `.metis-backup/` e registre `guardar_desfazer`, que restaura a cópia. Peça `confirmar()` se o pedido for sobrescrever mais de 3 arquivos.
- **Rodar (opcional):** se o pedido disser "roda" ou "testa", execute com `terminal.executar_comando(f"cd {pasta} && python arquivo.py", motivo=...)`. Isso reaproveita a segurança e a janela à vista do terminal.
- **Resposta:** devolva o RESUMO e a lista dos arquivos gravados.
- **Por ser demorado:** considere rodar numa thread, como `tarefas.pesquisar_em_segundo_plano`, e avisar no fim com `notify-send`. Isso NÃO é "segundo plano" no sentido proibido, porque só acontece enquanto a tarefa pedida estiver rodando.
- **Testes:** um cérebro falso que devolve os blocos. Teste que grava, que recusa `../`, que o backup e o desfazer funcionam.

### 4.2 Mandar mensagem (WhatsApp / Telegram)

**Recomendado: WhatsApp Web no navegador próprio da Metis** (`navegador.py`). Na primeira vez o usuário escaneia o QR code, e o login fica salvo no perfil.

- Ação `mandar_mensagem(contato, texto, app="whatsapp")`.
- Passos:
  1. `abrir_no_navegador("https://web.whatsapp.com")`.
  2. Espere a página carregar. Se aparecer "Use o WhatsApp no seu computador" ou um QR code, devolva "Escaneie o QR code na janela do navegador da Metis e peça de novo".
  3. Preencha a busca. O seletor é `div[contenteditable=true][data-tab="3"]` ou o campo com aria-label "Pesquisar". Faça isso com uma função JS nova em `_JS` (ação `"js_livre"` com um seletor), ou digite com `maos.digitar_texto` depois de focar a janela.
  4. Clique no contato pelo título (`span[title="<contato>"]`).
  5. Preencha a caixa de mensagem (`footer div[contenteditable=true]`).
  6. **Peça `confirmar(f"Enviar para {contato}: {texto}?")`** e só então aperte Enter.
- **Telegram:** a mesma ideia com `https://web.telegram.org/k/`.
- **Aviso:** os seletores do WhatsApp mudam com frequência. Isole cada seletor numa constante no topo do arquivo.
- **Testes:** simule `navegador._Sessao`, como em `tests/test_acoes_navegador.py`.

### 4.3 YouTube / vídeo

O Mark mostra o vídeo no lugar do avatar. **Mais simples e leve aqui:** a ação `tocar_video(pesquisa)`.

- Abra o resultado com `mpv` e `yt-dlp`, se estiverem instalados (`mpv "ytdl://ytsearch1:<pesquisa>"`), numa janela flutuante, usando `lancar([...])` de `base.py`.
- Se não estiverem instalados, use `abrir_endereco` com `https://www.youtube.com/results?search_query=...`.
- **Verifique antes:** `which mpv yt-dlp`. **Não instale nada sem perguntar ao usuário.**
- Controle (pausar etc.) já existe em `som.py` via `playerctl`.
- Mostrar o vídeo DENTRO do holograma (`agente/gui/widgets/voice_hologram.py`) é opcional e caro. Só faça se o usuário pedir.

### 4.4 Buscar passagens aéreas

Ação `buscar_passagens(origem, destino, ida, volta="")`.

- Monte a URL do Google Flights: `https://www.google.com/travel/flights?q=Voos%20de%20{origem}%20para%20{destino}%20em%20{ida}`.
- Abra com `navegador.abrir_no_navegador(url)`, espere carregar e use `ler_pagina("quais os 3 voos mais baratos, com companhia, horário e preço?")`.
- Devolva o resumo. **Nunca compre nada.** Se o pedido for comprar, apenas abra a página para o usuário.

### 4.5 Atualizar jogos da Steam

- Verifique se a Steam está instalada (`which steam`, ou `flatpak list | grep -i steam`).
- A Steam não tem uma linha de comando limpa para "atualizar tudo". Opções:
  - abrir a biblioteca em downloads com `lancar(["steam", "steam://open/downloads"])`;
  - ou, se `steamcmd` existir, rodar `steamcmd +login anonymous +app_update <id> +quit` (só funciona para servidores e jogos gratuitos).
- Ação sugerida: `steam(acao="abrir_downloads"|"abrir_jogo", jogo="")`. Para abrir um jogo, leia `~/.local/share/Steam/steamapps/appmanifest_*.acf`, ache o `appid` pelo nome com `normalizar` e use `steam://rungameid/<appid>`.

### 4.6 Painel pelo celular (controlar o PC pelo celular, com conexão criptografada)

**Atenção:** isso exige um servidor ligado, o que entra em conflito com "nada em segundo plano". **Pergunte ao usuário antes.** Proposta compatível com a regra:

- O servidor só sobe quando o usuário pede ("Metis, liga o painel do celular") e desliga sozinho depois de X minutos sem uso, ou com "desliga o painel".
- Use `http.server` com TLS (`ssl`, certificado autoassinado gerado com `openssl` em `~/.config/metis/painel/`), escutando só na rede local.
- Mostre na tela um token aleatório de uso único ou um QR code (o pacote `qrcode` precisaria de autorização para instalar). As rotas recebem um comando em texto e chamam `agente.acoes.executar(nome, args)`, ou o próprio cérebro.
- **Segurança:**
  - exigir o token em toda requisição;
  - limitar a taxa de requisições;
  - não expor o terminal sem confirmação na tela do PC;
  - registrar cada comando recebido.

### 4.7 Pequena pendência opcional

- O **chat de texto** lê a memória de longo prazo, mas não consegue gravar fatos novos. Só o modo voz tem `lembrar_fato`. Para o chat gravar, acrescente uma ferramenta em `agente/services/tools_defs.py` e em `agente/services/tool_executor.py` que chame `agente.acoes.memoria.lembrar_fato`.

## 5. Ao terminar cada item

1. Rode `.venv/bin/python -m pytest -q tests/`. Tudo precisa passar, menos os 4 testes de impressão digital da GUI.
2. Atualize `PROMPT_ACOES` em `agente/services/voice_service.py`, se a ação for nova.
3. Faça um commit só com os seus arquivos e o trailer pedido pelo usuário. Sem push.
4. Conte ao usuário, em português simples: o que mudou, o que testou de verdade e o que ficou sem testar.
