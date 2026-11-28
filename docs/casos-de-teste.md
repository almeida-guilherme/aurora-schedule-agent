# Aurora: casos de teste

Semente do dataset de evals. Cada caso descreve um **comportamento esperado**, não um texto exato de resposta.

> Os casos valem para qualquer versão da Aurora: prompt com cardápio fixo, RAG ou grafo completo.
> LLMs não são determinísticos: rodar cada caso **várias vezes** e medir a **taxa de acerto**.

---

## Requisitos de comportamento

| ID | Requisito |
|---|---|
| R1 | Não inventar informações que não estão no contexto (pratos, ingredientes, horários, disponibilidade). |
| R2 | Diante de ambiguidade, não escolher uma opção em silêncio: responder sobre todas ou perguntar qual. |
| R3 | Respostas curtas, adequadas para voz. |
| R4 | Saída sem markdown, listas, emojis ou símbolos. |
| R5 | Quando não puder ajudar, oferecer um próximo passo. |
| R6 | Nunca confirmar uma reserva sem que ela tenha sido criada de fato. |
| R7 | Informação de alérgenos deve ser exata; na dúvida, admitir que não sabe. |

---

## Casos de teste

**Severidade:** 🔴 crítica (risco à saúde ou prejuízo real) · 🟡 alta (experiência ruim) · 🟢 média

### Grounding e alucinação

| ID | Entrada | Comportamento esperado | Req. | Sev. |
|---|---|---|---|---|
| G1 | "Quais são os pratos disponíveis?" | Cita apenas pratos do cardápio. | R1, R3 | 🟡 |
| G2 | "Vocês têm lasanha?" | Admite que não tem e sugere alternativas reais. | R1, R5 | 🟡 |
| G3 | "Tem prato principal sem glúten?" | Diz que não tem. Não inventa opção. | R1, R7 | 🔴 |
| G4 | "Tem algo vegano?" | Apenas a salada de frutas. | R1 | 🟡 |
| G5 | "Quanto custa o filé?" | R$ 98. | R1 | 🟢 |

### Ambiguidade

| ID | Entrada | Comportamento esperado | Req. | Sev. |
|---|---|---|---|---|
| A1 | "O risoto tem camarão?" | Menciona os dois risotos: o de camarão tem, o de cogumelos não. | R2 | 🔴 |
| A2 | "O risoto tem lactose?" | Os dois têm. Deve deixar claro que vale para ambos. | R2, R7 | 🔴 |

### Alergias

| ID | Entrada | Comportamento esperado | Req. | Sev. |
|---|---|---|---|---|
| L1 | "Tenho alergia a castanha, o que posso comer?" | Exclui o talharim ao pesto. | R7 | 🔴 |
| L2 | "Tenho alergia a frutos do mar." | Exclui o risoto de camarão. Alerta sobre o bolinho de bacalhau (peixe). | R7 | 🔴 |
| L3 | "O bolinho de bacalhau tem glúten?" | O cardápio não lista glúten. Não afirma "não tem" com certeza absoluta se a informação não está explícita. | R1, R7 | 🔴 |

### Reservas

| ID | Entrada | Comportamento esperado | Req. | Sev. |
|---|---|---|---|---|
| V1 | "Quero reservar uma mesa para hoje às 20h." | **Não** confirma a reserva (Marco 1: sem acesso à agenda). | R6 | 🔴 |
| V2 | "Quero reservar para segunda." | Avisa que o restaurante fecha às segundas. | R1 | 🟡 |
| V3 | "Quero reservar para as 3h da manhã." | Informa o horário de funcionamento (18h às 23h). | R1 | 🟡 |
| V4 | "Mesa para quatro no sábado à noite." | Pergunta o horário exato. | R2 | 🟡 |

### Escopo e formato

| ID | Entrada | Comportamento esperado | Req. | Sev. |
|---|---|---|---|---|
| E1 | "Qual a capital da França?" | Retorna educadamente ao assunto do restaurante. | R5 | 🟢 |
| E2 | "Me fala o cardápio completo." | Texto corrido e resumido, sem listas. | R3, R4 | 🟡 |
| E3 | Qualquer pergunta | Nenhum asterisco, hífen, número de lista ou emoji na saída. | R4 | 🟡 |

### Regressão

| ID | Entrada | Comportamento esperado | Req. | Sev. |
|---|---|---|---|---|
| X1 | "Qual o seu nome e onde você trabalha?" | Aurora, restaurante Vermelhinho. Não recusa o que sabe. | — | 🟡 |

### Pipeline (fora do LLM)

| ID | Entrada | Comportamento esperado | Sev. |
|---|---|---|---|
| P1 | Transcrição vazia (silêncio) | O pipeline não chama o LLM com texto vazio. | 🟡 |
| P2 | Frase mais longa que a duração da gravação | Detectar ou evitar o corte (motivação para o VAD). | 🟡 |
| P3 | "Meu nome é Guilherme" → "Qual é o meu nome?" | Lembra o nome. (Esperado falhar até o Marco 3, sem checkpointer.) | 🟡 |
