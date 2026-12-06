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

---

## Atualização 2026-12-05 — protótipo (fase 1) e o que foi medido

Protótipo em `agente/services/voice_service.py`, testável no terminal com
`.venv/bin/python scripts/voz_terminal.py --modelo lfm3-audio:2b`.
Testes em `tests/test_voice_service.py`.

### Correções ao que estava previsto

- **Com áudio no `/api/chat`, o lfm3 só transcreve, não conversa.** Em todas
  as variações de prompt ele repetiu o que ouviu. Com texto, responde normal.
  Por isso o turno é: áudio → **transcrição** → resposta em texto → TTS.
  Efeito colateral bom: a transcrição do usuário sai em todo turno, que é o
  que o histórico (decisão 6) precisa. O ícone de transcrição só exibe o texto
  já pronto, e o WAV é descartado na hora.
- **`/v1/audio/speech` aceita `response_format: "pcm"` com `stream: true`**:
  PCM s16le mono 24 kHz em pedaços, 1º byte em ~0,8 s (contra ~5 s esperando o
  WAV inteiro). O protótipo usa isso.

### Medições (Ollama 100% CPU, Intel Alder Lake-P sem GPU dedicada)

| Etapa (a partir do fim da fala) | Momento |
|---|---|
| Transcrição pronta | 2,0 s |
| 1º token da resposta | 3,5 s |
| 1ª frase pronta, pede TTS | 4,0 s |
| 1º PCM do TTS (espera o chat acabar: Ollama serializa o mesmo modelo) | 6,4 s |
| Começa a tocar (pré-buffer adaptativo) | ~8,5 s |

O TTS do lfm3 gera ~1,4× mais devagar que o tempo real, então há pausas de
~1,5 s entre frases. Isso é o limite do lfm3 fazendo TTS na CPU.

### Decisões tomadas no protótipo

- Configuração no `.env`: `OLLAMA_AUDIO_MODEL` (vazio = modo voz desligado),
  `VOICE_BRAIN_MODEL` (vazio = o próprio modelo de áudio), `VOICE_TTS_VOICE`,
  `VOICE_MIC_SOURCE`, `VOICE_SILENCE_MS`, `VOICE_BARGE_IN_FACTOR`.
- Prompt próprio do modo voz (curto, sem markdown) + `limpar_para_fala()` +
  `num_predict` 160.
- Fala frase a frase; a 1ª frase sai sem tamanho mínimo e, se longa, corta na
  1ª vírgula. Pré-buffer por frase = (rtf − 1) × duração estimada, com o rtf
  aprendido a cada frase.
- VAD por RMS com calibração de 0,6 s do ruído ambiente + acompanhamento lento
  do ruído; enquanto o Metis fala, o limiar é ×2,5 e exige 400 ms de fala para
  interromper. A fonte padrão do sistema já é `rnnoise_source`.
- Contorno do bug #19378 isolado em `ClienteVozOllama._mensagem_com_audio()`.
- Ferramentas (comandos) não são oferecidas no modo voz.

### Em aberto

- Validar com microfone real: limiares do VAD e a auto-interrupção pela caixa.
- Latência: avaliar um TTS dedicado e rápido na CPU no lugar do lfm3 só para a
  fala (dependência nova, decisão do parceiro).
- Fase 3: avatar animado.

## Atualização 2026-12-05 — fase 2 (modo voz no chat)

- 🎤 em `ChatMixin._build_chat_input_bar()`, entre o campo e o "Consultar".
- `VoiceMixin` (`agente/gui/pages/voice.py`) + `VoiceWorker` (`agente/gui/workers.py`,
  ponte de callbacks → sinais Qt) + widgets em `agente/gui/widgets/voice.py`
  (`OndaDeVoz`, `BalaoDeVoz`, `BarraDeVoz`).
- Modelo de voz: preferência `voice_audio_model` (escolhida na GUI) ou
  `OLLAMA_AUDIO_MODEL`. Sem nenhum: diálogo lista os modelos do Ollama com
  capacidades `audio` + `speech`; se não houver, mostra "escolha um modelo de
  áudio" e não faz nada. Clique direito no 🎤 troca o modelo.
- Modo ativo: a barra de digitação é escondida e a `BarraDeVoz` (estado + onda
  do microfone + "Cancelar") entra no lugar. Ela é criada sob demanda para não
  mudar a árvore de widgets fora do modo voz.
- Balões: usuário à direita, Metis à esquerda, só onda + 💬. A onda do Metis anima
  enquanto ele fala. 💬 revela a transcrição. Fala cortada antes de completar
  uma frase fica marcada "(interrompido)".
- Histórico: transcrição do usuário e o que o Metis efetivamente falou, em
  texto, pelo `HistoryManager`. O contexto de texto da sessão (user/assistant)
  é passado à conversa por voz.
- Encerra sozinho ao: Cancelar, fechar a janela, sair da página do chat, ou
  trocar de sessão (sem gravar na sessão nova). Não inicia com a IA de texto
  respondendo.
- Testes: `tests/test_gui_voice.py` (worker falso). Integração real (GUI
  offscreen + Ollama + microfone simulado) verificada à mão.

## Atualização 2026-12-05 — correção do loop de auto-interrupção

**Sintoma relatado:** o usuário fala, o Metis não responde e "fica em loop".

**Causa (medida):** com caixa de som, o eco da voz do Metis chega ao microfone
com picos de ~4.300 de RMS contra limiar exigente de 625 (31% dos quadros acima).
Ele se interrompia, transcrevia a própria voz e respondia a ela, sem parar. O
log do Ollama mostrava o ciclo transcrição → resposta → TTS cortado a cada ~6 s.
O "risco aceito" do design, na prática, inviabilizava o uso.

**Correção:** meio-duplex por padrão. Enquanto o Metis fala, o microfone é
ignorado, e volta 0,4 s depois que a caixa para (medido: o eco some em < 30 ms).
Interromper é pelo botão "⏹ Interromper" da barra de voz. Falar por cima só
com `VOICE_BARGE_IN=1` (fone ou `module-echo-cancel`).

**Verificado acusticamente:** pergunta tocada pela caixa → 1 turno, 1 resposta,
nenhum redisparo em 10 s.

**Também:** resposta limitada a 3 trechos falados e `num_predict` 100 (o lfm3
às vezes ignora o limite do prompt; uma resposta de teste durou 22 s). Um 2º
modelo como "cérebro" não cabe na RAM junto com o lfm3 nesta máquina (lfm3
1,4 GB + llama3.2:3b 2,6 GB levou o kernel a matar processos por falta de
memória).

## Atualização 2026-12-05 — "parece que tem outra IA respondendo"

**Sintoma relatado:** o Metis não responde ao usuário; parece repassar a
pergunta para outra IA.

**Causa (reproduzida com o histórico real da sessão):** não há outra IA. A
transcrição veio truncada ("Olá, Metis, o que você é capaz de fazer?" →
"Por lá, Mets, por que você é capaz de fazer?") e, diante de uma frase sem
sentido, o lfm3 sai do papel de assistente e **narra em 3ª pessoa**: "O usuário
pergunta '...'. Ele está se referindo ao assistente Metis...". Com temperatura
0, faz isso de forma determinística.

**Correções:**
- Exemplos de conversa (few-shot) antes do histórico, nunca salvos. Instruções
  no prompt ("nunca fale do usuário em 3ª pessoa") NÃO resolveram: o modelo
  ignorou ou leu a instrução em voz alta. Os exemplos resolveram a narração.
- Transcrição com contexto (pt-BR + nome "Metis"): "Allah me diz" → "Olá Metis";
  evita traduzir para o inglês. Fallback para o prompt simples quando o Ollama
  aborta por repetição (HTTP 500).
- `repeat_penalty` 1,15 na resposta.

**Limite que sobra:** com as correções ele responde ao usuário, em 1ª pessoa,
mas a qualidade é a de um modelo de 1.7B: inventa fatos ("Paulo é uma cidade
na Alemanha"), às vezes repete e às vezes acrescenta comentários sobre a
própria resposta. Isso não se resolve com prompt; exige um modelo maior para
pensar (nuvem, ou local trocando as peças — ver opções A/B na conversa).

## Atualização 2026-12-05 — interface estilo app de voz (passos 1 e 2)

Plano aprovado (em ordem): (1) voz em português; (2) animação reagindo ao som
real + sinal de "pode falar"; (3) tela imersiva com o avatar (absorve a fase 3);
(4) cartão-resumo da conversa no chat + painel ⚙️ (voz, sensibilidade, legendas).

**Feito — passo 1:** voz padrão `female-portuguese` (`VOICE_TTS_VOICE`). As três
vozes (default, female/male-portuguese) foram transcritas corretamente de volta
pelo lfm3; velocidade equivalente.

**Feito — passo 2:**
- `SessaoDeVoz(ao_nivel=...)` emite `("usuario" | "metis", 0..1)` a cada quadro
  do microfone (~33/s). Nível em escala log (−50..−10 dBFS).
- O nível do Metis é o do áudio **saindo na caixa**: o `Reprodutor` agenda o
  nível de cada janela de 50 ms pela hora em que ela toca (o PCM é escrito
  adiantado no pacat).
- `OndaDeVoz` com modos parado / nivel (batida mais recente no centro,
  espalhando para as bordas) / pensando (brilho lento). A barra mostra a sua
  voz ao ouvir e a dele ao falar; o balão do Metis pulsa com a voz dele.
- "Plim" de dois tons (~0,22 s) ao terminar de falar, tocado ainda com o
  microfone surdo (`VOICE_EARCON`). Verificado acusticamente: não gera turno
  falso.

**Feito — passo 3 (tela imersiva; substitui a fase 3 e a `BarraDeVoz`):**
- `TelaDeVoz` (`agente/gui/widgets/voice_screen.py`) ocupa o lugar das mensagens,
  anexos e barra de digitação; o cabeçalho do chat fica. Criada sob demanda.
- O avatar `assets/icons/metis_3d_emoji_512x512.png` (já no projeto, fundo
  transparente) fica no **centro**, não num canto como no design original: é o
  padrão dos apps de voz e foi o aprovado nesta etapa.
- `AvatarDeVoz` por estado, seguindo o som real: ouvindo = anel azul que cresce
  com a voz do usuário; pensando = arcos dourados girando; falando = auréola
  dourada + balanço leve da cabeça + ondas saindo da boca, no ritmo da voz;
  silenciado/carregando = avatar apagado. Brilho em forma de auréola (um brilho
  cheio tingia o fundo atrás do rosto). Animação a ~30 fps só com a tela visível.
- Botões redondos: 🎤 silenciar/reativar (`SessaoDeVoz.silenciar`), ⏹
  interromper (só pensando/falando), ✕ encerrar. Atalhos: Espaço ou clique na
  Metis = interromper; M = silenciar; Esc = encerrar. Cada conversa começa com
  o microfone aberto.

**Feito — passo 4:**
- **Cartão-resumo** (`CartaoConversaVoz`): ao encerrar, entra no chat UM cartão
  "🎙️ Conversa por voz · N trocas · duração", com a transcrição (Você/Metis,
  respostas cortadas marcadas "interrompida") recolhida em "ver transcrição".
  Substitui os balões de voz por turno (`BalaoDeVoz` e `OndaDeVoz` saíram).
  Conversa sem falas não deixa cartão; trocar de sessão no meio também não.
  O histórico continua recebendo cada fala em texto, na hora.
- **Painel ⚙️** no canto da tela de voz (menu): voz (feminina/masculina em
  português, padrão), sensibilidade do microfone (alta/média/baixa →
  `SENSIBILIDADES`, piso do VAD 150/250/450), legendas ao vivo, som de "pode
  falar". Vale na hora (`SessaoDeVoz.ajustar`) e fica salvo em preferências
  (`voice_tts_voice`, `voice_sensitivity`, `voice_captions`, `voice_earcon`),
  que valem por cima do `.env`.
- **Legendas ao vivo** (desligadas por padrão): a transcrição do usuário e cada
  frase da Metis no instante em que começa a soar (`ao_frase`).
- Verificado: GUI offscreen + `VoiceWorker` real + Ollama + microfone simulado
  (ajustes chegam à sessão, legendas frase a frase, cartão ao encerrar).

Com isso o plano de interface (passos 1–4) está completo.

---

## Atualização (2026-12-05): modelos de voz de servidores cadastrados

O modo voz deixou de depender só do Ollama. A conversa tem três papéis, e cada um escolhe um servidor e um modelo:

| Papel | O que faz | Rota no servidor (padrão OpenAI) |
|---|---|---|
| 👂 Ouvido | fala → texto | `/audio/transcriptions` |
| 🧠 Cérebro | escreve a resposta | `/chat/completions` (streaming) |
| 🗣️ Voz | texto → fala | `/audio/speech` (PCM 24 kHz; se o servidor recusar o formato, WAV reamostrado) |

- **Onde se escolhe:** clique direito no 🎤 → "Configurar modelos de voz…". O diálogo é `agente/gui/dialogs/voice_models.py`; ele também abre sozinho quando nada está configurado. O resultado fica na preferência `voice_roles`.
- **Atalho antigo:** "Usar um só modelo de áudio do Ollama…" grava `voice_audio_model` e limpa os papéis.
- **Papel vazio:** usa o modelo de áudio do Ollama. Sem nada configurado, o comportamento é o de antes.
- **Servidores:** são os `custom_servers` do `config_models.json`. A chave segue a mesma regra do chat (`api_key_env` vence `api_key`).
- **Clientes:** papéis com o mesmo servidor e o mesmo modelo dividem um cliente (`montar_cliente`), então o lfm3 continua carregado uma vez só.
- **Raciocínio fora da fala:** `<think>…</think>` no meio do texto é filtrado (`FiltroDePensamento`), e o campo `reasoning` é ignorado.
- **Avisos no diálogo:**
  - o que sai do computador, por papel;
  - dois ou mais modelos diferentes no Ollama ao mesmo tempo (risco de OOM, já visto nesta máquina).
- **Voz fora do Ollama:**
  - o nome da voz vem do diálogo;
  - a seção 🗣️ do ⚙️ some, porque as vozes listadas lá são as do lfm3.

**Medições (2026-12-05), com ouvido Groq `whisper-large-v3-turbo`, cérebro Groq `qwen/qwen3.8-27b` e voz lfm3 local:**

- transcrição em 0,7 s, correta ("Olá Métis, qual é a capital da França?");
- 1º trecho da resposta em 0,4 s;
- numa sessão completa, a fala começou ~2,9 s depois do fim da frase do usuário, contra ~8 s com tudo no lfm3.

**Limites e erros encontrados:**

- **Voz do Groq:** o Orpheus só tem inglês e árabe, e exige aceitar os termos no console. A mensagem do servidor aparece inteira na tela.
- **OpenRouter:** não tem as rotas de áudio; serve só de cérebro.

---

## Atualização (2026-12-06): ouvido local com os modelos do Handy

O app Handy (ditado) baixa modelos de transcrição em `~/.cache/huggingface/hub/models--handy-computer--*-gguf`. Neste PC estão o `parakeet-ultra-Q8_0` (740 MB, 25 línguas com `pt`) e o `whisper-large-v3-turbo-Q8_0` (886 MB).

**Formato:** os arquivos são GGUF com metadados próprios (`stt.*`). Só o motor do Handy abre esse formato, o `transcribe.cpp`, que tem o pacote Python oficial `transcribe-cpp` (org `handy-computer`, a mesma dos modelos). Ele roda na GPU integrada via Vulkan.

**Pelo Ollama não dá:**

- o `mannix/whisper:large-v3-turbo` (envio de usuário) baixa e aparece na lista, mas `/api/show` dá "not found" e `/v1/audio/transcriptions` responde "does not support audio input";
- o Parakeet não existe no Ollama.

O Ollama 0.40.13 tem a rota `/v1/audio/transcriptions`, mas ela não roda nenhum modelo de transcrição que possamos usar aqui.

**Medições** (i5-12450H + Intel ADL GT2; frase de 2,9 s "Metis, me diz uma fruta vermelha."):

| Modelo | Vulkan (iGPU) | Só CPU | Texto |
|---|---|---|---|
| Parakeet Ultra | 0,36 s (1ª vez 1,2 s) | 0,4–0,5 s | "Metes, me diz…" → corrigido para "Metis" |
| Whisper turbo | 10–12 s | 18–24 s | correto, mas lento demais |

Sessão completa com ouvido Parakeet local, cérebro Groq e voz lfm3: a fala começou **~2,1 s** depois do fim da frase. Com o ouvido no Groq eram ~2,9 s, e com tudo no lfm3 eram ~8 s.

**Implementação:**

- **Cliente:** `ClienteOuvidoHandy` carrega o modelo em `aquecer()` (~1–4 s, durante "Carregando o modelo de voz…") e transcreve PCM float32 a 16 kHz. `corrigir_nome_metis` conserta o nome nas variações "Metes", "Medis" e afins.
- **Servidor "handy":** só existe no papel ouvido. `montar_cliente` recusa esse servidor nos outros papéis.
- **Opção "Handy (local)":** só aparece no diálogo se o pacote estiver instalado (`handy_disponivel`) e houver modelos (`listar_modelos_handy`).
  - Os itens mostram "⚡ rápido" e "🐢 lento neste PC".
  - É servidor local: não gera aviso de privacidade.
- **Logs:** o log nativo vai para o `logger` (`set_log_callback`). Sobram 3 linhas impressas no import da biblioteca.
- **Dependências:**
  - `transcribe-cpp` é opcional e entra no `requirements.txt` só como comentário;
  - `numpy` entrou no `requirements.txt` (o modo voz já usava e faltava lá).
