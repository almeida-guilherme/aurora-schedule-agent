from datetime import date

from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI

from datas import montar_calendario
from state import CAMPOS_DA_RESERVA, CAMPOS_DA_VAGA
from prompt import PROMPT_ENTENDER
from schemas import Entendimento
from langchain_core.messages import AIMessage


llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
extrator = llm.with_structured_output(Entendimento)

def responder_cardapio(state):
    return {"messages":[AIMessage("[cardápio] Ainda vou aprender a responder sobre os pratos.")]}

def responder_informacao(state):
    return {"messages":[AIMessage("[informação] Abrimos de terça a domingo, das 18h às 23h.")]}

def responder_outro(state):
    return {"messages":[AIMessage("[outro] Posso te ajudar com reservas ou dúvidas sobre o cardápio.")]}

def coletar_dados(state):
    return {"messages": [AIMessage(f"[coletar] Dados até agora: data={state.get('data')}, " f"hora={state.get('hora')}, pessoas={state.get('pessoas')}")]}

def criar_reserva(state):
    return {"messages": [AIMessage("[reserva] (ainda não cria de verdade)")]}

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


if __name__ == "__main__":
    from langchain_core.messages import AIMessage, HumanMessage

    frases = [
        "Quero uma mesa para quatro no sábado às oito",
        "Vocês têm lasanha?",
        "Obrigado, era só isso",
        "Meu nome é Guilherme e tenho alergia a camarão",
        "Não tenho nenhuma alergia",
        "Quero reservar amanha as sete",
        "Quero reservar no sabado que vem"
    ]
    for frase in frases:
        estado = {"messages": [HumanMessage(frase)], "confirmado": False}
        print(f"{frase}\n  → {entender(estado)}\n")

    # Teste com contexto: a resposta só faz sentido olhando a pergunta anterior
    estado = {"messages": [AIMessage("Para quantas pessoas?"), HumanMessage("quatro")],
              "confirmado": False}
    print(f"[contexto] quatro\n  → {entender(estado)}")