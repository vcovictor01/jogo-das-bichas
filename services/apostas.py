"""Servico de catalogo de jogos, rodadas e apostas."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from db.conexao import RegraNegocioError
from db.repositorios import aposta as aposta_repo
from db.repositorios import jogo as jogo_repo
from games.base import Resultado
from games.rng import criar_gerador
from games.rng_games import CATALOGO_RNG, obter_jogo_rng
from games.rng_games.blackjack import BlackjackVirtual, MaoBlackjack, valor_mao
from games.rng_games.mines import MinesTesouro, PartidaMines
from services.validacao import para_decimal


@dataclass
class SessaoMines:
    """Sessao ativa de Mines Tesouro vinculada a uma aposta pendente."""

    id_rodada: int
    id_aposta: int
    valor: Decimal
    jogo: MinesTesouro
    partida: PartidaMines


@dataclass
class SessaoBlackjack:
    """Sessao ativa de Blackjack Virtual vinculada a uma aposta pendente."""

    id_rodada: int
    id_aposta: int
    valor: Decimal
    jogo: BlackjackVirtual
    mao: MaoBlackjack


class ApostasService:
    """Orquestra consultas ao catalogo, abertura/fechamento de rodadas e apostas."""

    def listar_catalogo(
        self,
        modalidade: str | None = None,
        categoria: str | None = None,
        busca: str | None = None,
    ) -> list[dict[str, Any]]:
        """Lista jogos do catalogo com filtros opcionais."""
        return jogo_repo.listar_catalogo(modalidade=modalidade, categoria=categoria, busca=busca)

    def buscar_jogo(self, id_jogo: int) -> dict[str, Any]:
        """Retorna detalhes de um jogo pelo ID."""
        jogo = jogo_repo.buscar_por_id(id_jogo)
        if not jogo:
            raise RegraNegocioError(f"Jogo {id_jogo} nao encontrado.")
        return jogo

    def listar_categorias(self) -> list[str]:
        """Lista categorias distintas de jogos."""
        return jogo_repo.listar_categorias()

    def abrir_rodada(self, id_jogo: int) -> int:
        """Abre uma rodada para o jogo informado."""
        return aposta_repo.abrir_rodada(id_jogo)

    def registrar_aposta(
        self,
        id_jogador: int,
        id_rodada: int,
        palpite: str,
        valor: Decimal | int | str,
        odd: Decimal | int | str | None = None,
    ) -> int:
        """Registra aposta atomica via sp_registrar_aposta."""
        valor_dec = para_decimal(valor)
        odd_dec = para_decimal(odd) if odd is not None else None
        return aposta_repo.registrar_aposta(
            id_jogador=id_jogador,
            id_rodada=id_rodada,
            palpite=palpite,
            valor=valor_dec,
            odd=odd_dec,
        )

    def encerrar_rodada(
        self,
        id_rodada: int,
        resultado: str,
        premios: dict[int, Decimal] | None = None,
    ) -> int:
        """Encerra rodada e liquida apostas via sp_encerrar_rodada."""
        return aposta_repo.encerrar_rodada(
            id_rodada=id_rodada,
            resultado=resultado,
            premios=premios,
        )

    def listar_historico(self, id_jogador: int, limite: int = 100) -> list[dict[str, Any]]:
        """Lista historico de apostas do jogador."""
        return aposta_repo.listar_historico_jogador(id_jogador, limite=limite)

    def listar_rodadas_abertas(self, id_jogo: int | None = None) -> list[dict[str, Any]]:
        """Lista mesas/rodadas ao vivo abertas no banco."""
        return aposta_repo.listar_rodadas_abertas(id_jogo=id_jogo)

    def jogos_rng_suportados(self) -> set[int]:
        """Retorna os IDs dos jogos RNG implementados no motor."""
        return set(CATALOGO_RNG.keys())

    def obter_detalhes_rng(self, id_jogo: int) -> dict[str, Any]:
        """Retorna regras e palpites sugeridos para um jogo RNG."""
        info = self.buscar_jogo(id_jogo)
        motor = obter_jogo_rng(id_jogo, criar_gerador(info.get("algoritmo_seed") or "ChaCha20"))
        return {
            "id_jogo": id_jogo,
            "nome": info["nome"],
            "regras": motor.descricao_regras(),
            "palpites": motor.palpites_validos(),
            "algoritmo_seed": info.get("algoritmo_seed"),
            "rtp_teorico": info.get("rtp_teorico"),
            "valor_min_apostado": info.get("valor_min_apostado"),
        }

    def jogar_rng(
        self,
        id_jogador: int,
        id_jogo: int,
        palpite: str,
        valor: Decimal | int | str,
    ) -> dict[str, Any]:
        """Executa uma jogada RNG completa: abre rodada, debita aposta, sorteia e liquida."""
        info = self.buscar_jogo(id_jogo)
        if info.get("modalidade") != "RNG":
            raise RegraNegocioError("Este jogo e da modalidade Ao Vivo.")

        valor_dec = para_decimal(valor)
        gerador = criar_gerador(info.get("algoritmo_seed") or "ChaCha20")
        motor = obter_jogo_rng(id_jogo, gerador=gerador)

        # Valida palpite antes de abrir rodada no banco
        resultado: Resultado = motor.jogar(palpite, valor_dec)
        odd_registro = max(resultado.multiplicador, Decimal(info["retorno"]), Decimal("1.00"))

        id_rodada = aposta_repo.abrir_rodada(id_jogo)
        try:
            id_aposta = aposta_repo.registrar_aposta(
                id_jogador=id_jogador,
                id_rodada=id_rodada,
                palpite=palpite,
                valor=valor_dec,
                odd=odd_registro,
            )
        except Exception:
            aposta_repo.remover_rodada_se_vazia(id_rodada)
            raise

        premio = resultado.calcular_premio(valor_dec)
        aposta_repo.encerrar_rodada(
            id_rodada=id_rodada,
            resultado=resultado.descricao,
            premios={id_aposta: premio},
        )
        return {
            "id_rodada": id_rodada,
            "id_aposta": id_aposta,
            "valor_apostado": valor_dec,
            "premio": premio,
            "ganhou": resultado.ganhou,
            "multiplicador": resultado.multiplicador,
            "descricao": resultado.descricao,
            "detalhes": resultado.detalhes,
        }

    # --- Sessoes interativas (Mines Tesouro e Blackjack Virtual) ---

    def iniciar_mines(
        self,
        id_jogador: int,
        valor: Decimal | int | str,
        qtd_minas: int = 3,
    ) -> SessaoMines:
        info = self.buscar_jogo(14)
        valor_dec = para_decimal(valor)
        motor = MinesTesouro(gerador=criar_gerador(info.get("algoritmo_seed") or "HMAC-SHA256"))
        partida = motor.iniciar_partida(qtd_minas=qtd_minas)

        id_rodada = aposta_repo.abrir_rodada(14)
        try:
            id_aposta = aposta_repo.registrar_aposta(
                id_jogador=id_jogador,
                id_rodada=id_rodada,
                palpite=f"{qtd_minas} minas",
                valor=valor_dec,
                odd=Decimal(info["retorno"]),
            )
        except Exception:
            aposta_repo.remover_rodada_se_vazia(id_rodada)
            raise

        return SessaoMines(
            id_rodada=id_rodada,
            id_aposta=id_aposta,
            valor=valor_dec,
            jogo=motor,
            partida=partida,
        )

    def abrir_casa_mines(self, sessao: SessaoMines, casa: int) -> dict[str, Any]:
        segura, mult = sessao.jogo.abrir_casa(sessao.partida, casa)
        if not segura:
            aposta_repo.encerrar_rodada(
                sessao.id_rodada,
                f"Mina na casa {casa}",
                premios={sessao.id_aposta: Decimal("0.00")},
            )
            return {
                "segura": False,
                "encerrada": True,
                "multiplicador": Decimal("0.00"),
                "premio": Decimal("0.00"),
                "minas": sorted(sessao.partida.minas),
            }

        return {
            "segura": True,
            "encerrada": False,
            "multiplicador": mult,
            "premio_potencial": (sessao.valor * mult).quantize(Decimal("0.01")),
            "abertas": list(sessao.partida.abertas),
        }

    def sacar_mines(self, sessao: SessaoMines) -> dict[str, Any]:
        if sessao.partida.encerrada or not sessao.partida.abertas:
            raise RegraNegocioError("Abra pelo menos uma casa segura antes de sacar.")
        sessao.partida.encerrada = True
        mult = sessao.jogo.calcular_multiplicador(
            sessao.partida.qtd_minas, len(sessao.partida.abertas)
        )
        premio = (sessao.valor * mult).quantize(Decimal("0.01"))
        aposta_repo.encerrar_rodada(
            sessao.id_rodada,
            f"Saque Mines {mult:.2f}x ({len(sessao.partida.abertas)} casas)",
            premios={sessao.id_aposta: premio},
        )
        return {
            "multiplicador": mult,
            "premio": premio,
            "minas": sorted(sessao.partida.minas),
        }

    def iniciar_blackjack(self, id_jogador: int, valor: Decimal | int | str) -> SessaoBlackjack:
        info = self.buscar_jogo(18)
        valor_dec = para_decimal(valor)
        motor = BlackjackVirtual(gerador=criar_gerador(info.get("algoritmo_seed") or "Xoshiro256"))
        mao = motor.iniciar_mao()

        id_rodada = aposta_repo.abrir_rodada(18)
        try:
            id_aposta = aposta_repo.registrar_aposta(
                id_jogador=id_jogador,
                id_rodada=id_rodada,
                palpite="Mao Blackjack",
                valor=valor_dec,
                odd=Decimal("2.00"),
            )
        except Exception:
            aposta_repo.remover_rodada_se_vazia(id_rodada)
            raise

        return SessaoBlackjack(
            id_rodada=id_rodada,
            id_aposta=id_aposta,
            valor=valor_dec,
            jogo=motor,
            mao=mao,
        )

    def estado_blackjack(self, sessao: SessaoBlackjack) -> dict[str, Any]:
        pts_j, _ = valor_mao(sessao.mao.jogador)
        pts_b, _ = valor_mao(sessao.mao.banca if sessao.mao.encerrada else sessao.mao.banca[:1])
        return {
            "jogador": list(sessao.mao.jogador),
            "banca": list(sessao.mao.banca) if sessao.mao.encerrada else [sessao.mao.banca[0], "??"],
            "pontos_jogador": pts_j,
            "pontos_banca": pts_b,
            "encerrada": sessao.mao.encerrada,
        }

    def pedir_carta_blackjack(self, sessao: SessaoBlackjack) -> dict[str, Any]:
        sessao.jogo.pedir_carta(sessao.mao)
        if sessao.mao.encerrada:
            res = sessao.jogo.finalizar_mao(sessao.mao)
            premio = res.calcular_premio(sessao.valor)
            aposta_repo.encerrar_rodada(
                sessao.id_rodada,
                res.descricao,
                premios={sessao.id_aposta: premio},
            )
            estado = self.estado_blackjack(sessao)
            estado.update({"resultado": res.descricao, "premio": premio, "ganhou": res.ganhou})
            return estado
        return self.estado_blackjack(sessao)

    def parar_blackjack(self, sessao: SessaoBlackjack) -> dict[str, Any]:
        res = sessao.jogo.finalizar_mao(sessao.mao)
        premio = res.calcular_premio(sessao.valor)
        aposta_repo.encerrar_rodada(
            sessao.id_rodada,
            res.descricao,
            premios={sessao.id_aposta: premio},
        )
        estado = self.estado_blackjack(sessao)
        estado.update({"resultado": res.descricao, "premio": premio, "ganhou": res.ganhou})
        return estado
