"""Descoberta automatica de mesas ao vivo na LAN via broadcast UDP."""

from __future__ import annotations

import json
import os
import socket
import threading
import time
from typing import Any, Callable


def porta_udp_padrao() -> int:
    return int(os.getenv("LIVE_UDP_PORT", "5051"))


def porta_tcp_padrao() -> int:
    return int(os.getenv("LIVE_TCP_PORT", "5050"))


def ip_local_preferencial() -> str:
    """Descobre o IP local preferencial da interface de rede (fallback 127.0.0.1)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


class AnunciadorUDP:
    """Emite periodicamente pacotes UDP anunciando uma mesa ativa na rede local."""

    def __init__(
        self,
        provedor_anuncio: Callable[[], dict[str, Any]],
        porta_udp: int | None = None,
        intervalo_s: float = 1.5,
        destinos: tuple[str, ...] = ("255.255.255.255", "127.0.0.1"),
    ) -> None:
        self.provedor_anuncio = provedor_anuncio
        self.porta_udp = porta_udp or porta_udp_padrao()
        self.intervalo_s = intervalo_s
        self.destinos = destinos
        self._parar = threading.Event()
        self._thread: threading.Thread | None = None

    def iniciar(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._parar.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def parar(self) -> None:
        self._parar.set()
        if self._thread:
            self._thread.join(timeout=1.0)
            self._thread = None

    def enviar_agora(self) -> None:
        dados = self.provedor_anuncio()
        dados["tipo"] = "ANNOUNCE_MESA"
        pacote = json.dumps(dados, ensure_ascii=True).encode("utf-8")
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            for dest in self.destinos:
                try:
                    sock.sendto(pacote, (dest, self.porta_udp))
                except OSError:
                    continue
        finally:
            sock.close()

    def _loop(self) -> None:
        while not self._parar.is_set():
            self.enviar_agora()
            self._parar.wait(self.intervalo_s)


def descobrir_mesas(porta_udp: int | None = None, timeout_s: float = 1.8) -> list[dict[str, Any]]:
    """Escuta anuncios UDP na porta configurada e retorna mesas unicas descobertas."""
    porta = porta_udp or porta_udp_padrao()
    mesas: dict[tuple[str, int], dict[str, Any]] = {}

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if hasattr(socket, "SO_REUSEPORT"):
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except OSError:
                pass
        sock.bind(("", porta))
        sock.settimeout(0.25)

        fim = time.monotonic() + timeout_s
        while time.monotonic() < fim:
            try:
                data, addr = sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                break

            try:
                msg = json.loads(data.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue

            if msg.get("tipo") != "ANNOUNCE_MESA":
                continue

            host = str(msg.get("host") or addr[0])
            tcp_port = int(msg.get("tcp_port") or 0)
            if tcp_port <= 0:
                continue
            msg["host"] = host
            mesas[(host, tcp_port)] = msg
    finally:
        sock.close()

    return list(mesas.values())
