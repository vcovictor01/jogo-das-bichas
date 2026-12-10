"""Testes unitarios dos jogos ao vivo, protocolo NDJSON, UDP discovery e servidor TCP."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import socket
import time
import uuid

import pytest

from db.conexao import close_pool, obter_conexao
from games.live_games import CATALOGO_AO_VIVO, obter_jogo_ao_vivo
from games.rng import MersenneTwisterRNG
from live.cliente import ClienteMesaAoVivo
from live.descoberta import AnunciadorUDP, descobrir_mesas
from live.protocolo import codificar_mensagem, decodificar_linha, texto_estado
from live.servidor import ServidorMesaAoVivo
from services.cadastro import CadastroService
from services.carteira import CarteiraService


def _cpf_unico() -> str:
    return str(int(uuid.uuid4().int % 89999999999) + 10000000000)


def _porta_livre_udp() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])
    finally:
        s.close()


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


def _esperar_evento(clientes: list[ClienteMesaAoVivo], tipo: str, timeout_s: float = 5.0) -> dict:
    """Consome eventos dos clientes ate encontrar uma mensagem do tipo desejado."""
    fim = time.monotonic() + timeout_s
    while time.monotonic() < fim:
        for cli in clientes:
            for ev in cli.drenar_eventos():
                if ev.get("tipo") == tipo:
                    return ev
        time.sleep(0.03)
    raise AssertionError(f"Timeout aguardando evento '{tipo}'.")


def test_motores_ao_vivo_corrida_roleta_bingo():
    assert set(CATALOGO_AO_VIVO.keys()) == {1, 5, 6}

    for id_jogo in (1, 5, 6):
        motor = obter_jogo_ao_vivo(id_jogo, gerador=MersenneTwisterRNG(seed=99))
        estado = motor.iniciar_estado()
        for _ in range(30):
            tick = motor.avancar_tick(estado)
            if tick.get("encerrada"):
                break
        resultado, meta = motor.encerrar_estado(estado)
        assert isinstance(resultado, str) and len(resultado) > 0

        palpite = motor.palpites_validos()[0]
        premio = motor.avaliar_aposta(palpite, Decimal("10.00"), Decimal("2.00"), resultado, meta)
        assert premio >= Decimal("0.00")

    # Teste especifico de pagamento exato na corrida
    corrida = obter_jogo_ao_vivo(6, gerador=MersenneTwisterRNG(seed=7))
    st = corrida.iniciar_estado()
    while not corrida.avancar_tick(st)["encerrada"]:
        pass
    res, meta = corrida.encerrar_estado(st)
    vencedor = meta["vencedor"]
    assert corrida.avaliar_aposta(vencedor, Decimal("10.00"), Decimal("8.00"), res, meta) == Decimal("80.00")
    outro = next(c for c in corrida.palpites_validos() if c != vencedor)
    assert corrida.avaliar_aposta(outro, Decimal("10.00"), Decimal("8.00"), res, meta) == Decimal("0.00")


def test_protocolo_json_por_linha_e_descoberta_udp():
    raw = codificar_mensagem("JOIN", id_jogador=1, nome="Ana")
    assert raw.endswith(b"\n")
    msg = decodificar_linha(raw)
    assert msg == {"tipo": "JOIN", "id_jogador": 1, "nome": "Ana"}
    assert texto_estado("Ingles", "apostas_abertas") == "Bets open"

    with pytest.raises(ValueError):
        decodificar_linha('{"sem_tipo": 1}\n')

    porta_udp = _porta_livre_udp()
    anunciador = AnunciadorUDP(
        provedor_anuncio=lambda: {
            "id_jogo": 6,
            "nome_jogo": "Corrida de Bichos",
            "host": "127.0.0.1",
            "tcp_port": 5555,
            "jogadores": 2,
            "max_participantes": 100,
        },
        porta_udp=porta_udp,
        intervalo_s=0.15,
        destinos=("127.0.0.1",),
    )
    anunciador.iniciar()
    try:
        encontradas = descobrir_mesas(porta_udp=porta_udp, timeout_s=0.7)
        assert any(m["nome_jogo"] == "Corrida de Bichos" and int(m["tcp_port"]) == 5555 for m in encontradas)
    finally:
        anunciador.parar()


def test_mesa_corrida_tcp_multiplayer_e_liquidacao():
    cadastro = CadastroService()
    carteira = CarteiraService()
    jogadores = []
    for idx in range(2):
        cpf = _cpf_unico()
        j = cadastro.cadastrar_jogador(
            f"Live Jogador {idx}", cpf, f"live_{idx}_{cpf}@example.com", date(1992, 4, 10),
            None, "60115000", "Fortaleza", "Rua Live", "Centro", "10", "CE",
        )
        carteira.depositar(j["id"], "100.00")
        jogadores.append(j)

    srv = ServidorMesaAoVivo(
        id_jogo=6,
        host="127.0.0.1",
        porta_tcp=0,
        anunciar_udp=False,
        tempo_apostas_s=0.8,
        intervalo_tick_s=0.05,
        pausa_resultado_s=0.2,
    )
    porta = srv.iniciar()
    c1 = ClienteMesaAoVivo("127.0.0.1", porta)
    c2 = ClienteMesaAoVivo("127.0.0.1", porta)

    try:
        c1.conectar(jogadores[0]["id"], jogadores[0]["nome"])
        c2.conectar(jogadores[1]["id"], jogadores[1]["nome"])
        c1.enviar_join(jogadores[0]["id"])
        c2.enviar_join(jogadores[1]["id"])

        _esperar_evento([c1, c2], "ROUND_OPEN", timeout_s=4.0)

        c1.enviar_bet("Cavalo", "10.00")
        c2.enviar_bet("Coelho", "10.00")
        ack1 = _esperar_evento([c1], "BET_ACK", timeout_s=3.0)
        ack2 = _esperar_evento([c2], "BET_ACK", timeout_s=3.0)
        assert ack1["palpite"] == "Cavalo"
        assert ack2["palpite"] == "Coelho"

        # Aposta invalida deve ser rejeitada pelo servidor autoritativo
        c1.enviar_bet("Dragao Inexistente", "10.00")
        rej = _esperar_evento([c1], "BET_REJECT", timeout_s=3.0)
        assert "invalido" in rej["motivo"].lower()

        _esperar_evento([c1], "TICK", timeout_s=4.0)
        res = _esperar_evento([c1], "RESULT", timeout_s=5.0)
        assert "Vencedor:" in res["resultado"]
        assert len(res["premios"]) == 2

        # Conquista 10 ("Participou de um jogo ao vivo") deve ter sido concedida no JOIN
        conq = cadastro.listar_conquistas(jogadores[0]["id"])
        assert any(c["id_conquista"] == 10 and c["desbloqueada"] for c in conq)
    finally:
        c1.desconectar()
        c2.desconectar()
        srv.parar()
        for j in jogadores:
            _limpar_jogador(j["id"])


def test_bingo_regra_minimo_cinco_participantes():
    cadastro = CadastroService()
    carteira = CarteiraService()
    jogadores = []
    for idx in range(5):
        cpf = _cpf_unico()
        j = cadastro.cadastrar_jogador(
            f"Bingo {idx}", cpf, f"bingo_{idx}_{cpf}@example.com", date(1990, 8, 12),
            None, "60115000", "Fortaleza", "Rua B", "Centro", "20", "CE",
        )
        carteira.depositar(j["id"], "50.00")
        jogadores.append(j)

    srv = ServidorMesaAoVivo(
        id_jogo=5,
        host="127.0.0.1",
        porta_tcp=0,
        anunciar_udp=False,
        tempo_apostas_s=0.6,
        intervalo_tick_s=0.04,
        pausa_resultado_s=0.2,
    )
    porta = srv.iniciar()
    clientes = [ClienteMesaAoVivo("127.0.0.1", porta) for _ in range(5)]

    try:
        # Apenas 2 jogadores: mesa deve ficar AGUARDANDO e rejeitar BET
        for idx in range(2):
            clientes[idx].conectar(jogadores[idx]["id"], jogadores[idx]["nome"])
            clientes[idx].enviar_join(jogadores[idx]["id"])
        lobby = _esperar_evento([clientes[0]], "LOBBY", timeout_s=3.0)
        assert lobby["fase"] == "AGUARDANDO"

        clientes[0].enviar_bet("Bola 7", "5.00")
        rej = _esperar_evento([clientes[0]], "BET_REJECT", timeout_s=3.0)
        assert "nao estao abertas" in rej["motivo"].lower()

        # Entram mais 3 jogadores (total 5 = minimo do Bingo): rodada abre
        for idx in range(2, 5):
            clientes[idx].conectar(jogadores[idx]["id"], jogadores[idx]["nome"])
            clientes[idx].enviar_join(jogadores[idx]["id"])

        _esperar_evento([clientes[0]], "ROUND_OPEN", timeout_s=4.0)
        clientes[0].enviar_bet("Bola 7", "5.00")
        ack = _esperar_evento([clientes[0]], "BET_ACK", timeout_s=3.0)
        assert ack["palpite"] == "Bola 7"

        res = _esperar_evento([clientes[0]], "RESULT", timeout_s=5.0)
        assert "Ouro" in res["resultado"]
    finally:
        for c in clientes:
            c.desconectar()
        srv.parar()
        for j in jogadores:
            _limpar_jogador(j["id"])
