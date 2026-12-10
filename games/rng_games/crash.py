"""Jogo 13: Crash Foguete (HMAC-SHA256, RTP 97.00%)."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
import re

from games.base import JogoRNG, Resultado


class CrashFoguete(JogoRNG):
    id_jogo = 13
    nome = "Crash Foguete"
    algoritmo_seed = "HMAC-SHA256"
    rtp_esperado = Decimal("97.00")

    MAX_MULT = Decimal("100.00")

    def palpites_validos(self) -> list[str]:
        return ["Saque em 1.50x", "Saque em 2.00x", "Saque em 3.00x", "Saque em 5.00x"]

    def descricao_regras(self) -> str:
        return (
            "Defina seu multiplicador alvo (1.01x a 100.00x). "
            "Se o foguete atingir ou ultrapassar seu alvo antes do crash, voce ganha (RTP 97.00%)."
        )

    @classmethod
    def _parse_alvo(cls, palpite: str) -> Decimal:
        m = re.search(r"(\d+(?:[.,]\d+)?)", palpite or "")
        if not m:
            raise ValueError("Informe um multiplicador alvo, ex: 'Saque em 2.00x'.")
        alvo = Decimal(m.group(1).replace(",", ".")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        if alvo < Decimal("1.01") or alvo > cls.MAX_MULT:
            raise ValueError("O multiplicador alvo deve estar entre 1.01x e 100.00x.")
        return alvo

    def sortear_ponto_crash(self) -> float:
        """Sorteia o ponto de crash continuo com P(crash >= T) = 0.97 / T."""
        u = self.rng.random_float()
        if u < 0.03:
            return 1.00
        return min(float(self.MAX_MULT), 0.97 / max(1e-12, 1.0 - u))

    def jogar(self, palpite: str, valor: Decimal) -> Resultado:
        alvo = self._parse_alvo(palpite)
        crash_exact = self.sortear_ponto_crash()
        crash_exibido = Decimal(str(round(crash_exact, 2))).quantize(Decimal("0.01"))

        ganhou = crash_exact >= float(alvo)
        return Resultado(
            descricao=f"Crash em {crash_exibido:.2f}x",
            ganhou=ganhou,
            multiplicador=alvo if ganhou else Decimal("0.00"),
            detalhes={"crash": float(crash_exibido), "alvo": float(alvo)},
        )
