"""Jogo 16: Plinko Bichas (ChaCha20, RTP 97.50%)."""

from __future__ import annotations

from decimal import Decimal

from games.base import JogoRNG, Resultado

# 8 fileiras binomiais (p=0.5): contagens [1, 8, 28, 56, 70, 56, 28, 8, 1] (soma=256)
# Soma ponderada = 249.6 => 249.6 / 256 = 0.9750 (97.50% RTP exato)
MULTIPLICADORES_PLINKO: tuple[Decimal, ...] = (
    Decimal("15.00"),
    Decimal("3.05"),
    Decimal("1.35"),
    Decimal("0.60"),
    Decimal("0.40"),
    Decimal("0.60"),
    Decimal("1.35"),
    Decimal("3.05"),
    Decimal("15.00"),
)


class PlinkoBichas(JogoRNG):
    id_jogo = 16
    nome = "Plinko Bichas"
    algoritmo_seed = "ChaCha20"
    rtp_esperado = Decimal("97.50")

    FILEIRAS = 8

    def palpites_validos(self) -> list[str]:
        return ["Soltar bolinha"]

    def descricao_regras(self) -> str:
        return (
            "A bolinha cai por 8 fileiras de pinos ate uma das 9 canaletas "
            "(multiplicadores de 0.40x a 15.00x nas pontas, RTP 97.50%)."
        )

    def jogar(self, palpite: str, valor: Decimal) -> Resultado:
        caminho: list[str] = []
        direita = 0
        for _ in range(self.FILEIRAS):
            if self.rng.random_float() < 0.5:
                direita += 1
                caminho.append("D")
            else:
                caminho.append("E")

        mult = MULTIPLICADORES_PLINKO[direita]
        return Resultado(
            descricao=f"Canaleta {direita + 1}/9 ({mult:.2f}x)",
            ganhou=mult > Decimal("0.00"),
            multiplicador=mult,
            detalhes={"canaleta": direita, "caminho": "".join(caminho)},
        )
