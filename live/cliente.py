"""Cliente TCP assincrono com fila thread-safe para consumo pela interface grafica."""

from __future__ import annotations

from decimal import Decimal
import queue
import socket
import threading
from typing import Any

from live.protocolo import (
    MSG_BET,
    MSG_HELLO,
    MSG_JOIN,
    MSG_LEAVE,
    codificar_mensagem,
    decodificar_linha,
)


class ClienteMesaAoVivo:
    """Conecta-se a um ServidorMesaAoVivo via TCP e entrega eventos em queue.Queue."""

    def __init__(self, host: str, porta: int) -> None:
        self.host = host
        self.porta = int(porta)
        self.eventos: queue.Queue[dict[str, Any]] = queue.Queue()
        self._sock: socket.socket | None = None
        self._lock_envio = threading.Lock()
        self._parar = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def conectado(self) -> bool:
        return self._sock is not None and not self._parar.is_set()

    def conectar(self, id_jogador: int | None = None, nome: str | None = None, timeout_s: float = 3.0) -> None:
        """Abre conexao TCP com a mesa e inicia thread de leitura por linha."""
        if self._sock is not None:
            return
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout_s)
        sock.connect((self.host, self.porta))
        sock.settimeout(None)
        self._sock = sock
        self._parar.clear()

        self._thread = threading.Thread(target=self._loop_leitura, daemon=True)
        self._thread.start()

        if id_jogador is not None or nome:
            self.enviar_hello(id_jogador=id_jogador, nome=nome)

    def desconectar(self) -> None:
        self._parar.set()
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None

    def _enviar(self, tipo: str, **dados: Any) -> None:
        if self._sock is None:
            raise ConnectionError("Cliente nao conectado a uma mesa.")
        raw = codificar_mensagem(tipo, **dados)
        with self._lock_envio:
            self._sock.sendall(raw)

    def enviar_hello(self, id_jogador: int | None = None, nome: str | None = None) -> None:
        self._enviar(MSG_HELLO, id_jogador=id_jogador, nome=nome)

    def enviar_join(self, id_jogador: int) -> None:
        self._enviar(MSG_JOIN, id_jogador=id_jogador)

    def enviar_bet(self, palpite: str, valor: Decimal | str | float) -> None:
        self._enviar(MSG_BET, palpite=palpite, valor=str(valor))

    def enviar_leave(self) -> None:
        self._enviar(MSG_LEAVE)

    def drenar_eventos(self) -> list[dict[str, Any]]:
        """Retorna todos os eventos pendentes na fila sem bloquear."""
        itens: list[dict[str, Any]] = []
        while True:
            try:
                itens.append(self.eventos.get_nowait())
            except queue.Empty:
                break
        return itens

    def _loop_leitura(self) -> None:
        assert self._sock is not None
        try:
            reader = self._sock.makefile("r", encoding="utf-8", newline="\n")
            for linha in reader:
                if self._parar.is_set():
                    break
                if not linha.strip():
                    continue
                try:
                    msg = decodificar_linha(linha)
                    self.eventos.put(msg)
                except Exception:
                    continue
        except OSError:
            pass
        finally:
            if not self._parar.is_set():
                self.eventos.put({"tipo": "DISCONNECTED"})
