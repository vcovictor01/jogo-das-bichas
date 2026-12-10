"""Testes de integracao da camada db/ e services/ contra o PostgreSQL 17 local."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
import uuid

import pytest

from db.conexao import (
    RegraNegocioError,
    SaldoInsuficienteError,
    close_pool,
    obter_conexao,
)
from services.admin import AdminService
from services.apostas import ApostasService
from services.cadastro import CadastroService
from services.carteira import CarteiraService
from services.relatorios import RelatoriosService


def _cpf_unico() -> str:
    return str(int(uuid.uuid4().int % 89999999999) + 10000000000)


@pytest.fixture(scope="module", autouse=True)
def gerenciar_pool():
    yield
    close_pool()


def _limpar_jogador_teste(id_jogador: int) -> None:
    """Remove dados criados pelo teste para manter o banco limpo."""
    with obter_conexao() as conn:
        with conn.transaction():
            row = conn.execute(
                "SELECT id_carteira FROM public.carteira WHERE id = %s",
                (id_jogador,),
            ).fetchone()
            id_carteira = row["id_carteira"] if row else None

            rodadas = conn.execute(
                "SELECT DISTINCT id_rodada FROM public.aposta WHERE id = %s",
                (id_jogador,),
            ).fetchall()
            ids_rodada = [r["id_rodada"] for r in rodadas]

            conn.execute("DELETE FROM public.aposta WHERE id = %s", (id_jogador,))
            if ids_rodada:
                conn.execute(
                    """
                    DELETE FROM public.rodada
                    WHERE id_rodada = ANY(%s)
                      AND NOT EXISTS (
                          SELECT 1 FROM public.aposta a WHERE a.id_rodada = rodada.id_rodada
                      )
                    """,
                    (ids_rodada,),
                )
            if id_carteira is not None:
                conn.execute(
                    "DELETE FROM public.transacao WHERE id_carteira = %s OR id_carteira_destino = %s",
                    (id_carteira, id_carteira),
                )
            conn.execute("DELETE FROM public.jogador WHERE id = %s", (id_jogador,))


def test_autenticacao_e_bloqueio_remocao_jogador_com_historico():
    cadastro = CadastroService()

    perfil_email = cadastro.autenticar("ana.souza@email.com")
    assert perfil_email["id"] == 1
    assert isinstance(perfil_email["saldo_atual"], Decimal)

    perfil_cpf = cadastro.autenticar("11122233302")
    assert perfil_cpf["id"] == 2

    # Jogador 1 possui apostas/transacoes: remocao deve falhar com mensagem amigavel
    ok, msg = cadastro.remover_jogador(1)
    assert ok is False
    assert "inativar" in msg.lower()


def test_cadastro_maioridade_e_remocao_limpa():
    cadastro = CadastroService()
    cpf = _cpf_unico()
    email = f"teste_{cpf}@example.com"

    # Menor de 18 anos deve ser barrado
    menor = date.today() - timedelta(days=365 * 17)
    with pytest.raises(RegraNegocioError):
        cadastro.cadastrar_jogador(
            nome="Menor Teste",
            cpf=cpf,
            email=email,
            data_nascimento=menor,
            telefone="85999990000",
            cep="60115000",
            cidade="Fortaleza",
            rua="Rua Teste",
            bairro="Centro",
            numero="10",
            estado="CE",
        )

    # Maior de 18 anos cadastra e cria carteira com saldo 0.00
    adulto = date(1998, 5, 10)
    novo = cadastro.cadastrar_jogador(
        nome="Adulto Teste",
        cpf=cpf,
        email=email,
        data_nascimento=adulto,
        telefone="85999990000",
        cep="60115000",
        cidade="Fortaleza",
        rua="Rua Teste",
        bairro="Centro",
        numero="10",
        estado="CE",
    )
    try:
        assert novo["saldo_atual"] == Decimal("0.00")
        ok, _ = cadastro.remover_jogador(novo["id"])
        assert ok is True
    finally:
        _limpar_jogador_teste(novo["id"])


def test_carteira_deposito_saque_transferencia_e_extrato():
    cadastro = CadastroService()
    carteira = CarteiraService()

    cpf1 = _cpf_unico()
    cpf2 = _cpf_unico()
    j1 = cadastro.cadastrar_jogador(
        "Origem Teste", cpf1, f"o_{cpf1}@example.com", date(1995, 1, 1),
        None, "60115000", "Fortaleza", "Rua A", "Centro", "1", "CE",
    )
    j2 = cadastro.cadastrar_jogador(
        "Destino Teste", cpf2, f"d_{cpf2}@example.com", date(1996, 1, 1),
        None, "60115000", "Fortaleza", "Rua B", "Centro", "2", "CE",
    )
    try:
        saldo1 = carteira.depositar(j1["id"], "100.00")
        assert saldo1 == Decimal("100.00")

        saldo1 = carteira.sacar(j1["id"], Decimal("25.50"))
        assert saldo1 == Decimal("74.50")

        with pytest.raises(SaldoInsuficienteError):
            carteira.sacar(j1["id"], "999.00")

        saldo1 = carteira.transferir(j1["id"], f"d_{cpf2}@example.com", "30.00")
        assert saldo1 == Decimal("44.50")
        assert carteira.obter_saldo(j2["id"]) == Decimal("30.00")

        extrato = carteira.listar_extrato(j1["id"])
        assert len(extrato) == 3

        # Conquista 5 (Primeiro deposito) deve ter sido concedida por trigger
        conquistas = cadastro.listar_conquistas(j1["id"])
        desbloqueadas = {c["id_conquista"] for c in conquistas if c["desbloqueada"]}
        assert 5 in desbloqueadas
    finally:
        _limpar_jogador_teste(j1["id"])
        _limpar_jogador_teste(j2["id"])


def test_ciclo_aposta_rodada_relatorios_e_conquistas():
    cadastro = CadastroService()
    carteira = CarteiraService()
    apostas = ApostasService()
    relatorios = RelatoriosService()

    cpf = _cpf_unico()
    j = cadastro.cadastrar_jogador(
        "Apostador Teste", cpf, f"a_{cpf}@example.com", date(1994, 3, 20),
        None, "60115000", "Fortaleza", "Rua C", "Centro", "3", "CE",
    )
    try:
        carteira.depositar(j["id"], "100.00")

        # Jogo 19 = Cara ou Coroa (valor_min = 0.50, retorno = 1.98)
        jogo = apostas.buscar_jogo(19)
        assert jogo["modalidade"] == "RNG"

        id_rodada = apostas.abrir_rodada(19)

        # Abaixo do minimo deve falhar
        with pytest.raises(RegraNegocioError):
            apostas.registrar_aposta(j["id"], id_rodada, "Cara", "0.10", "1.98")

        id_aposta = apostas.registrar_aposta(j["id"], id_rodada, "Cara", "10.00", "1.98")
        assert carteira.obter_saldo(j["id"]) == Decimal("90.00")

        liquidadas = apostas.encerrar_rodada(
            id_rodada,
            "Cara",
            premios={id_aposta: Decimal("19.80")},
        )
        assert liquidadas == 1
        assert carteira.obter_saldo(j["id"]) == Decimal("109.80")

        resumo = relatorios.resumo_jogador(j["id"])
        assert resumo["total_partidas_jogadas"] == 1
        assert resumo["quantidade_vitorias"] == 1
        assert resumo["total_creditos_ganhos"] == Decimal("19.80")

        conquistas = cadastro.listar_conquistas(j["id"])
        desbloqueadas = {c["id_conquista"] for c in conquistas if c["desbloqueada"]}
        assert {1, 2, 5}.issubset(desbloqueadas)
    finally:
        _limpar_jogador_teste(j["id"])


def test_admin_catalogo_tags_e_bloqueio_jogo_com_rodada():
    admin = AdminService()
    apostas = ApostasService()

    # Jogo 1 possui rodadas registradas: remocao deve ser bloqueada
    ok, msg = admin.remover_jogo(1)
    assert ok is False
    assert "rodadas" in msg.lower()

    nome_temp = f"Jogo Temp {uuid.uuid4().hex[:8]}"
    id_novo = admin.criar_jogo_rng(
        nome=nome_temp,
        categoria="Teste",
        descricao="Jogo temporario de teste",
        retorno="2.00",
        valor_min_apostado="1.00",
        algoritmo_seed="ChaCha20",
        rtp="97.50",
    )
    try:
        admin.adicionar_tag(id_novo, "temporario")
        item = apostas.buscar_jogo(id_novo)
        assert "temporario" in item["tags"]
        assert admin.remover_tag(id_novo, "temporario") is True
    finally:
        ok_del, _ = admin.remover_jogo(id_novo)
        assert ok_del is True
