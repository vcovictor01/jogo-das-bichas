"""Repositorio do catalogo de jogos, subtipos e tags."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from db.conexao import obter_conexao, transacao


def listar_catalogo(
    modalidade: str | None = None,
    categoria: str | None = None,
    busca: str | None = None,
) -> list[dict[str, Any]]:
    """Consulta vw_catalogo_jogos com filtros opcionais."""
    condicoes = ["1 = 1"]
    params: list[Any] = []

    if modalidade and modalidade != "TODOS":
        condicoes.append("modalidade = %s")
        params.append(modalidade)

    if categoria and categoria != "Todas":
        condicoes.append("categoria = %s")
        params.append(categoria)

    if busca and busca.strip():
        termo = f"%{busca.strip()}%"
        condicoes.append("(nome ILIKE %s OR descricao ILIKE %s OR tags_texto ILIKE %s)")
        params.extend([termo, termo, termo])

    sql = f"""
        SELECT
            id_jogo, nome, categoria, descricao, retorno,
            quantidade_min_participantes, quantidade_max_participantes,
            valor_min_apostado, modalidade, idioma, url,
            algoritmo_seed, rtp_teorico, tags, tags_texto
        FROM public.vw_catalogo_jogos
        WHERE {' AND '.join(condicoes)}
        ORDER BY id_jogo
    """
    with obter_conexao() as conn:
        return conn.execute(sql, params).fetchall()


def buscar_por_id(id_jogo: int) -> dict[str, Any] | None:
    """Retorna um jogo do catalogo pelo ID."""
    sql = "SELECT * FROM public.vw_catalogo_jogos WHERE id_jogo = %s"
    with obter_conexao() as conn:
        return conn.execute(sql, (id_jogo,)).fetchone()


def listar_categorias() -> list[str]:
    """Lista as categorias distintas de jogos."""
    sql = "SELECT DISTINCT categoria FROM public.jogo ORDER BY categoria"
    with obter_conexao() as conn:
        rows = conn.execute(sql).fetchall()
        return [r["categoria"] for r in rows]


def criar_jogo_rng(
    nome: str,
    categoria: str,
    descricao: str,
    retorno: Decimal,
    valor_min_apostado: Decimal,
    algoritmo_seed: str,
    rtp: Decimal,
) -> int:
    """Cria um novo jogo RNG e seu registro em relatorio_jogo."""
    with transacao() as (_, cur):
        row = cur.execute(
            """
            INSERT INTO public.jogo (
                nome, categoria, descricao, retorno,
                quantidade_min_participantes, quantidade_max_participantes, valor_min_apostado
            )
            VALUES (%s, %s, %s, %s, 1, 1, %s)
            RETURNING id_jogo
            """,
            (nome, categoria, descricao, retorno, valor_min_apostado),
        ).fetchone()
        id_jogo = int(row["id_jogo"])

        cur.execute(
            "INSERT INTO public.jogo_rng (id_jogo, algoritmo_seed, rtp) VALUES (%s, %s, %s)",
            (id_jogo, algoritmo_seed, rtp),
        )
        cur.execute(
            "INSERT INTO public.relatorio_jogo (id_jogo, taxa_retorno_rtp) VALUES (%s, %s)",
            (id_jogo, rtp),
        )
        return id_jogo


def criar_jogo_ao_vivo(
    nome: str,
    categoria: str,
    descricao: str,
    retorno: Decimal,
    min_participantes: int,
    max_participantes: int,
    valor_min_apostado: Decimal,
    idioma: str,
    url: str,
) -> int:
    """Cria um novo jogo ao vivo e seu registro em relatorio_jogo."""
    with transacao() as (_, cur):
        row = cur.execute(
            """
            INSERT INTO public.jogo (
                nome, categoria, descricao, retorno,
                quantidade_min_participantes, quantidade_max_participantes, valor_min_apostado
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id_jogo
            """,
            (nome, categoria, descricao, retorno, min_participantes, max_participantes, valor_min_apostado),
        ).fetchone()
        id_jogo = int(row["id_jogo"])

        cur.execute(
            "INSERT INTO public.jogo_ao_vivo (id_jogo, idioma, url) VALUES (%s, %s, %s)",
            (id_jogo, idioma, url),
        )
        cur.execute(
            "INSERT INTO public.relatorio_jogo (id_jogo) VALUES (%s)",
            (id_jogo,),
        )
        return id_jogo


def atualizar_jogo(
    id_jogo: int,
    nome: str,
    categoria: str,
    descricao: str,
    retorno: Decimal,
    valor_min_apostado: Decimal,
) -> None:
    """Atualiza atributos gerais de um jogo."""
    sql = """
        UPDATE public.jogo
        SET nome = %s,
            categoria = %s,
            descricao = %s,
            retorno = %s,
            valor_min_apostado = %s
        WHERE id_jogo = %s
    """
    with transacao() as (_, cur):
        cur.execute(sql, (nome, categoria, descricao, retorno, valor_min_apostado, id_jogo))


def remover_jogo(id_jogo: int) -> int:
    """Remove o jogo (cascateia subtipo, tags e relatorio; bloqueia se houver rodadas)."""
    sql = "DELETE FROM public.jogo WHERE id_jogo = %s"
    with transacao() as (_, cur):
        cur.execute(sql, (id_jogo,))
        return cur.rowcount


def adicionar_tag(id_jogo: int, tag: str) -> None:
    """Adiciona uma tag ao jogo."""
    sql = """
        INSERT INTO public.tags (tag, id_jogo)
        VALUES (%s, %s)
        ON CONFLICT (tag, id_jogo) DO NOTHING
    """
    with transacao() as (_, cur):
        cur.execute(sql, (tag.strip().lower(), id_jogo))


def remover_tag(id_jogo: int, tag: str) -> int:
    """Remove uma tag de um jogo."""
    sql = "DELETE FROM public.tags WHERE id_jogo = %s AND tag = %s"
    with transacao() as (_, cur):
        cur.execute(sql, (id_jogo, tag.strip().lower()))
        return cur.rowcount
