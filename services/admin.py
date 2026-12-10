"""Servico administrativo para gestao de jogos, tags, conquistas e contas."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from db.conexao import DatabaseConfig, RegraNegocioError, ViolacaoChaveEstrangeiraError
from db.repositorios import jogador as jogador_repo
from db.repositorios import jogo as jogo_repo
from services.validacao import para_decimal


class AdminService:
    """Operacoes administrativas (disponiveis quando ADMIN_MODE=true)."""

    def verificar_permissao(self) -> None:
        if not DatabaseConfig.from_env().admin_mode:
            raise RegraNegocioError("Modo administrador desabilitado na configuracao (.env).")

    def listar_jogadores(self) -> list[dict[str, Any]]:
        self.verificar_permissao()
        return jogador_repo.listar_todos()

    def alterar_status_jogador(self, id_jogador: int, novo_status: str) -> None:
        self.verificar_permissao()
        if novo_status not in {"Ativo", "Inativo", "Suspenso", "Banido"}:
            raise RegraNegocioError("Status invalido.")
        jogador_repo.atualizar_status(id_jogador, novo_status)

    def remover_jogador(self, id_jogador: int) -> tuple[bool, str]:
        self.verificar_permissao()
        try:
            removidos = jogador_repo.remover(id_jogador)
            if removidos == 0:
                return False, "Jogador nao encontrado."
            return True, "Jogador removido com sucesso."
        except ViolacaoChaveEstrangeiraError:
            return (
                False,
                "Nao foi possivel excluir: jogador possui apostas ou transacoes. "
                "Altere o status para 'Inativo'.",
            )

    def remover_conquista_jogador(self, id_jogador: int, id_conquista: int) -> bool:
        self.verificar_permissao()
        return jogador_repo.remover_conquista(id_jogador, id_conquista) > 0

    def criar_jogo_rng(
        self,
        nome: str,
        categoria: str,
        descricao: str,
        retorno: Decimal | int | str,
        valor_min_apostado: Decimal | int | str,
        algoritmo_seed: str,
        rtp: Decimal | int | str,
    ) -> int:
        self.verificar_permissao()
        return jogo_repo.criar_jogo_rng(
            nome=nome.strip(),
            categoria=categoria.strip(),
            descricao=descricao.strip(),
            retorno=para_decimal(retorno),
            valor_min_apostado=para_decimal(valor_min_apostado),
            algoritmo_seed=algoritmo_seed.strip(),
            rtp=para_decimal(rtp),
        )

    def criar_jogo_ao_vivo(
        self,
        nome: str,
        categoria: str,
        descricao: str,
        retorno: Decimal | int | str,
        min_participantes: int,
        max_participantes: int,
        valor_min_apostado: Decimal | int | str,
        idioma: str,
        url: str,
    ) -> int:
        self.verificar_permissao()
        return jogo_repo.criar_jogo_ao_vivo(
            nome=nome.strip(),
            categoria=categoria.strip(),
            descricao=descricao.strip(),
            retorno=para_decimal(retorno),
            min_participantes=int(min_participantes),
            max_participantes=int(max_participantes),
            valor_min_apostado=para_decimal(valor_min_apostado),
            idioma=idioma.strip(),
            url=url.strip(),
        )

    def atualizar_jogo(
        self,
        id_jogo: int,
        nome: str,
        categoria: str,
        descricao: str,
        retorno: Decimal | int | str,
        valor_min_apostado: Decimal | int | str,
    ) -> None:
        self.verificar_permissao()
        jogo_repo.atualizar_jogo(
            id_jogo=id_jogo,
            nome=nome.strip(),
            categoria=categoria.strip(),
            descricao=descricao.strip(),
            retorno=para_decimal(retorno),
            valor_min_apostado=para_decimal(valor_min_apostado),
        )

    def remover_jogo(self, id_jogo: int) -> tuple[bool, str]:
        self.verificar_permissao()
        try:
            removidos = jogo_repo.remover_jogo(id_jogo)
            if removidos == 0:
                return False, "Jogo nao encontrado."
            return True, "Jogo removido com sucesso."
        except ViolacaoChaveEstrangeiraError:
            return False, "Nao foi possivel excluir: o jogo ja possui rodadas registradas."

    def adicionar_tag(self, id_jogo: int, tag: str) -> None:
        self.verificar_permissao()
        if not tag.strip():
            raise RegraNegocioError("Informe o nome da tag.")
        jogo_repo.adicionar_tag(id_jogo, tag)

    def remover_tag(self, id_jogo: int, tag: str) -> bool:
        self.verificar_permissao()
        return jogo_repo.remover_tag(id_jogo, tag) > 0
