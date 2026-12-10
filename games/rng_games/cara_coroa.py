"""Jogo 19: Cara ou Coroa (ChaCha20, RTP 98.50%)."""

from __future__ import annotations

from decimal import Decimal

from games.base import JogoRNG, Resultado


class CaraOuCoroa(JogoRNG):
    id_jogo = 19
    nome = "Cara ou Coroa"
    algoritmo_seed = "ChaCha20"
    rtp_esperado = Decimal("98.50")

    MULTIPLICADOR = Decimal("1.98")
    # 985 / 1980 * 1.98 = 0.9850 (98.50% RTP exato)
    PROB_VITORIA = 985.0 / 1980.0
    PROB_OPOSTO = 985.0 / 1980.0

    def palpites_validos(self) -> list[str]:
        return ["Cara", "Coroa"]

    def descricao_regras(self) -> str:
        return (
            "Escolha Cara ou Coroa. A vitoria paga 1.98x "
            "(ha ~0.5% de chance da moeda cair de pe, ficando com a casa)."
        )

    def jogar(self, palpite: str, valor: Decimal) -> Resultado:
        escolha = (palpite or "").strip().capitalize()
        if escolha not in {"Cara", "Coroa"}:
            raise ValueError("Palpite invalido para Cara ou Coroa: escolha 'Cara' ou 'Coroa'.")

        oposto = "Coroa" if escolha == "Cara" else "Cara"
        u = self.rng.random_float()

        if u < self.PROB_VITORIA:
            return Resultado(
                descricao=escolha,
                ganhou=True,
                multiplicador=self.MULTIPLICADOR,
                detalhes={"face": escolha},
            )
        if u < self.PROB_VITORIA + self.PROB_OPOSTO:
            return Resultado(
                descricao=oposto,
                ganhou=False,
                multiplicador=Decimal("0.00"),
                detalhes={"face": oposto},
            )
        return Resultado(
            descricao="Moeda caiu de pe",
            ganhou=False,
            multiplicador=Decimal("0.00"),
            detalhes={"face": "Em pe"},
        )
