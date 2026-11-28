# Agente de Voz em Tempo Real: Restaurante

Guia de estudo e decisões do projeto. Sem código: as respostas são suas.

---

## ✅ Decisões já tomadas

- **Domínio:** reservas de restaurante.
- **Pipeline base:** voz → STT → LLM (com loop de tools) → TTS → voz.
- **Canal:** ligação em tempo real. O Telegram (áudio assíncrono) fica para um projeto paralelo, com outra camada de transporte.
- **Tools (menor privilégio):** apenas *consultar eventos* e *criar eventos*. Apagar e editar fica com o dono do restaurante.
- **Ordem do fluxo:** primeiro verificar horário, depois coletar informações extras (alergias etc.).
- **Sem horário disponível:** o agente oferece horários alternativos.
- **Mensagem de espera (filler):** avisar o usuário enquanto o calendário é consultado.
- **Prefetching:** carregar a agenda no início da ligação, em paralelo.
- **Observabilidade:** LangSmith.

---

## ❓ Perguntas em aberto

### 1. Mensagem de espera e interrupção
- [ ] A filler message precisa passar pelo LLM, ou pode ser uma frase fixa?
- [ ] Se o usuário fala enquanto o grafo está rodando, existem duas execuções no mesmo estado. Como evitar conflito?
- [ ] Pesquisar: **barge-in** e **double texting no LangGraph** (*reject*, *enqueue*, *interrupt*, *rollback*). Qual faz sentido para uma ligação?

### 2. Tools e guardrails
- [ ] Se o LLM pedir uma reserva às 3h da manhã ou numa data passada, quem barra: o prompt ou o código da tool? Qual dos dois é confiável?
- [ ] Dois clientes ligam ao mesmo tempo pela última mesa das 20h. O que impede a reserva duplicada?

### 3. Estado e persistência
- [ ] Qual a diferença entre o **state** de uma execução e a **persistência** entre turnos?
- [ ] Pesquisar: **checkpointer** e **thread_id** no LangGraph.
- [ ] Numa ligação, o que serve de thread_id?

### 4. Modelagem de capacidade ⚠️ (decisão mais importante)
- [ ] Um restaurante tem várias mesas, de tamanhos diferentes. Um evento no Google Calendar representa isso bem?
- [ ] Como responder "às 20h ainda cabem 6 pessoas"?
- [ ] Google Calendar é a fonte de verdade certa, ou um banco SQL faz mais sentido? (O projeto do vídeo usa SQL.)

### 5. Latência
- [ ] O TTS precisa da resposta inteira do LLM, ou pode começar pela primeira frase?
- [ ] Como o sistema sabe que o usuário parou de falar? Pesquisar: **VAD (Voice Activity Detection)**.
- [ ] Pesquisar: *streaming* de LLM, *streaming STT*, *time to first audio*.
- [ ] O LangSmith só enxerga o que roda dentro do grafo. Como rastrear STT, TTS e rede também?
- [ ] Qual métrica o usuário sente? (Fim da fala dele → primeiro som da resposta.) Onde medir?

### 6. Prefetching
- [ ] A agenda carregada no início ainda é confiável 3 minutos depois? O que fazer na hora de criar a reserva?
- [ ] Quanto da agenda carregar (dia? semana?) e quanto disso vai para o contexto do LLM?

### 7. Erros do STT e confirmação
- [ ] Antes de criar a reserva, o agente lê de volta data, horário, nº de pessoas e nome?
- [ ] Perguntar de novo toda vez irrita. Quando vale a pena confirmar?

---

## 📝 Exercício de desenho (em texto)

1. **Campos do state:** o que o grafo precisa saber em cada momento (intenção, data, nº de pessoas, ...).
2. **Nodes e arestas:** de onde para onde, e qual condição decide o caminho.
3. **Modelagem da capacidade** do restaurante.

---

## 🛠️ Marcos práticos

> Teoria e prática andam juntas: cada marco responde algumas perguntas acima.

- [ ] **Marco 1: pipeline de voz "burro".** STT → LLM → TTS num script simples, sem grafo, sem tools. Só ida e volta. Medir quanto tempo cada etapa leva.
- [ ] **Marco 2: streaming.** Fazer o áudio começar antes do LLM terminar. Comparar a latência com o Marco 1.
- [ ] **Marco 3: grafo em texto.** O fluxo de reserva no LangGraph usando só texto no terminal, com tools falsas (dados fixos) e checkpointer.
- [ ] **Marco 4: tools reais.** Ligar a fonte de verdade (Calendar ou SQL), com validação no código e proteção contra reserva duplicada.
- [ ] **Marco 5: juntar tudo.** Voz + grafo via FastAPI/WebSocket, com tracing no LangSmith.
- [ ] **Marco 6: robustez.** Interrupção, confirmação, erros do STT, filler message.
- [ ] **Depois:** RAG do cardápio, Telegram.
