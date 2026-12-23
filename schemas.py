from typing import Literal

from pydantic import BaseModel, Field

SO_SE_DITO = ("Preencha SOMENTE se o cliente disse isso explicitamente na ÚLTIMA fala. "
              "Se não disse, deixe null. Nunca deduza, complete ou chute.")


class Entendimento(BaseModel):
    """O que o LLM extrai de cada fala do cliente."""

    intencao: Literal["reservar", "cardapio", "informacao", "encerrar", "outro"] = Field(
        description="reservar: quer fazer ou ajustar uma reserva, OU está informando dados de uma "
                    "reserva (data, hora, número de pessoas, nome, alergias), inclusive respondendo "
                    "a uma pergunta da Aurora. cardapio: pergunta sobre pratos, ingredientes ou "
                    "preços. informacao: horário de funcionamento, endereço etc. encerrar: quer "
                    "terminar a ligação. outro: qualquer outra coisa."
    )
    data: str | None = Field(None, description=f"Data da reserva no formato AAAA-MM-DD, usando o "
                             f"calendário fornecido. {SO_SE_DITO}")
    hora: str | None = Field(None, description=f"Hora da reserva no formato HH:MM (24h). "
                             f"'oito da noite' = '20:00'. {SO_SE_DITO}")
    pessoas: int | None = Field(None, description=f"Número de pessoas da reserva. {SO_SE_DITO}")
    nome: str | None = Field(None, description=f"Nome do cliente para a reserva. {SO_SE_DITO}")
    alergias: list[str] | None = Field(None, description=(
        "Alergias ou restrições alimentares. ATENÇÃO, este campo afeta a saúde do cliente. "
        "Preencha com a lista de alergias SOMENTE se o cliente citou alergias na última fala. "
        "Devolva lista vazia [] SOMENTE se o cliente disse explicitamente que NÃO tem alergias "
        "(ex.: 'não tenho alergia', 'nenhuma'). Em qualquer outro caso, deixe null."))
    resposta_confirmacao: Literal["sim", "nao"] | None = Field(None, description=(
        "Preencha SOMENTE se a última mensagem da Aurora pedia para confirmar a reserva "
        "e o cliente respondeu a isso. Caso contrário, deixe null."))