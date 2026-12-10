"""Jogo 14: Mines Tesouro (HMAC-SHA256, RTP 96.50%)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
import re

from games.base import JogoRNG, Resultado


@dataclass
class PartidaMines:
    """Estado interativo de uma partida de Mines 5x5."""

    total_casas: int
    qtd_minas: int
    minas: set[int]
    abertas: list[int] = field(default_factory=list)
    explodiu: bool = False
    encerrada: bool = False


class MinesTesouro(JogoRNG):
    id_jogo = 14
    nome = "Mines Tesouro"
    algoritmo_seed = "HMAC-SHA256"
    rtp_esperado = Decimal("96.50")

    TOTAL_CASAS = 25
    MAX_MULT = Decimal("50.00")

    def palpites_validos(self) -> list[str]:
        return ["Casa 5", "3 minas | 2 casas", "3 minas | 3 casas", "5 minas | 2 casas"]

    def descricao_regras(self) -> str:
        return (
            "Tabuleiro 5x5 com minas ocultas. Escolha casas seguras sem explodir. "
            "Quanto mais casas seguras abrir, maior o multiplicador (RTP 96.50%)."
        )

    @classmethod
    def calcular_multiplicador(cls, qtd_minas: int, casas_seguras: int) -> Decimal:
        if casas_seguras <= 0:
            return Decimal("1.00")
        prob = 1.0
        for i in range(casas_seguras):
            prob *= (cls.TOTAL_CASAS - qtd_minas - i) / (cls.TOTAL_CASAS - i)
        if prob <= 0:
            return cls.MAX_MULT
        mult = Decimal(str(0.965 / prob)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return min(cls.MAX_MULT, max(Decimal("1.01"), mult))

    def iniciar_partida(self, qtd_minas: int = 3) -> PartidaMines:
        if not (1 <= qtd_minas <= 24):
            raise ValueError("Quantidade de minas deve estar entre 1 e 24.")
        indices = list(range(1, self.TOTAL_CASAS + 1))
        # Fisher-Yates parcial com o gerador injetado
        minas: set[int] = set()
        for i in range(qtd_minas):
            j = self.rng.randint(i, len(indices) - 1)
            indices[i], indices[j] = indices[j], indices[i]
            minas.add(indices[i])
        return PartidaMines(total_casas=self.TOTAL_CASAS, qtd_minas=qtd_minas, minas=minas)

    def abrir_casa(self, partida: PartidaMines, casa: int) -> tuple[bool, Decimal]:
        if partida.encerrada or partida.explodiu:
            raise ValueError("Partida ja encerrada.")
        if not (1 <= casa <= partida.total_casas):
            raise ValueError("Casa deve estar entre 1 e 25.")
        if casa in partida.abertas:
            raise ValueError("Casa ja aberta.")
        if casa in partida.minas:
            partida.explodiu = True
            partida.encerrada = True
            return False, Decimal("0.00")
        partida.abertas.append(casa)
        return True, self.calcular_multiplicador(partida.qtd_minas, len(partida.abertas))

    @classmethod
    def _parse_palpite(cls, palpite: str) -> tuple[int, list[int]]:
        texto = (palpite or "").strip().lower()
        m_minas_casas = re.search(r"(\d+)\s*minas?\s*\|\s*(\d+)\s*casas?", texto)
        if m_minas_casas:
            minas = int(m_minas_casas.group(1))
            qtd = int(m_minas_casas.group(2))
            if not (1 <= minas <= 24) or not (1 <= qtd <= 25 - minas):
                raise ValueError("Configuracao de minas/casas invalida.")
            return minas, list(range(1, qtd + 1))

        m_casa = re.fullmatch(r"(?:casa\s*)?(\d{1,2})", texto)
        if m_casa:
            casa = int(m_casa.group(1))
            if not (1 <= casa <= 25):
                raise ValueError("Casa deve estar entre 1 e 25.")
            return 3, [casa]

        raise ValueError("Use 'Casa N' (1..25) ou 'M minas | K casas'.")

    def jogar(self, palpite: str, valor: Decimal) -> Resultado:
        qtd_minas, casas = self._parse_palpite(palpite)
        partida = self.iniciar_partida(qtd_minas)
        for c in casas:
            segura, _ = self.abrir_casa(partida, c)
            if not segura:
                return Resultado(
                    descricao=f"Mina na casa {c}",
                    ganhou=False,
                    multiplicador=Decimal("0.00"),
                    detalhes={"minas": sorted(partida.minas), "explodiu_em": c},
                )

        mult = self.calcular_multiplicador(qtd_minas, len(casas))
        return Resultado(
            descricao=f"{len(casas)} casa(s) segura(s) ({mult:.2f}x)",
            ganhou=True,
            multiplicador=mult,
            detalhes={"minas": sorted(partida.minas), "abertas": casas},
        )
