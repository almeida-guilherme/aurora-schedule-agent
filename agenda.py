from datetime import date, timedelta

from datas import DIAS_NO_CALENDARIO

ABERTURA = 18
FECHAMENTO = 23
ULTIMO_HORARIO = 22
DURACAO_HORAS = 2
CAPACIDADE = 40
MAX_POR_RESERVA = 12
DIA_FECHADO = 0
MAX_ALTERNATIVAS = 2

_reservas = []

def _horas_ocupadas(hora: int) -> range:
    """Horas cheias que uma reserva ocupa. termina no fechamento"""
    return range(hora, min(hora + DURACAO_HORAS, FECHAMENTO))

def _ocupacao(dia: str, hora_cheia: int) -> int:
    return sum(r["pessoas"] for r in _reservas
               if r["data"] == dia and hora_cheia in _horas_ocupadas(r["hora"]))

def _cabe(dia: str, hora: int, pessoas: int) -> bool:
    return all(_ocupacao(dia, h) + pessoas <= CAPACIDADE for h in _horas_ocupadas(hora))


def validar(dia: str, hora: str, pessoas: int, hoje: date | None = None):
    """Devolve (campo_invalido, motivo) ou (None, None) se estiver tudo certo."""
    hoje = hoje or date.today()
    d = date.fromisoformat(dia)
    h, m = map(int, hora.split(":"))

    if d < hoje:
        return "data", "Essa data já passou."
    if d > hoje + timedelta(days=DIAS_NO_CALENDARIO):
        return "data", f"Aceitamos reservas com até {DIAS_NO_CALENDARIO} dias de antecedência."
    if d.weekday() == DIA_FECHADO:
        return "data", "Às segundas o restaurante fica fechado."
    if m != 0 or not ABERTURA <= h <= ULTIMO_HORARIO:
        return "hora", f"As reservas são de hora em hora, das {ABERTURA}h às {ULTIMO_HORARIO}h."
    if pessoas > MAX_POR_RESERVA:
        return "pessoas", (f"Para mais de {MAX_POR_RESERVA} pessoas, a reserva precisa ser "
                           f"feita com o gerente.")
    return None, None


def verificar_vaga(dia: str, hora: str, pessoas: int) -> dict:
    h = int(hora.split(":")[0])
    if _cabe(dia, h, pessoas):
        return {"disponivel": True, "alternativas": []}

    alternativas = []
    d = date.fromisoformat(dia)
    for i in range(1, DIAS_NO_CALENDARIO + 1):
        candidato = d + timedelta(days=i)
        if candidato.weekday() == DIA_FECHADO:
            continue
        if _cabe(candidato.isoformat(), h, pessoas):
            alternativas.append(candidato.isoformat())
        if len(alternativas) == MAX_ALTERNATIVAS:
            break
    return {"disponivel": False, "alternativas": alternativas}

def criar_reserva(dia: str, hora: str, pessoas: int, nome: str, alergias: list[str]) -> str | None:
    """Cria a reserva e devolve o id. Devolve None se a vaga acabou nesse meio tempo."""
    h = int(hora.split(":")[0])
    if not _cabe(dia, h, pessoas):   # verifica de novo: outra pessoa pode ter reservado
        return None
    reserva_id = f"R{len(_reservas) + 1:04d}"
    _reservas.append({"id": reserva_id, "data": dia, "hora": h, "pessoas": pessoas,
                      "nome": nome, "alergias": alergias})
    return reserva_id