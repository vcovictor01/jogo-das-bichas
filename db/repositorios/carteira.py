"""Repositorio de carteiras e movimentacoes financeiras."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from db.conexao import obter_conexao, transacao


def buscar_por_jogador(id_jogador: int) -> dict[str, Any] | None:
    """Retorna a carteira do jogador."""
    sql = """
        SELECT id_carteira, id AS id_jogador, saldo_atual, ultima_atualizacao
        FROM public.carteira
        WHERE id = %s
    """
    with obter_conexao() as conn:
        return conn.execute(sql, (id_jogador,)).fetchone()


def buscar_por_id(id_carteira: int) -> dict[str, Any] | None:
    """Retorna uma carteira pelo seu ID."""
    sql = """
        SELECT id_carteira, id AS id_jogador, saldo_atual, ultima_atualizacao
        FROM public.carteira
        WHERE id_carteira = %s
    """
    with obter_conexao() as conn:
        return conn.execute(sql, (id_carteira,)).fetchone()


def depositar(id_carteira: int, valor: Decimal) -> Decimal:
    """Executa sp_depositar de forma atomica e retorna o novo saldo."""
    sql = "SELECT public.sp_depositar(%s, %s) AS novo_saldo"
    with transacao() as (_, cur):
        row = cur.execute(sql, (id_carteira, valor)).fetchone()
        return Decimal(row["novo_saldo"])


def sacar(id_carteira: int, valor: Decimal) -> Decimal:
    """Executa sp_sacar de forma atomica e retorna o novo saldo."""
    sql = "SELECT public.sp_sacar(%s, %s) AS novo_saldo"
    with transacao() as (_, cur):
        row = cur.execute(sql, (id_carteira, valor)).fetchone()
        return Decimal(row["novo_saldo"])


def transferir(id_carteira_origem: int, id_carteira_destino: int, valor: Decimal) -> Decimal:
    """Executa sp_transferir de forma atomica e retorna o novo saldo da origem."""
    sql = "SELECT public.sp_transferir(%s, %s, %s) AS novo_saldo"
    with transacao() as (_, cur):
        row = cur.execute(sql, (id_carteira_origem, id_carteira_destino, valor)).fetchone()
        return Decimal(row["novo_saldo"])


def listar_extrato(id_carteira: int, limite: int = 100) -> list[dict[str, Any]]:
    """Lista o extrato da carteira a partir da view vw_extrato_carteira."""
    sql = """
        SELECT
            id_carteira, id_jogador, nome_jogador, data_hora,
            tipo, valor, status, id_carteira_destino, nome_destino
        FROM public.vw_extrato_carteira
        WHERE id_carteira = %s OR id_carteira_destino = %s
        ORDER BY data_hora DESC
        LIMIT %s
    """
    with obter_conexao() as conn:
        return conn.execute(sql, (id_carteira, id_carteira, limite)).fetchall()
