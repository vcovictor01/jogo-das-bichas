"""Testes de integracao da ponte services -> games RNG e validacao da camada ui/."""

from __future__ import annotations

import ast
from datetime import date
from decimal import Decimal
from pathlib import Path
import uuid

import pytest

from db.conexao import close_pool, obter_conexao
from services.apostas import ApostasService
from services.cadastro import CadastroService
from services.carteira import CarteiraService
from ui.tema import (
    COR_FUNDO,
    COR_ROSA,
    COR_VERMELHO,
    criar_icone_hamburguer,
    formatar_moeda,
    gerar_fundo_aero,
)


def _cpf_unico() -> str:
    return str(int(uuid.uuid4().int % 89999999999) + 10000000000)


@pytest.fixture(scope="module", autouse=True)
def gerenciar_pool():
    yield
    close_pool()


def _limpar_jogador(id_jogador: int) -> None:
    with obter_conexao() as conn:
        with conn.transaction():
            row = conn.execute(
                "SELECT id_carteira FROM public.carteira WHERE id = %s",
                (id_jogador,),
            ).fetchone()
            id_carteira = row["id_carteira"] if row else None
            rodadas = [
                r["id_rodada"]
                for r in conn.execute(
                    "SELECT DISTINCT id_rodada FROM public.aposta WHERE id = %s",
                    (id_jogador,),
                ).fetchall()
            ]
            conn.execute("DELETE FROM public.aposta WHERE id = %s", (id_jogador,))
            if rodadas:
                conn.execute(
                    """
                    DELETE FROM public.rodada
                    WHERE id_rodada = ANY(%s)
                      AND NOT EXISTS (SELECT 1 FROM public.aposta a WHERE a.id_rodada = rodada.id_rodada)
                    """,
                    (rodadas,),
                )
            if id_carteira is not None:
                conn.execute(
                    "DELETE FROM public.transacao WHERE id_carteira = %s OR id_carteira_destino = %s",
                    (id_carteira, id_carteira),
                )
            conn.execute("DELETE FROM public.jogador WHERE id = %s", (id_jogador,))


def test_jogar_rng_e_sessoes_interativas_no_banco():
    cadastro = CadastroService()
    carteira = CarteiraService()
    apostas = ApostasService()

    cpf = _cpf_unico()
    j = cadastro.cadastrar_jogador(
        "Jogador UI Teste", cpf, f"ui_{cpf}@example.com", date(1993, 7, 15),
        None, "60115000", "Fortaleza", "Rua D", "Centro", "40", "CE",
    )
    try:
        carteira.depositar(j["id"], "200.00")

        res = apostas.jogar_rng(j["id"], 19, "Cara", "10.00")
        assert res["valor_apostado"] == Decimal("10.00")
        assert res["premio"] >= Decimal("0.00")

        # Blackjack interativo
        sess_bj = apostas.iniciar_blackjack(j["id"], "10.00")
        est_bj = apostas.parar_blackjack(sess_bj)
        assert est_bj["encerrada"] is True

        # Mines interativo (abre 1 casa segura)
        sess_m = apostas.iniciar_mines(j["id"], "10.00", qtd_minas=3)
        segura = next(c for c in range(1, 26) if c not in sess_m.partida.minas)
        ab = apostas.abrir_casa_mines(sess_m, segura)
        assert ab["segura"] is True
        saque = apostas.sacar_mines(sess_m)
        assert saque["premio"] > Decimal("10.00")
    finally:
        _limpar_jogador(j["id"])


def test_tema_vermelho_rosa_sem_emojis_e_arquitetura_dependencias():
    assert formatar_moeda(Decimal("1234.50")) == "R$ 1.234,50"
    assert COR_FUNDO == "#E1E1E1"
    assert COR_VERMELHO.startswith("#")
    assert COR_ROSA.startswith("#")
    img = gerar_fundo_aero(320, 200)
    assert img is not None
    icone_menu = criar_icone_hamburguer()
    assert icone_menu is not None

    # Garante regra arquitetural (ui/ nao importa db/ nem games/) e ausencia de emojis
    ui_dir = Path("ui")
    for arquivo in ui_dir.rglob("*.py"):
        conteudo = arquivo.read_text(encoding="utf-8")
        assert all(ord(ch) <= 127 for ch in conteudo), f"Caractere nao-ASCII/emoji em {arquivo}"
        tree = ast.parse(conteudo)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith(("db", "games")), f"Import proibido em {arquivo}: {node.module}"
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(("db", "games")), f"Import proibido em {arquivo}: {alias.name}"

    # Verifica sintaxe/importacao de todos os modulos de UI
    import main  # noqa: F401
    import ui.app  # noqa: F401
