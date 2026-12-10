"""Registro central dos jogos RNG mapeados por id_jogo."""

from __future__ import annotations

from games.base import JogoRNG
from games.rng import GeradorAleatorio
from games.rng_games.blackjack import BlackjackVirtual
from games.rng_games.cara_coroa import CaraOuCoroa
from games.rng_games.crash import CrashFoguete
from games.rng_games.dice import DiceClassico
from games.rng_games.jogo_bicho import JogoDoBichoDigital
from games.rng_games.mines import MinesTesouro
from games.rng_games.plinko import PlinkoBichas
from games.rng_games.roleta import RoletaVirtual
from games.rng_games.slots import SlotsBichosDaSorte, SlotsSelvaDourada

CATALOGO_RNG: dict[int, type[JogoRNG]] = {
    11: SlotsSelvaDourada,
    12: SlotsBichosDaSorte,
    13: CrashFoguete,
    14: MinesTesouro,
    15: DiceClassico,
    16: PlinkoBichas,
    17: RoletaVirtual,
    18: BlackjackVirtual,
    19: CaraOuCoroa,
    20: JogoDoBichoDigital,
}


def obter_jogo_rng(id_jogo: int, gerador: GeradorAleatorio | None = None) -> JogoRNG:
    """Instancia o jogo RNG correspondente ao id_jogo da tabela jogo_rng."""
    classe = CATALOGO_RNG.get(id_jogo)
    if classe is None:
        raise KeyError(f"Jogo RNG {id_jogo} nao implementado.")
    return classe(gerador=gerador)
