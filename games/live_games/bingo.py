"""Jogo Ao Vivo 5: Bingo da Sorte (minimo de 5 participantes)."""

from __future__ import annotations

from decimal import Decimal
import re
from typing import Any

from games.base import JogoAoVivo


class BingoDaSorte(JogoAoVivo):
    """Bingo ao vivo com sorteio progressivo de 12 bolas entre 1 e 75."""

    id_jogo = 5
    nome = "Bingo da Sorte"
    total_bolas = 12

    def palpites_validos(self) -> list[str]:
        return ["Bola 7", "Bola 14", "Bola 21", "Bola 35", "Bola 50", "Bola 72"]

    def descricao_regras(self) -> str:
        return (
            "Sorteio de 12 bolas (1 a 75), minimo 5 participantes. "
            "Escolha uma bola: acertar entre as sorteadas paga 5x; acertar a Bola de Ouro (12a) paga 50x."
        )

    @staticmethod
    def _parse_bola(palpite: str) -> int:
        low = (palpite or "").strip().lower()
        m = re.fullmatch(r"(?:bola\s*)?(\d{1,2})", low)
        if not m:
            raise ValueError("Informe uma bola de 1 a 75 (ex.: 'Bola 21' ou '21').")
        num = int(m.group(1))
        if not 1 <= num <= 75:
            raise ValueError("Numero da bola deve estar entre 1 e 75.")
        return num

    def validar_palpite(self, palpite: str) -> str:
        num = self._parse_bola(palpite)
        return f"Bola {num}"

    def iniciar_estado(self) -> dict[str, Any]:
        globo = list(range(1, 76))
        for i in range(len(globo) - 1, 0, -1):
            j = self.rng.randint(0, i)
            globo[i], globo[j] = globo[j], globo[i]
        return {
            "globo": globo,
            "sorteadas": [],
            "tick": 0,
        }

    def avancar_tick(self, estado: dict[str, Any]) -> dict[str, Any]:
        sorteadas: list[int] = estado["sorteadas"]
        if len(sorteadas) >= self.total_bolas:
            return {
                "tick": estado["tick"],
                "bola_atual": sorteadas[-1],
                "sorteadas": list(sorteadas),
                "encerrada": True,
            }

        estado["tick"] += 1
        bola = estado["globo"].pop()
        sorteadas.append(bola)
        return {
            "tick": estado["tick"],
            "bola_atual": bola,
            "sorteadas": list(sorteadas),
            "encerrada": len(sorteadas) >= self.total_bolas,
        }

    def encerrar_estado(self, estado: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        while len(estado["sorteadas"]) < self.total_bolas:
            estado["sorteadas"].append(estado["globo"].pop())
        sorteadas = list(estado["sorteadas"])
        bola_ouro = sorteadas[-1]
        resumo = f"Ouro {bola_ouro} | {','.join(str(b) for b in sorteadas)}"
        return (
            resumo[:100],
            {"sorteadas": sorteadas, "bola_ouro": bola_ouro},
        )

    def avaliar_aposta(
        self,
        palpite: str,
        valor: Decimal,
        odd: Decimal,
        resultado: str,
        metadados: dict[str, Any],
    ) -> Decimal:
        num = self._parse_bola(palpite)
        bola_ouro = int(metadados["bola_ouro"])
        sorteadas = set(int(b) for b in metadados["sorteadas"])
        if num == bola_ouro:
            return (valor * Decimal("50.00")).quantize(Decimal("0.01"))
        if num in sorteadas:
            return (valor * Decimal("5.00")).quantize(Decimal("0.01"))
        return Decimal("0.00")
