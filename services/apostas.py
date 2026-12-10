"""Servico de catalogo de jogos, rodadas e apostas."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from db.conexao import RegraNegocioError
from db.repositorios import aposta as aposta_repo
from db.repositorios import jogo as jogo_repo
from services.validacao import para_decimal


class ApostasService:
    """Orquestra consultas ao catalogo, abertura/fechamento de rodadas e apostas."""

    def listar_catalogo(
        self,
        modalidade: str | None = None,
        categoria: str | None = None,
        busca: str | None = None,
    ) -> list[dict[str, Any]]:
        """Lista jogos do catalogo com filtros opcionais."""
        return jogo_repo.listar_catalogo(modalidade=modalidade, categoria=categoria, busca=busca)

    def buscar_jogo(self, id_jogo: int) -> dict[str, Any]:
        """Retorna detalhes de um jogo pelo ID."""
        jogo = jogo_repo.buscar_por_id(id_jogo)
        if not jogo:
            raise RegraNegocioError(f"Jogo {id_jogo} nao encontrado.")
        return jogo

    def listar_categorias(self) -> list[str]:
        """Lista categorias distintas de jogos."""
        return jogo_repo.listar_categorias()

    def abrir_rodada(self, id_jogo: int) -> int:
        """Abre uma rodada para o jogo informado."""
        return aposta_repo.abrir_rodada(id_jogo)

    def registrar_aposta(
        self,
        id_jogador: int,
        id_rodada: int,
        palpite: str,
        valor: Decimal | int | str,
        odd: Decimal | int | str | None = None,
    ) -> int:
        """Registra aposta atomica via sp_registrar_aposta."""
        valor_dec = para_decimal(valor)
        odd_dec = para_decimal(odd) if odd is not None else None
        return aposta_repo.registrar_aposta(
            id_jogador=id_jogador,
            id_rodada=id_rodada,
            palpite=palpite,
            valor=valor_dec,
            odd=odd_dec,
        )

    def encerrar_rodada(
        self,
        id_rodada: int,
        resultado: str,
        premios: dict[int, Decimal] | None = None,
    ) -> int:
        """Encerra rodada e liquida apostas via sp_encerrar_rodada."""
        return aposta_repo.encerrar_rodada(
            id_rodada=id_rodada,
            resultado=resultado,
            premios=premios,
        )

    def listar_historico(self, id_jogador: int, limite: int = 100) -> list[dict[str, Any]]:
        """Lista historico de apostas do jogador."""
        return aposta_repo.listar_historico_jogador(id_jogador, limite=limite)

    def listar_rodadas_abertas(self, id_jogo: int | None = None) -> list[dict[str, Any]]:
        """Lista mesas/rodadas ao vivo abertas no banco."""
        return aposta_repo.listar_rodadas_abertas(id_jogo=id_jogo)
