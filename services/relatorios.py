"""Servico de relatorios, ranking e desempenho dos jogos."""

from __future__ import annotations

from typing import Any

from db.repositorios import relatorio as relatorio_repo


class RelatoriosService:
    """Fornece visoes consolidadas para ranking, perfil e auditoria de RTP."""

    def ranking_jogadores(self, limite: int = 50) -> list[dict[str, Any]]:
        return relatorio_repo.ranking_jogadores(limite=limite)

    def desempenho_jogos(self) -> list[dict[str, Any]]:
        return relatorio_repo.desempenho_jogos()

    def resumo_jogador(self, id_jogador: int) -> dict[str, Any] | None:
        return relatorio_repo.resumo_jogador(id_jogador)

    def movimentacao_jogadores(self) -> list[dict[str, Any]]:
        return relatorio_repo.movimentacao_jogadores()
