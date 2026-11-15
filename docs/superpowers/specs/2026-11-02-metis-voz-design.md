# Metis por Voz — Design

**Data:** 2026-11-02
**Status:** aprovado pelo parceiro humano — pronto para planejamento

## Intenção

O Metis hoje é digitado. Queremos que ele também **fale**: o usuário clica num
botão de microfone, fala com o Metis, e ele responde **em áudio**, com um avatar
animado da deusa Metis acompanhando a fala na tela do chat.

A razão de existir é simples: conversar por voz é mais rápido do que digitar
para perguntas curtas, e o avatar dá ao Metis a presença de "alguém conversando
comigo" que o chat de texto não tem.

## O que foi decidido com o parceiro humano

Estes são fatos acordados em conversa — não são sugestões do builder.

### 1. O botão de microfone

- Fica no **lado direito** da barra de digitação, junto dos botões de enviar
  (não ao lado do 📎, que fica à esquerda).
- Mesmo estilo dos botões existentes (`SecondaryBtn`, largura fixa 38px).
- Com **nenhum modelo de áudio configurado**: não faz nada e mostra a mensagem
  **"escolha um modelo de áudio"**.
- Com modelo de áudio configurado: ativa o modo voz.

### 2. O modelo de áudio tem configuração SEPARADA do modelo de texto

Decisão explícita do parceiro. O áudio **não** é escolhido na página de
Oráculos junto dos modelos de texto.

- O modelo de texto continua sendo o que já é (`qwen3.5:9b`, `deepseek-r1:7b`,
  etc.). **Digitado não muda de modelo.**
- O `lfm3-audio:2b` vive numa configuração própria, à parte.
- Isso preserva a meta "não quebrar o chat de texto": os modelos bons seguem
  servindo o texto.

### 3. O modo voz (comportamento estilo ChatGPT)

- O usuário **fala sem apertar nada** — não é "segurar pra falar".
- O Metis detecta sozinho quando o usuário parou de falar (detecção de pausa).
- Ele responde **em áudio**.
- O usuário pode **interromper falando por cima** enquanto o Metis fala.
- A conversa é **contínua**: depois que ele termina, volta a ouvir sozinho.

### 4. A conversa é só áudio na tela

- **Não aparece texto escrito** na conversa por voz.
- Aparece uma **animação de onda** enquanto o áudio toca.
- Um **ícone junto da mensagem**, quando clicado, **transcreve** o que foi
  dito — para o usuário consultar quando quiser.

### 5. Como o turno do usuário aparece

Decisão do parceiro: um **balão vazio à direita** (sem texto, só a onda) com o
ícone de transcrição. O **avatar fica do lado da mensagem dele** (do Metis).

### 6. Histórico: sim, mas só texto

Decisão do parceiro: a conversa por voz **entra no histórico da sessão**.

- Fica registrado **apenas o texto transcrito**.
- **O áudio nunca é gravado em disco.**
- Assim a conversa sobrevive ao reabrir a sessão e as perguntas de texto
  seguintes enxergam o que foi falado.

### 7. O avatar

- É a deusa Metis do ícone 3D:
  `/home/reator/Imagens/Screenshots/metis/metis_icons/metis_3d_emoji_512x512.png`
  (há tamanhos menores na mesma pasta).
- Fica **fixo num canto da tela do chat**, do lado da mensagem que ele está
  falando.
- **Só aparece quando o modo voz está ativo.**
- Enquanto fala, anima: **balança a cabeça de leve, brilho pulsando e ondas de
  som saindo da boca**.

### 8. Saída

- Um botão **"Cancelar"** embaixo encerra a conversa por voz.

### 9. Áudio: caixa de som, abordagem simples

Decisão do parceiro: usa **caixa de som** (não fone) e quer **o simples**.

Consequência conhecida e aceita: o microfone ouve o Metis falando pelos caixas,
então a detecção de fala pode se confundir com a voz dele. **Não faremos
canculação de eco.** Ver "Riscos aceitos".

## Metas

- Conversa por voz funcional de ponta a ponta dentro do Metis.
- Avatar animado visível durante a fala.
- Transcrição sob demanda por meio de um ícone.
- Zero dependência de nuvem: tudo roda local.
- Não quebrar o uso por texto existente.
- Turnos de voz persistidos como texto no histórico da sessão.

## Não-metas

- Não é para virar um assistente de voz de produção com latência otimizada.
- Não é para suportar vários modelos de áudio além do `lfm3-audio:2b`.
- **Não é para gravar áudio em disco, em nenhum momento.**
- Não é para fazer diarização (identificar quem falou).
- Não é para funcionar em outros sistemas além do Linux.
- Não é para fazer cancelamento de eco.

## Anti-metas (o que seria falha mesmo funcionando)

- **Aparecer texto na tela durante a conversa por voz** — o parceiro pediu só áudio.
- **O avatar ficar visível com o modo voz desligado** — ele só entra no modo voz.
- **Exigir segurar o botão pra falar** — o modo é contínuo.
- **Quebrar o chat de texto** — o 🎤 sem modelo de áudio só avisa, e o modelo
  de texto não muda.
- **Depender de internet** — tudo local.
- **Gravar o áudio da conversa em arquivo.**

## Riscos aceitos

Listados para que quem construir não os trate como bug.

- **Auto-interrupção por caixa de som:** com caixa de som e sem cancelamento de
  eco, o Metis pode interpretar a própria voz como fala do usuário e se
  interromper. Aceito pelo parceiro como consequência da abordagem simples.
- **Qualidade do ASR:** o modelo é de 1.7B. No teste ele errou o próprio nome
  ("Metis" → "Medis"). Erros de transcrição em nomes próprios são esperados.

## Restrições técnicas (verificado nesta máquina)

Estes fatos foram medidos, não presumidos. Quem construir pode confiar neles.

### Ollama e o modelo

- Ollama **0.40.13** instalado em `/usr/local/bin/ollama`, serviço systemd ativo.
- `lfm3-audio:2b` baixado (1.7 GB). Capacidades declaradas:
  `completion`, `audio`, `speech`, `tools`. 39 vozes.
- Os modelos de texto do usuário (`qwen3.5:4b`, `qwen3.5:9b`, `deepseek-r1:7b`,
  `llama3.2:3b`, `qwen2.5-coder:7b`) permanecem intactos.

### Bug conhecido na entrada de áudio (crítico)

O campo `audio` do `/api/chat` é **silenciosamente ignorado** no Ollama 0.40.13.
A API devolve HTTP 200 com uma resposta inventada, sem erro. É o bug
[ollama/ollama#19378](https://github.com/ollama/ollama/issues/19378).

**A solução é enviar o WAV base64 no campo `images`**, que aceita qualquer blob.
Isto foi testado e funciona: o modelo transcreveu corretamente um WAV gerado
por ele mesmo (errou só o próprio nome "Metis" → "Medis", esperado num modelo
de 1.7B).

Obs.: `ollama_service.py` já monta o campo `images`, mas só a partir de
`media_paths` (caminhos de arquivo). Para áudio é preciso alimentar o campo
diretamente com o blob em memória, sem passar por arquivo.

### A saída de áudio é em duas chamadas

O `/api/chat` devolve **apenas texto**, nunca áudio. O áudio sai por outro
endpoint:

1. `/api/chat` com o áudio do usuário no campo `images` → devolve **texto**.
2. `/v1/audio/speech` com esse texto → devolve **WAV 24 kHz mono PCM 16-bit**.

Testado de ponta a ponta: entrada de áudio → texto → WAV de 4.0 s.

Request do passo 2:
`{"model":"lfm3-audio:2b","input":"<texto>","voice":"default","response_format":"wav"}`

### Gravação de áudio: NÃO usar QtMultimedia

`QMediaDevices.audioInputs()` devolve **lista vazia** neste ambiente — o PyQt6
6.12.0 está sem os plugins do QtMultimedia. É inutilizável.

Alternativas que **funcionam** (medido):

| Ferramenta | Status |
|---|---|
| `parec` (PipeWire) | OK — gravou 64000 bytes em 4 s |
| `arecord` (ALSA) | OK — gravou 64044 bytes em 2 s |
| `paplay`, `pw-play`, `aplay`, `ffplay`, `mpv` | todos instalados |

Fontes de captura disponíveis (PipeWire):
`alsa_input...HiFi__Mic1__source` e `...HiFi__Mic2__source`.

Dependências Python já presentes no `.venv`: `httpx`, `numpy`, `requests`.
**Não estão** instalados: `sounddevice`, `pyaudio`, `faster-whisper`, `scipy`.

### Estrutura do código onde isso se encaixa

| O que | Onde |
|---|---|
| Barra de digitação | `agente/gui/pages/chat.py` → `_build_chat_input_bar()` (linha ~189) |
| Campo de texto | `agente/gui/widgets/input_box.py` → `SmartPromptTextEdit` |
| Balões do chat | `agente/gui/pages/chat.py` → `add_chat_bubble()` (~700), `_build_ai_bubble()` (~776) |
| Envio de pergunta | `agente/gui/pages/ai.py` → `send_chat_message()` (123), `start_ai_query()` (438) |
| Parar geração | `agente/gui/pages/ai.py` → `stop_ai_generation()` (717) |
| Worker da IA | `agente/gui/workers.py` → `class AIWorker(QThread)` |
| Serviço Ollama | `agente/services/ollama_service.py` |
| Modelo/provedor ativo | `config.OLLAMA_MODEL`, `config.DEFAULT_PROVIDER`, `self.current_service` |
| Ativação do Ollama | `agente/gui/pages/oracles.py` → `activate_ollama()` (686) |
| Persistência de turno | `agente/history.py` → `HistoryManager.adicionar_mensagem()` |

**Cuidado com os mixins:** a janela principal é composta por mixins em herança
múltipla que compartilham estado por `self.<attr>`. Mover um método entre
domínios exige verificar quem lê os atributos que ele toca (ver o aviso no topo
de `agente/gui/pages/__init__.py`).

## O que fica a cargo do builder

Decisões de implementação que o parceiro humano não precisa tomar:

- **Configuração do modelo de áudio:** onde guardar (`.env` junto dos outros,
  ou `config_models.json`, ou preferências), nome da chave, e como expor na UI.
  É configuração separada do modelo de texto — ver decisão 2.
- **Reconhecimento de modelo de áudio:** hardcoded no nome vs. consultar
  `/api/show` e checar a capability `audio`.
- **Detecção de pausa (VAD):** limiar de energia e duração de silêncio. Não há
  biblioteca de VAD instalada; usar `numpy` com RMS próprio ou adicionar uma
  dependência é decisão do builder.
- **Mitigação leve da auto-interrupção:** o parceiro pediu o simples e aceitou
  o risco, mas um alívio barato (ex.: exigir fala mais longa/mais alta durante
  a reprodução) é bem-vindo se couber. Cancelamento de eco **não** é pedido.
- **Formato e amostragem da gravação:** o modelo aceita WAV; 16 kHz mono
  16-bit é o óbvio, mas o builder decide. O WAV vive **em memória**, nunca em
  arquivo (anti-meta).
- **Escolha entre `parec` e `arecord`:** ambos funcionam.
- **Worker dedicado vs. reaproveitar `AIWorker`:** o caminho técnico é chamada
  crua `/api/chat` → `/v1/audio/speech`, e **não pode renderizar balões de
  texto** (anti-meta). Persona/system prompt e tools do Metis devem ou não
  acompanhar — decisão do builder, com o histórico conforme a decisão 6.
- **Interrupção da fala:** parar o player e abortar o worker.
- **Desenho exato da animação:** quadros, duração, curva de easing do balanço
  da cabeça, frequência do pulso, quantidade de ondas.
- **Transcrição sob demanda:** o modelo de áudio já faz ASR; reenviar o WAV
  guardado em memória é o caminho óbvio. Guardar até quando é do builder.
- **Estado e ciclo de vida do modo voz:** iniciar, pausar, encerrar, e o que
  acontece se o usuário trocar de modelo com o modo voz ativo.
- **Testes:** o projeto tem `pytest.ini` e suíte em `tests/`.
- **Assets do avatar:** copiar o PNG para dentro do projeto vs. referenciar o
  caminho absoluto.
