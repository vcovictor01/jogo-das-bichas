"""Jogo 17: Roleta Virtual Europeia (Xoshiro256, RTP 97.30%)."""

from __future__ import annotations

from decimal import Decimal
import re

from games.base import JogoRNG, Resultado

NUMEROS_VERMELHOS = frozenset(
    {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
)


def cor_numero(n: int) -> str:
    if n == 0:
        return "verde"
    return "vermelho" if n in NUMEROS_VERMELHOS else "preto"


class RoletaVirtual(JogoRNG):
    id_jogo = 17
    nome = "Roleta Virtual"
    algoritmo_seed = "Xoshiro256"
    rtp_esperado = Decimal("97.30")

    def palpites_validos(self) -> list[str]:
        return [
            "Numero 17",
            "Vermelho",
            "Preto",
            "Par",
            "Impar",
            "1-18",
            "19-36",
            "1a Duzia",
            "2a Duzia",
            "3a Duzia",
        ]

    def descricao_regras(self) -> str:
        return (
            "Roleta europeia (0 a 36). Numero exato paga 36x; "
            "Duzia paga 3x; Vermelho/Preto/Par/Impar/1-18/19-36 pagam 2x (RTP 97.30%)."
        )

    @staticmethod
    def _parse_palpite(palpite: str) -> tuple[str, int | None]:
        texto = (palpite or "").strip()
        low = texto.lower()
        m = re.fullmatch(r"(?:n[uú]mero\s*)?(\d{1,2})", low)
        if m:
            num = int(m.group(1))
            if 0 <= num <= 36:
                return "numero", num
            raise ValueError("Numero da roleta deve estar entre 0 e 36.")

        mapa = {
            "vermelho": "vermelho",
            "preto": "preto",
            "par": "par",
            "impar": "impar",
            "ímpar": "impar",
            "1-18": "baixo",
            "19-36": "alto",
            "1a duzia": "duzia1",
            "1ª duzia": "duzia1",
            "2a duzia": "duzia2",
            "2ª duzia": "duzia2",
            "3a duzia": "duzia3",
            "3ª duzia": "duzia3",
        }
        if low in mapa:
            return mapa[low], None
        raise ValueError(f"Palpite invalido para Roleta Virtual: '{palpite}'.")

    def jogar(self, palpite: str, valor: Decimal) -> Resultado:
        tipo, num_escolhido = self._parse_palpite(palpite)
        sorteado = self.rng.randint(0, 36)
        cor = cor_numero(sorteado)
        desc = f"Numero {sorteado} ({cor})"

        ganhou = False
        mult = Decimal("0.00")

        if tipo == "numero":
            if sorteado == num_escolhido:
                ganhou = True
                mult = Decimal("36.00")
        elif tipo in {"vermelho", "preto"}:
            if cor == tipo:
                ganhou = True
                mult = Decimal("2.00")
        elif tipo == "par":
            if sorteado != 0 and sorteado % 2 == 0:
                ganhou = True
                mult = Decimal("2.00")
        elif tipo == "impar":
            if sorteado % 2 == 1:
                ganhou = True
                mult = Decimal("2.00")
        elif tipo == "baixo":
            if 1 <= sorteado <= 18:
                ganhou = True
                mult = Decimal("2.00")
        elif tipo == "alto":
            if 19 <= sorteado <= 36:
                ganhou = True
                mult = Decimal("2.00")
        elif tipo == "duzia1":
            if 1 <= sorteado <= 12:
                ganhou = True
                mult = Decimal("3.00")
        elif tipo == "duzia2":
            if 13 <= sorteado <= 24:
                ganhou = True
                mult = Decimal("3.00")
        elif tipo == "duzia3":
            if 25 <= sorteado <= 36:
                ganhou = True
                mult = Decimal("3.00")

        return Resultado(
            descricao=desc,
            ganhou=ganhou,
            multiplicador=mult,
            detalhes={"numero": sorteado, "cor": cor},
        )
