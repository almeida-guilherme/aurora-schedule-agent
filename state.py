from typing import Annotated, Literal, TypedDict
from langgraph.graph.message import add_messages

class EstadoAurora(TypedDict):
    messages: Annotated[list, add_messages]
    intencao: Literal["reservar","cardapio","informacao","encerrar","outro"] | None

    data: str | None
    hora: str | None
    pessoas: int | None
    nome: str | None
    alergias: list[str] | None

    disponivel: bool | None
    horarios_alternativos: list[str]
    confirmado: bool
    reserva_id: str | None
    encerrar: bool

CAMPOS_DA_RESERVA = ["data", "hora", "pessoas", "nome", "alergias"]
CAMPOS_DA_VAGA = ["data", "hora", "pessoas"]