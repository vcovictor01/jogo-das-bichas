"""Jogo 18: Blackjack Virtual (Xoshiro256, RTP ~99.50%)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from games.base import JogoRNG, Resultado

NAIPES = ("Espadas", "Copas", "Ouros", "Paus")
VALORES_CARTA = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")


def valor_mao(cartas: list[str]) -> tuple[int, bool]:
    """Retorna (total, eh_soft) considerando As valendo 11 ou 1."""
    total = 0
    ases = 0
    for carta in cartas:
        rank = carta.split()[0]
        if rank == "A":
            total += 11
            ases += 1
        elif rank in {"J", "Q", "K"}:
            total += 10
        else:
            total += int(rank)
    while total > 21 and ases > 0:
        total -= 10
        ases -= 1
    return total, ases > 0


@dataclass
class MaoBlackjack:
    """Estado interativo de uma mao de Blackjack para a UI."""

    baralho: list[str]
    jogador: list[str] = field(default_factory=list)
    banca: list[str] = field(default_factory=list)
    encerrada: bool = False


class BlackjackVirtual(JogoRNG):
    id_jogo = 18
    nome = "Blackjack Virtual"
    algoritmo_seed = "Xoshiro256"
    rtp_esperado = Decimal("99.50")

    def palpites_validos(self) -> list[str]:
        return ["Jogar mao"]

    def descricao_regras(self) -> str:
        return (
            "Aproxime-se de 21 sem estourar. Banca compra ate 17. "
            "Blackjack natural paga 2.50x, vitoria paga 2.00x e empate devolve 1.00x."
        )

    def _novo_baralho(self) -> list[str]:
        baralho = [f"{v} de {n}" for n in NAIPES for v in VALORES_CARTA]
        for i in range(len(baralho) - 1, 0, -1):
            j = self.rng.randint(0, i)
            baralho[i], baralho[j] = baralho[j], baralho[i]
        return baralho

    def iniciar_mao(self) -> MaoBlackjack:
        baralho = self._novo_baralho()
        mao = MaoBlackjack(baralho=baralho)
        mao.jogador = [baralho.pop(), baralho.pop()]
        mao.banca = [baralho.pop(), baralho.pop()]
        return mao

    def pedir_carta(self, mao: MaoBlackjack) -> MaoBlackjack:
        if not mao.encerrada:
            mao.jogador.append(mao.baralho.pop())
            pts, _ = valor_mao(mao.jogador)
            if pts >= 21:
                self.finalizar_mao(mao)
        return mao

    def finalizar_mao(self, mao: MaoBlackjack) -> Resultado:
        mao.encerrada = True
        pts_j, _ = valor_mao(mao.jogador)
        pts_b, _ = valor_mao(mao.banca)

        bj_j = len(mao.jogador) == 2 and pts_j == 21
        bj_b = len(mao.banca) == 2 and pts_b == 21

        if bj_j and not bj_b:
            return Resultado(
                descricao=f"Blackjack natural! ({pts_j} vs {pts_b})",
                ganhou=True,
                multiplicador=Decimal("2.65"),
                detalhes={"jogador": mao.jogador, "banca": mao.banca},
            )
        if bj_b and not bj_j:
            return Resultado(
                descricao=f"Banca fez Blackjack ({pts_j} vs {pts_b})",
                ganhou=False,
                multiplicador=Decimal("0.00"),
                detalhes={"jogador": mao.jogador, "banca": mao.banca},
            )

        if pts_j > 21:
            return Resultado(
                descricao=f"Estourou com {pts_j}",
                ganhou=False,
                multiplicador=Decimal("0.00"),
                detalhes={"jogador": mao.jogador, "banca": mao.banca},
            )

        while True:
            pts_b, _ = valor_mao(mao.banca)
            if pts_b >= 17:
                break
            mao.banca.append(mao.baralho.pop())

        if pts_b > 21 or pts_j > pts_b:
            return Resultado(
                descricao=f"Jogador venceu ({pts_j} vs {pts_b})",
                ganhou=True,
                multiplicador=Decimal("2.00"),
                detalhes={"jogador": mao.jogador, "banca": mao.banca},
            )
        if pts_j == pts_b:
            return Resultado(
                descricao=f"Empate ({pts_j} vs {pts_b})",
                ganhou=True,
                multiplicador=Decimal("1.00"),
                detalhes={"jogador": mao.jogador, "banca": mao.banca},
            )
        return Resultado(
            descricao=f"Banca venceu ({pts_j} vs {pts_b})",
            ganhou=False,
            multiplicador=Decimal("0.00"),
            detalhes={"jogador": mao.jogador, "banca": mao.banca},
        )

    def jogar(self, palpite: str, valor: Decimal) -> Resultado:
        """Executa uma mao automatica usando estrategia basica contra a carta da banca."""
        mao = self.iniciar_mao()
        carta_banca = mao.banca[0].split()[0]
        val_banca = 11 if carta_banca == "A" else (10 if carta_banca in {"J", "Q", "K"} else int(carta_banca))

        pts_j, _ = valor_mao(mao.jogador)
        pts_b, _ = valor_mao(mao.banca)
        if not ((len(mao.jogador) == 2 and pts_j == 21) or (len(mao.banca) == 2 and pts_b == 21)):
            while True:
                pts_j, soft = valor_mao(mao.jogador)
                if pts_j >= 21:
                    break
                if soft:
                    if pts_j <= 17 or (pts_j == 18 and val_banca >= 9):
                        mao.jogador.append(mao.baralho.pop())
                        continue
                    break
                if pts_j <= 11:
                    mao.jogador.append(mao.baralho.pop())
                elif pts_j == 12 and val_banca in {2, 3, 7, 8, 9, 10, 11}:
                    mao.jogador.append(mao.baralho.pop())
                elif 13 <= pts_j <= 16 and val_banca >= 7:
                    mao.jogador.append(mao.baralho.pop())
                else:
                    break

        return self.finalizar_mao(mao)
