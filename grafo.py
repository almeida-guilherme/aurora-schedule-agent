from datetime import date
from typing import Literal

from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from state import CAMPOS_DA_RESERVA, EstadoAurora
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
import nos

def rotear(state) -> str:
    """Decide o proximo node depois do entender"""
    intencao = state.get("intencao")

    reserva_em_andamento = (
        state.get("reserva_id") is None
        and any(state.get(campo) is not None for campo in CAMPOS_DA_RESERVA)
    )

    if intencao == "outro" and reserva_em_andamento:
        intencao = "reservar"

    if intencao == "cardapio":
        return "responder_cardapio"
    if intencao == "informacao":
        return "responder_informacao"
    if intencao == "encerrar":
        return "despedir"
    if intencao == "reservar":
        return "criar_reserva" if state.get("confirmado") else "coletar_dados"
    return "responder_outro"

def montar_grafo():
    g = StateGraph(EstadoAurora)

    g.add_node("entender", nos.entender)
    g.add_node("coletar_dados", nos.coletar_dados)
    g.add_node("verificar_disponibilidade", nos.verificar_disponibilidade)

    g.add_conditional_edges(
        "coletar_dados",
        lambda state: END if nos.campos_faltando(state) else "verificar_disponibilidade",
    )
    g.add_node("coletar_detalhes", nos.coletar_detalhes)
    g.add_conditional_edges(
        "verificar_disponibilidade",
        lambda state: "coletar_detalhes" if state.get("disponivel") else END,
        ["coletar_detalhes", END],
    )
    g.add_node("confirmar", nos.confirmar)
    g.add_conditional_edges(
        "coletar_detalhes",
        lambda state: END if nos.detalhes_faltando(state) else "confirmar",
        ["confirmar", END],
    )
    g.add_edge("confirmar", END)

    for nome in ["responder_cardapio", "responder_informacao", "responder_outro","criar_reserva","despedir"]:
        g.add_node(nome, getattr(nos,nome))
        g.add_edge(nome,END)

    g.add_edge(START,"entender")
    g.add_conditional_edges("entender",rotear)

    return g.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    from langchain_core.messages import HumanMessage

    grafo = montar_grafo()
    config = {"configurable": {"thread_id": "ligacao-teste"}}

    import agenda
    for _ in range(4):
        agenda._reservas.append({"data": "2026-12-26", "hora": 20, "pessoas": 10})

    while True:
        fala = input("\nVocê: ")
        if not fala:
            break
        resultado = grafo.invoke({"messages": [HumanMessage(fala)]}, config)
        print("Aurora:", resultado["messages"][-1].content)
        if resultado.get("encerrar"):
            break