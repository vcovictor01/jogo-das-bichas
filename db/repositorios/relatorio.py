"""Repositorio de relatorios, ranking e desempenho de jogos."""

from __future__ import annotations

from typing import Any

from db.conexao import obter_conexao


def ranking_jogadores(limite: int = 50) -> list[dict[str, Any]]:
    """Retorna o ranking de jogadores via vw_ranking_jogadores."""
    sql = "SELECT * FROM public.vw_ranking_jogadores LIMIT %s"
    with obter_conexao() as conn:
        return conn.execute(sql, (limite,)).fetchall()


def desempenho_jogos() -> list[dict[str, Any]]:
    """Retorna o desempenho e comparativo de RTP via vw_desempenho_jogo."""
    sql = "SELECT * FROM public.vw_desempenho_jogo ORDER BY id_jogo"
    with obter_conexao() as conn:
        return conn.execute(sql).fetchall()


def resumo_jogador(id_jogador: int) -> dict[str, Any] | None:
    """Retorna o relatorio agregado de um jogador."""
    sql = "SELECT * FROM public.relatorio_jogador WHERE id = %s"
    with obter_conexao() as conn:
        return conn.execute(sql, (id_jogador,)).fetchone()


def movimentacao_jogadores() -> list[dict[str, Any]]:
    """Retorna a movimentacao financeira agregada via vw_movimentacao_jogador."""
    sql = "SELECT * FROM public.vw_movimentacao_jogador ORDER BY total_movimentado DESC"
    with obter_conexao() as conn:
        return conn.execute(sql).fetchall()
