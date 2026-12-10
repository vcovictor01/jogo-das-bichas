"""Servidor autoritativo TCP da mesa ao vivo (host unico)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import socket
import threading
import time
from typing import Any

from db.repositorios import aposta as aposta_repo
from db.repositorios import jogador as jogador_repo
from db.repositorios import jogo as jogo_repo
from games.live_games import obter_jogo_ao_vivo
from live.descoberta import AnunciadorUDP, ip_local_preferencial, porta_tcp_padrao, porta_udp_padrao
from live.protocolo import (
    MSG_BET,
    MSG_BET_ACK,
    MSG_BET_REJECT,
    MSG_ERROR,
    MSG_HELLO,
    MSG_JOIN,
    MSG_LEAVE,
    MSG_LOBBY,
    MSG_RESULT,
    MSG_ROUND_OPEN,
    MSG_TICK,
    codificar_mensagem,
    decodificar_linha,
    texto_estado,
)


@dataclass
class ParticipanteConectado:
    conn: socket.socket
    lock_envio: threading.Lock
    id_jogador: int | None = None
    nome: str | None = None
    na_mesa: bool = False


@dataclass
class ApostaMesa:
    id_aposta: int
    id_jogador: int
    nome_jogador: str
    palpite: str
    valor: Decimal
    odd: Decimal


class ServidorMesaAoVivo:
    """Host autoritativo TCP para uma mesa ao vivo com descoberta UDP opcional."""

    def __init__(
        self,
        id_jogo: int,
        host: str = "0.0.0.0",
        porta_tcp: int | None = None,
        porta_udp: int | None = None,
        anunciar_udp: bool = True,
        tempo_apostas_s: float = 10.0,
        intervalo_tick_s: float = 0.45,
        pausa_resultado_s: float = 2.0,
    ) -> None:
        info = jogo_repo.buscar_por_id(id_jogo)
        if not info or info.get("modalidade") != "AO_VIVO":
            raise ValueError(f"Jogo {id_jogo} nao encontrado ou nao e da modalidade AO_VIVO.")

        self.id_jogo = id_jogo
        self.info_jogo = info
        self.nome_jogo = str(info["nome"])
        self.idioma = str(info.get("idioma") or "Portugues")
        self.url_rotulo = str(info.get("url") or "")
        self.min_participantes = int(info["quantidade_min_participantes"])
        self.max_participantes = int(info["quantidade_max_participantes"])
        self.valor_min_apostado = Decimal(info["valor_min_apostado"])
        self.retorno_padrao = Decimal(info["retorno"])
        self.motor = obter_jogo_ao_vivo(id_jogo)

        self.host_bind = host
        self.porta_tcp = porta_tcp if porta_tcp is not None else porta_tcp_padrao()
        self.porta_udp = porta_udp if porta_udp is not None else porta_udp_padrao()
        self.anunciar_udp = anunciar_udp
        self.tempo_apostas_s = tempo_apostas_s
        self.intervalo_tick_s = intervalo_tick_s
        self.pausa_resultado_s = pausa_resultado_s

        self._lock = threading.RLock()
        self._parar = threading.Event()
        self._sock: socket.socket | None = None
        self._thread_accept: threading.Thread | None = None
        self._thread_ciclo: threading.Thread | None = None
        self._anunciador: AnunciadorUDP | None = None
        self._clientes: list[ParticipanteConectado] = []

        # Estado da rodada atual
        self._fase = "AGUARDANDO"
        self._id_rodada: int | None = None
        self._apostas_rodada: list[ApostaMesa] = []
        self._estado_jogo: dict[str, Any] = {}
        self._tempo_restante: float = 0.0
        self._host_anuncio = ip_local_preferencial() if host == "0.0.0.0" else host

    @property
    def endereco_publico(self) -> tuple[str, int]:
        return (self._host_anuncio, self.porta_tcp)

    def iniciar(self) -> int:
        """Abre socket TCP, inicia thread de ciclo da mesa e broadcast UDP."""
        if self._sock is not None:
            return self.porta_tcp

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((self.host_bind, self.porta_tcp))
        sock.listen(64)
        sock.settimeout(0.5)
        self.porta_tcp = int(sock.getsockname()[1])
        self._sock = sock
        self._parar.clear()

        self._thread_accept = threading.Thread(target=self._loop_accept, daemon=True)
        self._thread_accept.start()

        self._thread_ciclo = threading.Thread(target=self._loop_ciclo_rodada, daemon=True)
        self._thread_ciclo.start()

        if self.anunciar_udp:
            self._anunciador = AnunciadorUDP(
                provedor_anuncio=self.dados_anuncio,
                porta_udp=self.porta_udp,
            )
            self._anunciador.iniciar()

        return self.porta_tcp

    def parar(self) -> None:
        """Encerra servidor, broadcast UDP e conexoes ativas."""
        self._parar.set()
        if self._anunciador:
            self._anunciador.parar()
            self._anunciador = None

        with self._lock:
            if self._id_rodada is not None and not self._apostas_rodada:
                try:
                    aposta_repo.remover_rodada_se_vazia(self._id_rodada)
                except Exception:
                    pass
                self._id_rodada = None
            elif self._id_rodada is not None and self._apostas_rodada:
                try:
                    resultado, metadados = self.motor.encerrar_estado(self._estado_jogo)
                    premios = {
                        a.id_aposta: self.motor.avaliar_aposta(a.palpite, a.valor, a.odd, resultado, metadados)
                        for a in self._apostas_rodada
                    }
                    aposta_repo.encerrar_rodada(self._id_rodada, resultado, premios)
                except Exception:
                    pass
                self._id_rodada = None
                self._apostas_rodada.clear()

            clientes = list(self._clientes)
            self._clientes.clear()

        for cli in clientes:
            try:
                cli.conn.close()
            except OSError:
                pass

        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

        if self._thread_accept:
            self._thread_accept.join(timeout=1.5)
            self._thread_accept = None
        if self._thread_ciclo:
            self._thread_ciclo.join(timeout=1.5)
            self._thread_ciclo = None

    def dados_anuncio(self) -> dict[str, Any]:
        with self._lock:
            jogadores = self._contar_na_mesa()
            return {
                "id_jogo": self.id_jogo,
                "nome_jogo": self.nome_jogo,
                "idioma": self.idioma,
                "url_rotulo": self.url_rotulo,
                "host": self._host_anuncio,
                "tcp_port": self.porta_tcp,
                "jogadores": jogadores,
                "min_participantes": self.min_participantes,
                "max_participantes": self.max_participantes,
                "fase": self._fase,
                "valor_min": str(self.valor_min_apostado),
            }

    def _contar_na_mesa(self) -> int:
        return sum(1 for c in self._clientes if c.na_mesa)

    def _lista_participantes(self) -> list[dict[str, Any]]:
        return [
            {"id_jogador": c.id_jogador, "nome": c.nome}
            for c in self._clientes
            if c.na_mesa and c.id_jogador is not None
        ]

    def _enviar_para(self, cli: ParticipanteConectado, tipo: str, **dados: Any) -> None:
        raw = codificar_mensagem(tipo, **dados)
        with cli.lock_envio:
            try:
                cli.conn.sendall(raw)
            except OSError:
                pass

    def _broadcast(self, tipo: str, **dados: Any) -> None:
        with self._lock:
            alvos = list(self._clientes)
        for cli in alvos:
            self._enviar_para(cli, tipo, **dados)

    def _broadcast_lobby(self) -> None:
        with self._lock:
            payload = {
                "id_jogo": self.id_jogo,
                "nome_jogo": self.nome_jogo,
                "idioma": self.idioma,
                "url_rotulo": self.url_rotulo,
                "host": self._host_anuncio,
                "tcp_port": self.porta_tcp,
                "fase": self._fase,
                "fase_texto": texto_estado(self.idioma, self._fase.lower()),
                "participantes": self._lista_participantes(),
                "min_participantes": self.min_participantes,
                "max_participantes": self.max_participantes,
                "valor_min": str(self.valor_min_apostado),
                "retorno": str(self.retorno_padrao),
                "palpites": self.motor.palpites_validos(),
                "regras": self.motor.descricao_regras(),
                "id_rodada": self._id_rodada,
                "tempo_restante": round(max(0.0, self._tempo_restante), 1),
            }
        self._broadcast(MSG_LOBBY, **payload)

    def _loop_accept(self) -> None:
        while not self._parar.is_set() and self._sock is not None:
            try:
                conn, _addr = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break

            cli = ParticipanteConectado(conn=conn, lock_envio=threading.Lock())
            with self._lock:
                self._clientes.append(cli)
            t = threading.Thread(target=self._atender_cliente, args=(cli,), daemon=True)
            t.start()

    def _atender_cliente(self, cli: ParticipanteConectado) -> None:
        try:
            reader = cli.conn.makefile("r", encoding="utf-8", newline="\n")
            for linha in reader:
                if self._parar.is_set():
                    break
                if not linha.strip():
                    continue
                try:
                    msg = decodificar_linha(linha)
                except Exception as exc:
                    self._enviar_para(cli, MSG_ERROR, mensagem=f"Protocolo invalido: {exc}")
                    continue
                self._processar_mensagem(cli, msg)
        except OSError:
            pass
        finally:
            self._remover_cliente(cli)

    def _remover_cliente(self, cli: ParticipanteConectado) -> None:
        mudou_mesa = False
        with self._lock:
            if cli in self._clientes:
                mudou_mesa = cli.na_mesa
                self._clientes.remove(cli)
        try:
            cli.conn.close()
        except OSError:
            pass
        if mudou_mesa:
            self._broadcast_lobby()

    def _processar_mensagem(self, cli: ParticipanteConectado, msg: dict[str, Any]) -> None:
        tipo = msg.get("tipo")

        if tipo == MSG_HELLO:
            id_jog = msg.get("id_jogador")
            nome = str(msg.get("nome") or "").strip()
            if id_jog is not None:
                perfil = jogador_repo.buscar_por_id(int(id_jog))
                if not perfil:
                    self._enviar_para(cli, MSG_ERROR, mensagem="Jogador nao encontrado.")
                    return
                cli.id_jogador = int(perfil["id"])
                cli.nome = str(perfil["nome"])
            elif nome:
                cli.nome = nome
            self._broadcast_lobby()
            return

        if tipo == MSG_JOIN:
            id_jog = msg.get("id_jogador", cli.id_jogador)
            if id_jog is None:
                self._enviar_para(cli, MSG_ERROR, mensagem="Informe id_jogador para entrar na mesa.")
                return
            perfil = jogador_repo.buscar_por_id(int(id_jog))
            if not perfil:
                self._enviar_para(cli, MSG_ERROR, mensagem="Jogador nao encontrado.")
                return
            if perfil["status"] != "Ativo":
                self._enviar_para(
                    cli,
                    MSG_ERROR,
                    mensagem=f"Conta com status '{perfil['status']}' nao pode entrar na mesa.",
                )
                return

            with self._lock:
                ja_esta = cli.na_mesa
                if not ja_esta and self._contar_na_mesa() >= self.max_participantes:
                    self._enviar_para(cli, MSG_ERROR, mensagem="Mesa lotada (limite maximo atingido).")
                    return
                # Remove duplicidade do mesmo jogador em outra sessao da mesa
                duplicado = any(
                    c is not cli and c.na_mesa and c.id_jogador == int(perfil["id"])
                    for c in self._clientes
                )
                if duplicado:
                    self._enviar_para(cli, MSG_ERROR, mensagem="Jogador ja esta conectado nesta mesa.")
                    return

                cli.id_jogador = int(perfil["id"])
                cli.nome = str(perfil["nome"])
                cli.na_mesa = True

            try:
                jogador_repo.conceder_conquista(cli.id_jogador, 10)
            except Exception:
                pass
            self._broadcast_lobby()
            return

        if tipo == MSG_LEAVE:
            with self._lock:
                cli.na_mesa = False
            self._broadcast_lobby()
            return

        if tipo == MSG_BET:
            self._processar_bet(cli, msg)
            return

        self._enviar_para(cli, MSG_ERROR, mensagem=f"Tipo de mensagem desconhecido: {tipo}")

    def _processar_bet(self, cli: ParticipanteConectado, msg: dict[str, Any]) -> None:
        if not cli.na_mesa or cli.id_jogador is None:
            self._enviar_para(cli, MSG_BET_REJECT, motivo="Entre na mesa (JOIN) antes de apostar.")
            return

        palpite_raw = str(msg.get("palpite") or "").strip()
        valor_raw = msg.get("valor")
        try:
            valor_dec = Decimal(str(valor_raw).replace(",", ".")).quantize(Decimal("0.01"))
        except Exception:
            self._enviar_para(cli, MSG_BET_REJECT, motivo="Valor da aposta invalido.")
            return

        if valor_dec < self.valor_min_apostado:
            self._enviar_para(
                cli,
                MSG_BET_REJECT,
                motivo=f"Aposta minima para {self.nome_jogo} e {self.valor_min_apostado}.",
            )
            return

        try:
            palpite = self.motor.validar_palpite(palpite_raw)
        except Exception as exc:
            self._enviar_para(cli, MSG_BET_REJECT, motivo=str(exc))
            return

        with self._lock:
            if self._fase != "APOSTAS_ABERTAS" or self._id_rodada is None:
                self._enviar_para(
                    cli,
                    MSG_BET_REJECT,
                    motivo="As apostas nao estao abertas no momento.",
                )
                return
            id_rodada = self._id_rodada

        try:
            id_aposta = aposta_repo.registrar_aposta(
                id_jogador=cli.id_jogador,
                id_rodada=id_rodada,
                palpite=palpite,
                valor=valor_dec,
                odd=self.retorno_padrao,
            )
        except Exception as exc:
            self._enviar_para(cli, MSG_BET_REJECT, motivo=str(exc))
            return

        with self._lock:
            if self._id_rodada == id_rodada:
                self._apostas_rodada.append(
                    ApostaMesa(
                        id_aposta=id_aposta,
                        id_jogador=cli.id_jogador,
                        nome_jogador=cli.nome or f"Jogador {cli.id_jogador}",
                        palpite=palpite,
                        valor=valor_dec,
                        odd=self.retorno_padrao,
                    )
                )

        self._enviar_para(
            cli,
            MSG_BET_ACK,
            id_aposta=id_aposta,
            id_rodada=id_rodada,
            id_jogador=cli.id_jogador,
            palpite=palpite,
            valor=str(valor_dec),
        )

    def _loop_ciclo_rodada(self) -> None:
        while not self._parar.is_set():
            with self._lock:
                qtd = self._contar_na_mesa()
                if qtd < self.min_participantes:
                    if self._fase != "AGUARDANDO":
                        self._fase = "AGUARDANDO"
                        self._tempo_restante = 0.0
                    precisa_aguardar = True
                else:
                    precisa_aguardar = False

            if precisa_aguardar:
                self._broadcast_lobby()
                self._parar.wait(0.3)
                continue

            # Abrir rodada de apostas
            try:
                id_rodada = aposta_repo.abrir_rodada(self.id_jogo)
            except Exception:
                self._parar.wait(0.5)
                continue

            with self._lock:
                self._id_rodada = id_rodada
                self._apostas_rodada.clear()
                self._estado_jogo = self.motor.iniciar_estado()
                self._fase = "APOSTAS_ABERTAS"
                self._tempo_restante = self.tempo_apostas_s

            self._broadcast(
                MSG_ROUND_OPEN,
                id_jogo=self.id_jogo,
                nome_jogo=self.nome_jogo,
                id_rodada=id_rodada,
                tempo_apostas=self.tempo_apostas_s,
                palpites=self.motor.palpites_validos(),
                idioma=self.idioma,
                fase_texto=texto_estado(self.idioma, "apostas_abertas"),
            )

            # Contagem regressiva das apostas
            inicio_ap = time.monotonic()
            while not self._parar.is_set():
                decorrido = time.monotonic() - inicio_ap
                restante = self.tempo_apostas_s - decorrido
                if restante <= 0:
                    break
                with self._lock:
                    self._tempo_restante = restante
                self._broadcast_lobby()
                self._parar.wait(min(0.5, max(0.05, restante)))

            if self._parar.is_set():
                break

            # Fase EM_ANDAMENTO
            with self._lock:
                self._fase = "EM_ANDAMENTO"
                self._tempo_restante = 0.0
            self._broadcast_lobby()

            while not self._parar.is_set():
                with self._lock:
                    tick_info = self.motor.avancar_tick(self._estado_jogo)
                self._broadcast(
                    MSG_TICK,
                    id_jogo=self.id_jogo,
                    id_rodada=id_rodada,
                    **tick_info,
                )
                if tick_info.get("encerrada"):
                    break
                self._parar.wait(self.intervalo_tick_s)

            if self._parar.is_set():
                break

            # Encerramento e liquidacao no banco
            with self._lock:
                self._fase = "RESULTADO"
                resultado, metadados = self.motor.encerrar_estado(self._estado_jogo)
                apostas = list(self._apostas_rodada)

            premios_por_aposta: dict[int, Decimal] = {}
            resumo_premios: list[dict[str, Any]] = []
            for a in apostas:
                premio = self.motor.avaliar_aposta(a.palpite, a.valor, a.odd, resultado, metadados)
                premios_por_aposta[a.id_aposta] = premio
                resumo_premios.append(
                    {
                        "id_aposta": a.id_aposta,
                        "id_jogador": a.id_jogador,
                        "nome_jogador": a.nome_jogador,
                        "palpite": a.palpite,
                        "valor": str(a.valor),
                        "premio": str(premio),
                    }
                )

            try:
                if apostas:
                    aposta_repo.encerrar_rodada(id_rodada, resultado, premios=premios_por_aposta)
                else:
                    aposta_repo.remover_rodada_se_vazia(id_rodada)
            except Exception as exc:
                self._broadcast(MSG_ERROR, mensagem=f"Erro ao liquidar rodada: {exc}")

            with self._lock:
                self._id_rodada = None
                self._apostas_rodada.clear()

            self._broadcast(
                MSG_RESULT,
                id_jogo=self.id_jogo,
                id_rodada=id_rodada,
                resultado=resultado,
                metadados=metadados,
                premios=resumo_premios,
                fase_texto=texto_estado(self.idioma, "resultado"),
            )
            self._parar.wait(self.pausa_resultado_s)
