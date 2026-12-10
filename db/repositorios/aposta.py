"""Repositorio de rodadas e apostas."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from db.conexao import obter_conexao, transacao


def abrir_rodada(id_jogo: int) -> int:
    """Insere uma nova rodada aberta (data_hora_termino NULL) e retorna id_rodada."""
    sql = """
        INSERT INTO public.rodada (id_jogo, data_hora_inicio, data_hora_termino, resultado)
        VALUES (%s, clock_timestamp(), NULL, NULL)
        RETURNING id_rodada
    """
    with transacao() as (_, cur):
        row = cur.execute(sql, (id_jogo,)).fetchone()
        return int(row["id_rodada"])


def registrar_aposta(
    id_jogador: int,
    id_rodada: int,
    palpite: str,
    valor: Decimal,
    odd: Decimal | None = None,
) -> int:
    """Chama sp_registrar_aposta e retorna o id_aposta criado."""
    sql = "SELECT public.sp_registrar_aposta(%s, %s, %s, %s, %s) AS id_aposta"
    with transacao() as (_, cur):
        row = cur.execute(sql, (id_jogador, id_rodada, palpite, valor, odd)).fetchone()
        return int(row["id_aposta"])


def encerrar_rodada(
    id_rodada: int,
    resultado: str,
    premios: dict[int, Decimal] | None = None,
) -> int:
    """Chama sp_encerrar_rodada e retorna a quantidade de apostas liquidadas."""
    premios_json = (
        json.dumps({str(k): str(v) for k, v in premios.items()})
        if premios is not None
        else None
    )
    sql = "SELECT public.sp_encerrar_rodada(%s, %s, %s::jsonb) AS liquidadas"
    with transacao() as (_, cur):
        row = cur.execute(sql, (id_rodada, resultado, premios_json)).fetchone()
        return int(row["liquidadas"])


def listar_historico_jogador(id_jogador: int, limite: int = 100) -> list[dict[str, Any]]:
    """Retorna o historico de apostas do jogador via vw_historico_apostas."""
    sql = """
        SELECT
            id_aposta, id_jogador, nome_jogador, id_rodada, id_jogo,
            nome_jogo, categoria, palpite, valor_apostado, odd,
            premio, status, data_hora, resultado_rodada
        FROM public.vw_historico_apostas
        WHERE id_jogador = %s
        ORDER BY data_hora DESC, id_aposta DESC
        LIMIT %s
    """
    with obter_conexao() as conn:
        return conn.execute(sql, (id_jogador, limite)).fetchall()


def listar_rodadas_abertas(id_jogo: int | None = None) -> list[dict[str, Any]]:
    """Lista rodadas ao vivo em aberto via vw_rodadas_abertas."""
    if id_jogo is not None:
        sql = "SELECT * FROM public.vw_rodadas_abertas WHERE id_jogo = %s ORDER BY id_rodada DESC"
        params: tuple[Any, ...] = (id_jogo,)
    else:
        sql = "SELECT * FROM public.vw_rodadas_abertas ORDER BY id_rodada DESC"
        params = ()
    with obter_conexao() as conn:
        return conn.execute(sql, params).fetchall()


def buscar_rodada(id_rodada: int) -> dict[str, Any] | None:
    """Retorna os dados de uma rodada."""
    sql = "SELECT * FROM public.rodada WHERE id_rodada = %s"
    with obter_conexao() as conn:
        return conn.execute(sql, (id_rodada,)).fetchone()


def remover_rodada_se_vazia(id_rodada: int) -> None:
    """Remove rodada recem-aberta caso nenhuma aposta tenha sido registrada."""
    sql = """
        DELETE FROM public.rodada
        WHERE id_rodada = %s
          AND NOT EXISTS (SELECT 1 FROM public.aposta WHERE id_rodada = %s)
    """
    with transacao() as (_, cur):
        cur.execute(sql, (id_rodada, id_rodada))
