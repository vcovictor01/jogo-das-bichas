"""Repositorio de jogadores, enderecos e conquistas."""

from __future__ import annotations

from datetime import date
from typing import Any

from db.conexao import obter_conexao, transacao


def buscar_por_email_ou_cpf(identificador: str) -> dict[str, Any] | None:
    """Busca jogador por e-mail ou CPF (somente digitos) com saldo da carteira."""
    limpo = identificador.strip()
    digitos = "".join(ch for ch in limpo if ch.isdigit())
    sql = """
        SELECT
            j.id, j.nome, j.cpf, j.email, j.data_nascimento, j.data_cadastro,
            j.status, j.telefone,
            c.id_carteira, c.saldo_atual, c.ultima_atualizacao,
            e.cep, e.cidade, e.rua, e.bairro, e.numero, e.estado
        FROM public.jogador j
        LEFT JOIN public.carteira c ON c.id = j.id
        LEFT JOIN public.endereco e ON e.id = j.id
        WHERE LOWER(j.email) = LOWER(%s) OR (%s <> '' AND j.cpf = %s)
        LIMIT 1
    """
    with obter_conexao() as conn:
        return conn.execute(sql, (limpo, digitos, digitos)).fetchone()


def buscar_por_id(id_jogador: int) -> dict[str, Any] | None:
    """Retorna os dados completos de um jogador pelo ID."""
    sql = """
        SELECT
            j.id, j.nome, j.cpf, j.email, j.data_nascimento, j.data_cadastro,
            j.status, j.telefone,
            c.id_carteira, c.saldo_atual, c.ultima_atualizacao,
            e.cep, e.cidade, e.rua, e.bairro, e.numero, e.estado
        FROM public.jogador j
        LEFT JOIN public.carteira c ON c.id = j.id
        LEFT JOIN public.endereco e ON e.id = j.id
        WHERE j.id = %s
    """
    with obter_conexao() as conn:
        return conn.execute(sql, (id_jogador,)).fetchone()


def listar_todos() -> list[dict[str, Any]]:
    """Lista todos os jogadores com seus saldos."""
    sql = """
        SELECT
            j.id, j.nome, j.cpf, j.email, j.data_nascimento, j.data_cadastro,
            j.status, j.telefone,
            c.id_carteira, COALESCE(c.saldo_atual, 0.00) AS saldo_atual
        FROM public.jogador j
        LEFT JOIN public.carteira c ON c.id = j.id
        ORDER BY j.id
    """
    with obter_conexao() as conn:
        return conn.execute(sql).fetchall()


def cadastrar(
    nome: str,
    cpf: str,
    email: str,
    data_nascimento: date,
    telefone: str | None,
    cep: str,
    cidade: str,
    rua: str,
    bairro: str,
    numero: str,
    estado: str,
) -> int:
    """Chama sp_cadastrar_jogador e retorna o novo ID gerado."""
    sql = """
        SELECT public.sp_cadastrar_jogador(
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
        ) AS id_jogador
    """
    with transacao() as (_, cur):
        row = cur.execute(
            sql,
            (nome, cpf, email, data_nascimento, telefone, cep, cidade, rua, bairro, numero, estado),
        ).fetchone()
        return int(row["id_jogador"])


def atualizar_status(id_jogador: int, status: str) -> None:
    """Atualiza o status da conta (Ativo, Inativo, Suspenso, Banido)."""
    sql = "UPDATE public.jogador SET status = %s WHERE id = %s"
    with transacao() as (_, cur):
        cur.execute(sql, (status, id_jogador))


def remover(id_jogador: int) -> int:
    """Remove o jogador; pode disparar ViolacaoChaveEstrangeiraError se houver apostas/transacoes."""
    sql = "DELETE FROM public.jogador WHERE id = %s"
    with transacao() as (_, cur):
        cur.execute(sql, (id_jogador,))
        return cur.rowcount


def listar_conquistas(id_jogador: int) -> list[dict[str, Any]]:
    """Lista todas as conquistas do sistema indicando quais o jogador ja desbloqueou."""
    sql = """
        SELECT
            c.id_conquista,
            c.descricao,
            oc.data_hora AS obtida_em,
            (oc.id_conquista IS NOT NULL) AS desbloqueada
        FROM public.conquista c
        LEFT JOIN public.obtem_conquista oc
            ON oc.id_conquista = c.id_conquista AND oc.id = %s
        ORDER BY c.id_conquista
    """
    with obter_conexao() as conn:
        return conn.execute(sql, (id_jogador,)).fetchall()


def conceder_conquista(id_jogador: int, id_conquista: int) -> None:
    """Concede uma conquista ao jogador se ainda nao possuir."""
    sql = """
        INSERT INTO public.obtem_conquista (id, id_conquista, data_hora)
        VALUES (%s, %s, clock_timestamp())
        ON CONFLICT (id, id_conquista) DO NOTHING
    """
    with transacao() as (_, cur):
        cur.execute(sql, (id_jogador, id_conquista))


def remover_conquista(id_jogador: int, id_conquista: int) -> int:
    """Remove uma conquista obtida por um jogador."""
    sql = "DELETE FROM public.obtem_conquista WHERE id = %s AND id_conquista = %s"
    with transacao() as (_, cur):
        cur.execute(sql, (id_jogador, id_conquista))
        return cur.rowcount
