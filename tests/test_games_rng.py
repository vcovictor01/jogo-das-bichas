"""Testes unitarios dos geradores RNG e simulacao de 1 milhao de rodadas para validar RTP."""

from __future__ import annotations

from decimal import Decimal
import pytest

from games.rng import (
    ChaCha20RNG,
    HMACSHA256RNG,
    MersenneTwisterRNG,
    Xoshiro256RNG,
    criar_gerador,
)
from games.rng_games import CATALOGO_RNG, obter_jogo_rng
from games.rng_games.blackjack import BlackjackVirtual
from games.rng_games.cara_coroa import CaraOuCoroa
from games.rng_games.crash import CrashFoguete
from games.rng_games.dice import DiceClassico
from games.rng_games.jogo_bicho import JogoDoBichoDigital
from games.rng_games.mines import MinesTesouro
from games.rng_games.plinko import PlinkoBichas
from games.rng_games.roleta import RoletaVirtual
from games.rng_games.slots import SlotsBichosDaSorte, SlotsSelvaDourada


def test_estrategias_rng_determinismo_e_intervalo():
    algoritmos = ["Mersenne Twister", "HMAC-SHA256", "ChaCha20", "Xoshiro256"]
    for algo in algoritmos:
        g1 = criar_gerador(algo, seed="semente-teste")
        g2 = criar_gerador(algo, seed="semente-teste")
        seq1 = [g1.random_float() for _ in range(20)]
        seq2 = [g2.random_float() for _ in range(20)]
        assert seq1 == seq2
        assert all(0.0 <= x < 1.0 for x in seq1)


def test_catalogo_completo_jogos_rng():
    assert set(CATALOGO_RNG.keys()) == set(range(11, 21))
    for id_jogo in range(11, 21):
        jogo = obter_jogo_rng(id_jogo, gerador=MersenneTwisterRNG(seed=42))
        palpite = jogo.palpites_validos()[0]
        res = jogo.jogar(palpite, Decimal("10.00"))
        assert isinstance(res.descricao, str) and len(res.descricao) > 0
        assert res.calcular_premio(Decimal("10.00")) >= Decimal("0.00")


def test_mines_e_blackjack_interativos():
    mines = MinesTesouro(gerador=MersenneTwisterRNG(seed=123))
    partida = mines.iniciar_partida(qtd_minas=3)
    assert len(partida.minas) == 3
    casa_segura = next(c for c in range(1, 26) if c not in partida.minas)
    ok, mult = mines.abrir_casa(partida, casa_segura)
    assert ok is True
    assert mult > Decimal("1.00")

    bj = BlackjackVirtual(gerador=Xoshiro256RNG(seed=123))
    mao = bj.iniciar_mao()
    assert len(mao.jogador) == 2
    assert len(mao.banca) == 2
    res = bj.finalizar_mao(mao)
    assert res.multiplicador >= Decimal("0.00")


@pytest.mark.parametrize(
    "cls_jogo, palpite, tolerancia_pp",
    [
        (CaraOuCoroa, "Cara", 0.35),
        (RoletaVirtual, "Vermelho", 0.35),
        (JogoDoBichoDigital, "Grupo 10 - Coelho", 0.55),
        (SlotsSelvaDourada, "Girar", 0.45),
        (SlotsBichosDaSorte, "Girar", 0.45),
        (CrashFoguete, "Saque em 2.00x", 0.35),
        (MinesTesouro, "3 minas | 2 casas", 0.40),
        (DiceClassico, "Abaixo de 50", 0.35),
        (PlinkoBichas, "Soltar bolinha", 0.40),
        (BlackjackVirtual, "Jogar mao", 0.80),
    ],
)
def test_simulacao_um_milhao_de_rodadas_rtp(cls_jogo, palpite, tolerancia_pp):
    """Simula 1.000.000 de rodadas por jogo e compara RTP observado com a tabela jogo_rng."""
    rodadas = 1_000_000
    gerador = Xoshiro256RNG(seed=2026)
    jogo = cls_jogo(gerador=gerador)

    # Loop otimizado usando o metodo jogar() do proprio jogo
    valor = Decimal("1.00")
    total_retorno = 0.0
    jogar = jogo.jogar
    for _ in range(rodadas):
        res = jogar(palpite, valor)
        if res.ganhou:
            total_retorno += float(res.multiplicador)

    rtp_observado = (total_retorno / rodadas) * 100.0
    rtp_tabela = float(jogo.rtp_esperado)
    assert abs(rtp_observado - rtp_tabela) <= tolerancia_pp, (
        f"{jogo.nome}: RTP observado={rtp_observado:.2f}%, esperado={rtp_tabela:.2f}%"
    )
