"""Jogo 20: Jogo do Bicho Digital (Mersenne Twister, RTP 92.00%)."""

from __future__ import annotations

from decimal import Decimal
import re

from games.base import JogoRNG, Resultado

GRUPOS_BICHO: dict[int, str] = {
    1: "Avestruz",
    2: "Aguia",
    3: "Burro",
    4: "Borboleta",
    5: "Cachorro",
    6: "Cabra",
    7: "Carneiro",
    8: "Camelo",
    9: "Cobra",
    10: "Coelho",
    11: "Cavalo",
    12: "Elefante",
    13: "Galo",
    14: "Gato",
    15: "Jacare",
    16: "Leao",
    17: "Macaco",
    18: "Porco",
    19: "Pavao",
    20: "Peru",
    21: "Touro",
    22: "Tigre",
    23: "Urso",
    24: "Veado",
    25: "Vaca",
}


class JogoDoBichoDigital(JogoRNG):
    id_jogo = 20
    nome = "Jogo do Bicho Digital"
    algoritmo_seed = "Mersenne Twister"
    rtp_esperado = Decimal("92.00")

    def palpites_validos(self) -> list[str]:
        return [f"Grupo {num:02d} - {nome}" for num, nome in GRUPOS_BICHO.items()]

    def descricao_regras(self) -> str:
        return (
            "Escolha um dos 25 grupos de animais. "
            "Acertar o 1o premio (na cabeca) paga 18x; acertar o 2o premio paga 5x (RTP 92.00%)."
        )

    @staticmethod
    def _parse_grupo(palpite: str) -> int:
        texto = (palpite or "").strip()
        m = re.search(r"(\d{1,2})", texto)
        if m:
            grupo = int(m.group(1))
            if 1 <= grupo <= 25:
                return grupo
        low = texto.lower()
        for num, animal in GRUPOS_BICHO.items():
            if animal.lower() == low or animal.lower() in low:
                return num
        raise ValueError("Grupo invalido: escolha de 1 (Avestruz) a 25 (Vaca).")

    def jogar(self, palpite: str, valor: Decimal) -> Resultado:
        escolhido = self._parse_grupo(palpite)
        primeiro = self.rng.randint(1, 25)
        restantes = [g for g in range(1, 26) if g != primeiro]
        segundo = self.rng.choice(restantes)

        desc = (
            f"1o: Grupo {primeiro:02d} - {GRUPOS_BICHO[primeiro]} | "
            f"2o: Grupo {segundo:02d} - {GRUPOS_BICHO[segundo]}"
        )

        if escolhido == primeiro:
            return Resultado(
                descricao=desc,
                ganhou=True,
                multiplicador=Decimal("18.00"),
                detalhes={"primeiro": primeiro, "segundo": segundo, "premio_faixa": 1},
            )
        if escolhido == segundo:
            return Resultado(
                descricao=desc,
                ganhou=True,
                multiplicador=Decimal("5.00"),
                detalhes={"primeiro": primeiro, "segundo": segundo, "premio_faixa": 2},
            )
        return Resultado(
            descricao=desc,
            ganhou=False,
            multiplicador=Decimal("0.00"),
            detalhes={"primeiro": primeiro, "segundo": segundo, "premio_faixa": 0},
        )
