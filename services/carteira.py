"""Servico de carteira: consulta de saldo, deposito, saque, transferencia e extrato."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from db.conexao import RegraNegocioError
from db.repositorios import carteira as carteira_repo
from db.repositorios import jogador as jogador_repo
from services.validacao import para_decimal


class CarteiraService:
    """Operacoes financeiras atomicas sobre a carteira do jogador."""

    def obter_carteira(self, id_jogador: int) -> dict[str, Any]:
        """Retorna os dados da carteira tratando saldo_atual como fonte da verdade."""
        carteira = carteira_repo.buscar_por_jogador(id_jogador)
        if not carteira:
            raise RegraNegocioError(f"Carteira do jogador {id_jogador} nao encontrada.")
        return carteira

    def obter_saldo(self, id_jogador: int) -> Decimal:
        """Retorna o saldo_atual como Decimal."""
        return Decimal(self.obter_carteira(id_jogador)["saldo_atual"])

    def depositar(self, id_jogador: int, valor: Decimal | int | str) -> Decimal:
        """Realiza deposito ficticio atomico e retorna novo saldo."""
        valor_dec = para_decimal(valor)
        if valor_dec <= Decimal("0.00"):
            raise RegraNegocioError("Valor do deposito deve ser maior que zero.")
        carteira = self.obter_carteira(id_jogador)
        return carteira_repo.depositar(int(carteira["id_carteira"]), valor_dec)

    def sacar(self, id_jogador: int, valor: Decimal | int | str) -> Decimal:
        """Realiza saque atomico e retorna novo saldo."""
        valor_dec = para_decimal(valor)
        if valor_dec <= Decimal("0.00"):
            raise RegraNegocioError("Valor do saque deve ser maior que zero.")
        carteira = self.obter_carteira(id_jogador)
        return carteira_repo.sacar(int(carteira["id_carteira"]), valor_dec)

    def transferir(
        self,
        id_jogador_origem: int,
        identificador_destino: str | int,
        valor: Decimal | int | str,
    ) -> Decimal:
        """Transfere creditos para outra carteira por ID da carteira, e-mail ou CPF."""
        valor_dec = para_decimal(valor)
        if valor_dec <= Decimal("0.00"):
            raise RegraNegocioError("Valor da transferencia deve ser maior que zero.")

        origem = self.obter_carteira(id_jogador_origem)
        id_carteira_origem = int(origem["id_carteira"])

        destino_id_carteira = self._resolver_carteira_destino(identificador_destino)
        return carteira_repo.transferir(id_carteira_origem, destino_id_carteira, valor_dec)

    def _resolver_carteira_destino(self, identificador: str | int) -> int:
        if isinstance(identificador, int):
            cart = carteira_repo.buscar_por_id(identificador)
            if cart:
                return int(cart["id_carteira"])
            raise RegraNegocioError(f"Carteira destino {identificador} nao encontrada.")

        texto = str(identificador).strip()
        if not texto:
            raise RegraNegocioError("Informe o destino (e-mail, CPF ou ID da carteira).")

        if texto.isdigit() and len(texto) < 11:
            cart = carteira_repo.buscar_por_id(int(texto))
            if cart:
                return int(cart["id_carteira"])

        jogador_dest = jogador_repo.buscar_por_email_ou_cpf(texto)
        if not jogador_dest or not jogador_dest.get("id_carteira"):
            raise RegraNegocioError("Destinatario nao encontrado.")
        return int(jogador_dest["id_carteira"])

    def listar_extrato(self, id_jogador: int, limite: int = 100) -> list[dict[str, Any]]:
        """Retorna historico de transacoes da carteira."""
        carteira = self.obter_carteira(id_jogador)
        return carteira_repo.listar_extrato(int(carteira["id_carteira"]), limite=limite)
