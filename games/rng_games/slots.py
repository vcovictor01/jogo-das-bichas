"""Jogos 11 e 12: Slots Selva Dourada (RTP 96.00%) e Slots Bichos da Sorte (RTP 95.50%)."""

from __future__ import annotations

from decimal import Decimal

from games.base import JogoRNG, Resultado

# Cada rolo tem 20 posicoes (total de combinacoes = 20^3 = 8000):
#   J (2), T (3), M (4), P (5), F (6)
_PESOS_ROLO = (
    ("J", 2),
    ("T", 3),
    ("M", 4),
    ("P", 5),
    ("F", 6),
)


def _construir_rolo(simbolos: dict[str, str]) -> tuple[str, ...]:
    rolo: list[str] = []
    for chave, qtd in _PESOS_ROLO:
        rolo.extend([simbolos[chave]] * qtd)
    return tuple(rolo)


class _SlotBase(JogoRNG):
    algoritmo_seed = "Mersenne Twister"
    _simbolos: dict[str, str]
    _pag_triplo: dict[str, Decimal]
    _pag_duplo: dict[str, Decimal]

    def __init__(self, gerador=None) -> None:
        super().__init__(gerador)
        self._rolo = _construir_rolo(self._simbolos)

    def palpites_validos(self) -> list[str]:
        return ["Girar", "Linha central"]

    def jogar(self, palpite: str, valor: Decimal) -> Resultado:
        r1 = self._rolo[self.rng.randint(0, 19)]
        r2 = self._rolo[self.rng.randint(0, 19)]
        r3 = self._rolo[self.rng.randint(0, 19)]
        rolos = (r1, r2, r3)

        if r1 == r2 == r3:
            mult = self._pag_triplo[r1]
            return Resultado(
                descricao=f"Triplo {r1} ({r1} | {r2} | {r3})",
                ganhou=True,
                multiplicador=mult,
                detalhes={"rolos": rolos, "tipo": "triplo"},
            )

        par = None
        if r1 == r2 or r1 == r3:
            par = r1
        elif r2 == r3:
            par = r2

        if par is not None:
            mult = self._pag_duplo[par]
            return Resultado(
                descricao=f"Par de {par} ({r1} | {r2} | {r3})",
                ganhou=True,
                multiplicador=mult,
                detalhes={"rolos": rolos, "tipo": "duplo"},
            )

        return Resultado(
            descricao=f"Sem combinacao ({r1} | {r2} | {r3})",
            ganhou=False,
            multiplicador=Decimal("0.00"),
            detalhes={"rolos": rolos, "tipo": "nenhum"},
        )


class SlotsSelvaDourada(_SlotBase):
    """Jogo 11: Slots Selva Dourada (Mersenne Twister, RTP 96.00%)."""

    id_jogo = 11
    nome = "Slots Selva Dourada"
    rtp_esperado = Decimal("96.00")

    _simbolos = {
        "J": "Onca",
        "T": "Tucano",
        "M": "Macaco",
        "P": "Papagaio",
        "F": "Folha",
    }
    # Soma exata dos retornos em 8000 combinacoes = 7680 => 7680 / 8000 = 0.9600 (96.00%)
    _pag_triplo = {
        "Onca": Decimal("20.00"),
        "Tucano": Decimal("15.00"),
        "Macaco": Decimal("8.00"),
        "Papagaio": Decimal("4.80"),
        "Folha": Decimal("3.00"),
    }
    _pag_duplo = {
        "Onca": Decimal("3.00"),
        "Tucano": Decimal("2.00"),
        "Macaco": Decimal("1.50"),
        "Papagaio": Decimal("1.00"),
        "Folha": Decimal("1.00"),
    }

    def descricao_regras(self) -> str:
        return "3 rolos com 5 simbolos da selva. Triplo Onca paga 20x (RTP 96.00%)."


class SlotsBichosDaSorte(_SlotBase):
    """Jogo 12: Slots Bichos da Sorte (Mersenne Twister, RTP 95.50%)."""

    id_jogo = 12
    nome = "Slots Bichos da Sorte"
    rtp_esperado = Decimal("95.50")

    _simbolos = {
        "J": "Tigre",
        "T": "Leao",
        "M": "Coelho",
        "P": "Sapo",
        "F": "Trevo",
    }
    # Soma exata dos retornos em 8000 combinacoes = 7640 => 7640 / 8000 = 0.9550 (95.50%)
    _pag_triplo = {
        "Tigre": Decimal("25.00"),
        "Leao": Decimal("15.00"),
        "Coelho": Decimal("8.00"),
        "Sapo": Decimal("4.16"),
        "Trevo": Decimal("3.00"),
    }
    _pag_duplo = {
        "Tigre": Decimal("3.00"),
        "Leao": Decimal("2.00"),
        "Coelho": Decimal("1.50"),
        "Sapo": Decimal("1.00"),
        "Trevo": Decimal("1.00"),
    }

    def descricao_regras(self) -> str:
        return "3 rolos com bichos da sorte. Triplo Tigre paga 25x (RTP 95.50%)."
