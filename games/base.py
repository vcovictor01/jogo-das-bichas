"""Classes base abstratas e estruturas de resultado para jogos RNG e Ao Vivo."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from games.rng import GeradorAleatorio, criar_gerador


@dataclass(frozen=True)
class Resultado:
    """Resultado padronizado de uma jogada RNG."""

    descricao: str
    ganhou: bool
    multiplicador: Decimal
    detalhes: dict[str, Any] = field(default_factory=dict)

    def calcular_premio(self, valor_apostado: Decimal) -> Decimal:
        """Retorna o premio bruto arredondado para 2 casas decimais."""
        if not self.ganhou or self.multiplicador <= Decimal("0.00"):
            return Decimal("0.00")
        return (valor_apostado * self.multiplicador).quantize(Decimal("0.01"))


class JogoRNG(ABC):
    """Classe abstrata para jogos de resultado instantaneo baseados em RNG."""

    id_jogo: int
    nome: str
    algoritmo_seed: str
    rtp_esperado: Decimal

    def __init__(self, gerador: GeradorAleatorio | None = None) -> None:
        self.rng: GeradorAleatorio = gerador or criar_gerador(self.algoritmo_seed)

    @abstractmethod
    def jogar(self, palpite: str, valor: Decimal) -> Resultado:
        """Executa uma jogada pura e retorna o Resultado sem efeitos colaterais."""

    @abstractmethod
    def palpites_validos(self) -> list[str]:
        """Lista exemplos/opcoes de palpites aceitos pelo jogo."""

    def descricao_regras(self) -> str:
        """Resumo das regras do jogo para exibicao na interface."""
        return self.nome


class JogoAoVivo(ABC):
    """Classe abstrata para jogos multiplayer sincronizados em mesa ao vivo."""

    id_jogo: int
    nome: str

    def __init__(self, gerador: GeradorAleatorio | None = None) -> None:
        self.rng: GeradorAleatorio = gerador or criar_gerador("ChaCha20")

    @abstractmethod
    def iniciar_estado(self) -> dict[str, Any]:
        """Cria o estado inicial da rodada ao vivo."""

    @abstractmethod
    def avancar_tick(self, estado: dict[str, Any]) -> dict[str, Any]:
        """Avanca um passo da simulacao da rodada e retorna atualizacao para broadcast."""

    @abstractmethod
    def encerrar_estado(self, estado: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Finaliza a rodada e retorna (descricao_resultado, metadados_vencedores)."""

    @abstractmethod
    def avaliar_aposta(
        self,
        palpite: str,
        valor: Decimal,
        odd: Decimal,
        resultado: str,
        metadados: dict[str, Any],
    ) -> Decimal:
        """Calcula o premio de uma aposta especifica ao fim da rodada."""
