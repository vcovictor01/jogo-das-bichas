"""Protocolo JSON orientado a linha (NDJSON) para comunicacao TCP das mesas ao vivo."""

from __future__ import annotations

import json
from typing import Any

# Mensagens do cliente -> servidor
MSG_HELLO = "HELLO"
MSG_JOIN = "JOIN"
MSG_BET = "BET"
MSG_LEAVE = "LEAVE"

# Mensagens do servidor -> cliente
MSG_LOBBY = "LOBBY"
MSG_ROUND_OPEN = "ROUND_OPEN"
MSG_BET_ACK = "BET_ACK"
MSG_BET_REJECT = "BET_REJECT"
MSG_TICK = "TICK"
MSG_RESULT = "RESULT"
MSG_ERROR = "ERROR"

TEXTOS_IDIOMA: dict[str, dict[str, str]] = {
    "Portugues": {
        "aguardando": "Aguardando participantes",
        "apostas_abertas": "Apostas abertas",
        "em_andamento": "Rodada em andamento",
        "resultado": "Resultado apurado",
    },
    "Ingles": {
        "aguardando": "Waiting for players",
        "apostas_abertas": "Bets open",
        "em_andamento": "Round in progress",
        "resultado": "Round finished",
    },
    "Espanhol": {
        "aguardando": "Esperando participantes",
        "apostas_abertas": "Apuestas abiertas",
        "em_andamento": "Ronda en curso",
        "resultado": "Resultado final",
    },
}


def texto_estado(idioma: str | None, chave: str) -> str:
    """Retorna rotulo localizado do estado da mesa conforme jogo_ao_vivo.idioma."""
    dic = TEXTOS_IDIOMA.get(idioma or "Portugues", TEXTOS_IDIOMA["Portugues"])
    return dic.get(chave, chave)


def codificar_mensagem(tipo: str, **dados: Any) -> bytes:
    """Serializa uma mensagem JSON terminada por quebra de linha (UTF-8)."""
    payload = {"tipo": tipo, **dados}
    return (json.dumps(payload, ensure_ascii=True, default=str) + "\n").encode("utf-8")


def decodificar_linha(linha: str | bytes) -> dict[str, Any]:
    """Desserializa uma linha JSON recebida pelo socket TCP."""
    texto = linha.decode("utf-8") if isinstance(linha, bytes) else linha
    texto = texto.strip()
    if not texto:
        raise ValueError("Linha vazia no protocolo.")
    obj = json.loads(texto)
    if not isinstance(obj, dict) or not isinstance(obj.get("tipo"), str):
        raise ValueError("Mensagem de protocolo invalida: campo 'tipo' ausente.")
    return obj
