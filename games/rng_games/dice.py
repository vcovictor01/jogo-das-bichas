"""Jogo 15: Dice Classico (ChaCha20, RTP 98.00%)."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
import re

from games.base import JogoRNG, Resultado


class DiceClassico(JogoRNG):
    id_jogo = 15
    nome = "Dice Classico"
    algoritmo_seed = "ChaCha20"
    rtp_esperado = Decimal("98.00")

    def palpites_validos(self) -> list[str]:
        return ["Abaixo de 50", "Acima de 51", "Abaixo de 25", "Acima de 90"]

    def descricao_regras(self) -> str:
        return (
            "Um dado de 1 a 100 e lancado. Escolha 'Abaixo de N' ou 'Acima de N'. "
            "Quanto menor a chance, maior o multiplicador (RTP 98.00%)."
        )

    @staticmethod
    def _parse_palpite(palpite: str) -> tuple[str, int, Decimal]:
        texto = (palpite or "").strip().lower()
        m = re.fullmatch(r"(abaixo|acima)\s*(?:de)?\s*(\d{1,2})", texto)
        if not m:
            raise ValueError("Palpite invalido: use 'Abaixo de N' ou 'Acima de N' (N entre 10 e 98).")
        direcao = m.group(1)
        alvo = int(m.group(2))
        if direcao == "abaixo":
            if not (11 <= alvo <= 99):
                raise ValueError("Para 'Abaixo de N', N deve estar entre 11 e 99.")
            chances = alvo - 1
        else:
            if not (2 <= alvo <= 90):
                raise ValueError("Para 'Acima de N', N deve estar entre 2 e 90.")
            chances = 100 - alvo
        mult = (Decimal("98.00") / Decimal(chances)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        mult = min(Decimal("10.00"), max(Decimal("1.01"), mult))
        return direcao, alvo, mult

    def jogar(self, palpite: str, valor: Decimal) -> Resultado:
        direcao, alvo, mult = self._parse_palpite(palpite)
        sorteado = self.rng.randint(1, 100)
        ganhou = sorteado < alvo if direcao == "abaixo" else sorteado > alvo
        return Resultado(
            descricao=f"Dado rolou {sorteado}",
            ganhou=ganhou,
            multiplicador=mult if ganhou else Decimal("0.00"),
            detalhes={"dado": sorteado, "direcao": direcao, "alvo": alvo},
        )
