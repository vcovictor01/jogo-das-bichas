"""Jogo Ao Vivo 6: Corrida de Bichos."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from games.base import JogoAoVivo

CORREDORES: tuple[str, ...] = (
    "Cavalo",
    "Coelho",
    "Tigre",
    "Aguia",
    "Leao",
    "Cobra",
    "Cervo",
    "Lobo",
)


class CorridaDeBichos(JogoAoVivo):
    """Corrida multiplayer onde todos os jogadores acompanham os mesmos bichos."""

    id_jogo = 6
    nome = "Corrida de Bichos"
    retorno = Decimal("8.00")

    def palpites_validos(self) -> list[str]:
        return list(CORREDORES)

    def descricao_regras(self) -> str:
        return "Escolha um dos 8 animais. Quem cruzar a linha de chegada (100m) primeiro paga 8.00x."

    def validar_palpite(self, palpite: str) -> str:
        alvo = (palpite or "").strip().lower()
        for c in CORREDORES:
            if c.lower() == alvo:
                return c
        raise ValueError(f"Animal invalido para corrida: '{palpite}'. Escolha entre: {', '.join(CORREDORES)}.")

    def iniciar_estado(self) -> dict[str, Any]:
        return {
            "posicoes": {b: 0 for b in CORREDORES},
            "tick": 0,
            "vencedor": None,
        }

    def avancar_tick(self, estado: dict[str, Any]) -> dict[str, Any]:
        if estado.get("vencedor") is not None:
            return {
                "tick": estado["tick"],
                "posicoes": dict(estado["posicoes"]),
                "encerrada": True,
                "vencedor": estado["vencedor"],
            }

        estado["tick"] += 1
        posicoes = estado["posicoes"]
        lideres: list[tuple[int, str]] = []

        for bicho in CORREDORES:
            passo = self.rng.randint(8, 22)
            bruto = posicoes[bicho] + passo
            posicoes[bicho] = min(100, bruto)
            if bruto >= 100:
                lideres.append((bruto, bicho))

        vencedor = None
        if lideres:
            maior = max(x[0] for x in lideres)
            empatados = [b for val, b in lideres if val == maior]
            vencedor = self.rng.choice(empatados)
            estado["vencedor"] = vencedor

        return {
            "tick": estado["tick"],
            "posicoes": dict(posicoes),
            "encerrada": vencedor is not None,
            "vencedor": vencedor,
        }

    def encerrar_estado(self, estado: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        vencedor = estado.get("vencedor")
        if not vencedor:
            posicoes = estado["posicoes"]
            maior = max(posicoes.values())
            empatados = [b for b, v in posicoes.items() if v == maior]
            vencedor = self.rng.choice(empatados)
            estado["vencedor"] = vencedor
        return (
            f"Vencedor: {vencedor}",
            {"vencedor": vencedor, "posicoes": dict(estado["posicoes"])},
        )

    def avaliar_aposta(
        self,
        palpite: str,
        valor: Decimal,
        odd: Decimal,
        resultado: str,
        metadados: dict[str, Any],
    ) -> Decimal:
        vencedor = str(metadados.get("vencedor", "")).strip().lower()
        if palpite.strip().lower() == vencedor:
            return (valor * self.retorno).quantize(Decimal("0.01"))
        return Decimal("0.00")
