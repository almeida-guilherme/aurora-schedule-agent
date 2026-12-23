from datetime import date, timedelta

DIAS_DA_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
                  "sexta-feira", "sábado", "domingo"]

DIAS_NO_CALENDARIO = 14

def montar_calendario(hoje: date | None = None, dias: int = DIAS_NO_CALENDARIO) -> str:
    """Texto com hoje e os próximos dias, para o LLM consultar em vez de calcular."""
    hoje = hoje or date.today()
    linhas = [f"Hoje: {DIAS_DA_SEMANA[hoje.weekday()]}, {hoje.isoformat()}", "Próximos dias:"]

    for i in range(1, dias + 1):
        dia = hoje + timedelta(days=i)
        rotulo = " (amanhã)" if i == 1 else ""
        linhas.append(f"- {DIAS_DA_SEMANA[dia.weekday()]}{rotulo}: {dia.isoformat()}")

    return "\n".join(linhas)

def formatar_data(dia_iso:str ) -> str:
    d = date.fromisoformat(dia_iso)
    return f"{DIAS_DA_SEMANA[d.weekday()]}, dia {d.day}"