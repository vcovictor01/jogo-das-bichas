"""Jogo Ao Vivo 1: Roleta Ao Vivo Brasil."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from games.base import JogoAoVivo
from games.rng_games.roleta import RoletaVirtual, cor_numero


class RoletaAoVivo(JogoAoVivo):
    """Roleta europeia ao vivo com giro em ticks e liquidacao multiplayer."""

    id_jogo = 1
    nome = "Roleta Ao Vivo Brasil"
    total_ticks = 6

    def palpites_validos(self) -> list[str]:
        return [
            "Vermelho",
            "Preto",
            "Par",
            "Impar",
            "1-18",
            "19-36",
            "1a Duzia",
            "2a Duzia",
            "3a Duzia",
            "Numero 17",
        ]

    def descricao_regras(self) -> str:
        return "Roleta europeia ao vivo (0 a 36). Numero exato paga 36x, duzia 3x, demais opcoes 2x."

    def validar_palpite(self, palpite: str) -> str:
        RoletaVirtual._parse_palpite(palpite)
        return palpite.strip()

    def iniciar_estado(self) -> dict[str, Any]:
        return {
            "tick": 0,
            "numero_atual": self.rng.randint(0, 36),
            "numero_final": None,
        }

    def avancar_tick(self, estado: dict[str, Any]) -> dict[str, Any]:
        if estado.get("numero_final") is not None:
            num = estado["numero_final"]
            return {
                "tick": estado["tick"],
                "numero": num,
                "cor": cor_numero(num),
                "encerrada": True,
            }

        estado["tick"] += 1
        num = self.rng.randint(0, 36)
        estado["numero_atual"] = num
        encerrada = estado["tick"] >= self.total_ticks
        if encerrada:
            estado["numero_final"] = num
        return {
            "tick": estado["tick"],
            "numero": num,
            "cor": cor_numero(num),
            "encerrada": encerrada,
        }

    def encerrar_estado(self, estado: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        num = estado.get("numero_final")
        if num is None:
            num = self.rng.randint(0, 36)
            estado["numero_final"] = num
        cor = cor_numero(num)
        return (
            f"Numero {num} ({cor})",
            {"numero": num, "cor": cor},
        )

    def avaliar_aposta(
        self,
        palpite: str,
        valor: Decimal,
        odd: Decimal,
        resultado: str,
        metadados: dict[str, Any],
    ) -> Decimal:
        tipo, num_escolhido = RoletaVirtual._parse_palpite(palpite)
        sorteado = int(metadados["numero"])
        cor = str(metadados["cor"])

        mult = Decimal("0.00")
        if tipo == "numero" and sorteado == num_escolhido:
            mult = Decimal("36.00")
        elif tipo in {"vermelho", "preto"} and cor == tipo:
            mult = Decimal("2.00")
        elif tipo == "par" and sorteado != 0 and sorteado % 2 == 0:
            mult = Decimal("2.00")
        elif tipo == "impar" and sorteado % 2 == 1:
            mult = Decimal("2.00")
        elif tipo == "baixo" and 1 <= sorteado <= 18:
            mult = Decimal("2.00")
        elif tipo == "alto" and 19 <= sorteado <= 36:
            mult = Decimal("2.00")
        elif tipo == "duzia1" and 1 <= sorteado <= 12:
            mult = Decimal("3.00")
        elif tipo == "duzia2" and 13 <= sorteado <= 24:
            mult = Decimal("3.00")
        elif tipo == "duzia3" and 25 <= sorteado <= 36:
            mult = Decimal("3.00")

        if mult <= Decimal("0.00"):
            return Decimal("0.00")
        return (valor * mult).quantize(Decimal("0.01"))
