from datetime import date

from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI

import agenda
from datas import formatar_data
from datas import montar_calendario
from state import CAMPOS_DA_RESERVA, CAMPOS_DA_VAGA
from prompt import PROMPT_ENTENDER, PROMPT_CARDAPIO
from schemas import Entendimento
from langchain_core.messages import AIMessage

PERGUNTAS = {
    "data": "Para qual dia seria a reserva?",
    "hora": "E para qual horario?",
    "pessoas": "Para quantas pessoas?",
}

CAMPOS_DETALHES = ["nome", "alergias"]

PERGUNTAS_DETALHES = {
    "nome": "Em nome de quem fica a reserva?",
    "alergias": "Alguém do grupo tem alguma alergia ou restrição alimentar?",
}

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
extrator = llm.with_structured_output(Entendimento)

def proxima_pergunta(state) -> str | None:
    """A próxima pergunta da reserva em andamento, ou None se não houver."""
    if state.get("reserva_id"):
        return None
    faltando = campos_faltando(state)
    if faltando:
        return PERGUNTAS[faltando[0]]
    faltando = detalhes_faltando(state)
    if faltando and state.get("disponivel"):
        return PERGUNTAS_DETALHES[faltando[0]]
    return None

def responder_cardapio(state):
    prompt = PROMPT_CARDAPIO
    if state.get("alergias"):
        prompt += (f"\n\nATENÇÃO: o cliente informou alergia a: {', '.join(state['alergias'])}. "
                   f"Nunca sugira pratos que contenham isso.")
    resposta = llm.invoke([SystemMessage(prompt), *state["messages"][-6:]])
    pergunta = proxima_pergunta(state)
    if pergunta and any(state.get(c) is not None for c in CAMPOS_DA_RESERVA):
        resposta = AIMessage(f"{resposta.content} E voltando à reserva: {pergunta}")
    return {"messages": [resposta]}

def detalhes_faltando(state) -> list[str]:
    return [campo for campo in CAMPOS_DETALHES if state.get(campo) is None]


def coletar_detalhes(state):
    faltando = detalhes_faltando(state)
    if not faltando:
        return {}
    return {"messages": [AIMessage(PERGUNTAS_DETALHES[faltando[0]])]}


def confirmar(state):
    hora = state["hora"].split(":")[0]
    texto = (f"Então fica assim: mesa para {state['pessoas']} pessoas, "
             f"{formatar_data(state['data'])}, às {hora}h, em nome de {state['nome']}.")
    if state["alergias"]:
        texto += f" Vou anotar a alergia a {', '.join(state['alergias'])}."
    texto += " Posso confirmar?"
    return {"messages": [AIMessage(texto)]}


def criar_reserva(state):
    if state.get("reserva_id"):   # proteção: nunca cria a mesma reserva duas vezes
        return {"messages": [AIMessage("Sua reserva já está confirmada. Posso ajudar em mais alguma coisa?")]}

    reserva_id = agenda.criar_reserva(state["data"], state["hora"], state["pessoas"],
                                      state["nome"], state["alergias"])
    if reserva_id is None:
        return {"disponivel": False, "confirmado": False,
                "messages": [AIMessage("Que pena, esse horário acabou de ser preenchido. "
                                       "Quer tentar outro dia ou horário?")]}

    return {"reserva_id": reserva_id,
            "messages": [AIMessage("Prontinho, sua reserva está confirmada! "
                                   "Posso ajudar em mais alguma coisa?")]}

def verificar_disponibilidade(state):
    dia, hora, pessoas = state["data"], state["hora"], state["pessoas"]

    campo, motivo = agenda.validar(dia, hora, pessoas)
    if campo:
        return {"messages": [AIMessage(f"{motivo} {PERGUNTAS[campo]}")], campo: None}

    resultado = agenda.verificar_vaga(dia, hora, pessoas)
    if resultado["disponivel"]:
        return {"disponivel": True}

    alternativas = resultado["alternativas"]
    pedido = f"{formatar_data(dia)}, às {hora.split(':')[0]}h"
    if alternativas:
        opcoes = " ou ".join(formatar_data(a) for a in alternativas)
        texto = (f"Infelizmente {pedido} já está lotado. No mesmo horário, tenho vaga "
                 f"{opcoes}. Algum desses serve para você?")
    else:
        texto = (f"Infelizmente {pedido} já está lotado, e não encontrei vaga nesse "
                 f"horário nos próximos dias. Quer tentar outro horário?")
    return {"disponivel": False, "horarios_alternativos": alternativas,
            "messages": [AIMessage(texto)]}
def campos_faltando(state)-> list[str]:
    return [campo for campo in CAMPOS_DA_VAGA if state.get(campo) is None]

def responder_informacao(state):
    return {"messages":[AIMessage("[informação] Abrimos de terça a domingo, das 18h às 23h.")]}

def responder_outro(state):
    return {"messages":[AIMessage("[outro] Posso te ajudar com reservas ou dúvidas sobre o cardápio.")]}

def coletar_dados(state):
    faltando = campos_faltando(state)
    if not faltando:
        return {}   # tudo preenchido: não pergunta nada, o grafo segue para a verificação
    return {"messages": [AIMessage(PERGUNTAS[faltando[0]])]}


def despedir(state):
    return {"messages":[AIMessage("[despedida] Obrigada por ligar, até logo!")], "encerrar": True}

def entender(state):
    hoje = date.today()
    sistema = SystemMessage(PROMPT_ENTENDER.format(calendario=montar_calendario()))

    resultado = extrator.invoke([sistema, *state["messages"][-6:]])

    atualizacao = {"intencao":resultado.intencao}

    mudou = []
    for campo in CAMPOS_DA_RESERVA:
        valor = getattr(resultado, campo)
        if valor is not None and valor != state.get(campo):
            atualizacao[campo] = valor
            mudou.append(campo)

    if any(campo in CAMPOS_DA_VAGA for campo in mudou):
        atualizacao["disponivel"] = None
        atualizacao["horarios_alternativos"] = []

    if mudou:
        atualizacao["confirmado"] = False
    elif resultado.resposta_confirmacao == "sim":
        atualizacao["confirmado"] = True
    elif resultado.resposta_confirmacao == "nao":
        atualizacao["confirmado"] = False

    return atualizacao
