"""Registro dos jogos Ao Vivo disponiveis na plataforma."""

from __future__ import annotations

from games.base import JogoAoVivo
from games.live_games.bingo import BingoDaSorte
from games.live_games.corrida import CorridaDeBichos
from games.live_games.roleta_live import RoletaAoVivo
from games.rng import GeradorAleatorio

CATALOGO_AO_VIVO: dict[int, type[JogoAoVivo]] = {
    1: RoletaAoVivo,
    5: BingoDaSorte,
    6: CorridaDeBichos,
}


def obter_jogo_ao_vivo(id_jogo: int, gerador: GeradorAleatorio | None = None) -> JogoAoVivo:
    """Instancia um motor de jogo ao vivo pelo ID da tabela jogo."""
    cls = CATALOGO_AO_VIVO.get(id_jogo)
    if cls is None:
        raise ValueError(f"Jogo ao vivo com ID {id_jogo} ainda nao possui motor implementado.")
    return cls(gerador=gerador)
