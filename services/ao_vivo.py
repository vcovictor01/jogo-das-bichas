"""Servico para hospedar, descobrir e conectar-se a mesas ao vivo (TCP/UDP)."""

from __future__ import annotations

from typing import Any

from db.repositorios import jogo as jogo_repo
from games.live_games import CATALOGO_AO_VIVO
from live.cliente import ClienteMesaAoVivo
from live.descoberta import descobrir_mesas
from live.servidor import ServidorMesaAoVivo


class AoVivoService:
    """Ponte entre a UI e o subsistema de rede live/ + jogos ao vivo."""

    def __init__(self) -> None:
        self._servidor_host: ServidorMesaAoVivo | None = None

    def jogos_suportados(self) -> set[int]:
        """IDs dos jogos ao vivo com motor multiplayer implementado."""
        return set(CATALOGO_AO_VIVO.keys())

    def listar_mesas_disponiveis(self) -> list[dict[str, Any]]:
        """Lista jogos da modalidade AO_VIVO presentes no catalogo."""
        catalogo = jogo_repo.listar_catalogo(modalidade="AO_VIVO")
        suportados = self.jogos_suportados()
        for item in catalogo:
            item["suportado"] = item["id_jogo"] in suportados
        return catalogo

    def host_ativo(self) -> dict[str, Any] | None:
        if self._servidor_host is None:
            return None
        return self._servidor_host.dados_anuncio()

    def iniciar_host(
        self,
        id_jogo: int,
        porta_tcp: int | None = None,
        tempo_apostas_s: float = 10.0,
    ) -> dict[str, Any]:
        """Inicia um servidor autoritativo TCP para o jogo ao vivo escolhido."""
        self.parar_host()
        srv = ServidorMesaAoVivo(
            id_jogo=id_jogo,
            porta_tcp=porta_tcp,
            tempo_apostas_s=tempo_apostas_s,
        )
        srv.iniciar()
        self._servidor_host = srv
        return srv.dados_anuncio()

    def parar_host(self) -> None:
        if self._servidor_host is not None:
            self._servidor_host.parar()
            self._servidor_host = None

    def descobrir_mesas_rede(self, timeout_s: float = 1.2) -> list[dict[str, Any]]:
        """Descobre mesas ativas na LAN via broadcast UDP."""
        mesas = descobrir_mesas(timeout_s=timeout_s)
        # Se estamos hospedando localmente e o broadcast demorou/filtramos, garante visibilidade local
        if self._servidor_host is not None:
            local = self._servidor_host.dados_anuncio()
            chave_local = (local["host"], local["tcp_port"])
            if not any((m["host"], int(m["tcp_port"])) == chave_local for m in mesas):
                mesas.insert(0, local)
        return mesas

    def conectar(
        self,
        host: str,
        porta: int,
        id_jogador: int,
        nome: str,
    ) -> ClienteMesaAoVivo:
        """Abre cliente TCP para uma mesa ao vivo."""
        cli = ClienteMesaAoVivo(host=host, porta=int(porta))
        cli.conectar(id_jogador=id_jogador, nome=nome)
        return cli
