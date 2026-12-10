"""Servico de autenticacao simplificada, cadastro, perfil e conquistas."""

from __future__ import annotations

from datetime import date
from typing import Any

from db.conexao import DatabaseConfig, RegraNegocioError, ViolacaoChaveEstrangeiraError
from db.repositorios import jogador as jogador_repo
from services.validacao import parse_data_nascimento, somente_digitos


class CadastroService:
    """Gerencia autenticacao por e-mail/CPF, cadastro e perfil de jogadores."""

    def modo_admin_ativo(self) -> bool:
        """Indica se o modo administrador esta habilitado no ambiente."""
        return DatabaseConfig.from_env().admin_mode

    def autenticar(self, email_ou_cpf: str) -> dict[str, Any]:
        """Autentica jogador por e-mail ou CPF sem senha, conforme modelo do banco."""
        termo = (email_ou_cpf or "").strip()
        if not termo:
            raise RegraNegocioError("Informe um e-mail ou CPF para entrar.")

        perfil = jogador_repo.buscar_por_email_ou_cpf(termo)
        if not perfil:
            raise RegraNegocioError("Jogador nao encontrado com o e-mail ou CPF informado.")

        perfil["is_admin"] = self.modo_admin_ativo()
        return perfil

    def cadastrar_jogador(
        self,
        nome: str,
        cpf: str,
        email: str,
        data_nascimento: date | str,
        telefone: str | None,
        cep: str,
        cidade: str,
        rua: str,
        bairro: str,
        numero: str,
        estado: str,
    ) -> dict[str, Any]:
        """Cadastra novo jogador validando maioridade (>= 18), CPF e CEP."""
        cpf_limpo = somente_digitos(cpf)
        cep_limpo = somente_digitos(cep)
        tel_limpo = somente_digitos(telefone or "") or None
        nasc = parse_data_nascimento(data_nascimento)

        if len(cpf_limpo) != 11:
            raise RegraNegocioError("CPF deve conter exatamente 11 digitos.")
        if len(cep_limpo) != 8:
            raise RegraNegocioError("CEP deve conter exatamente 8 digitos.")
        if len((estado or "").strip()) != 2:
            raise RegraNegocioError("Estado (UF) deve conter 2 letras.")

        id_novo = jogador_repo.cadastrar(
            nome=nome.strip(),
            cpf=cpf_limpo,
            email=email.strip().lower(),
            data_nascimento=nasc,
            telefone=tel_limpo,
            cep=cep_limpo,
            cidade=cidade.strip(),
            rua=rua.strip(),
            bairro=bairro.strip(),
            numero=numero.strip(),
            estado=estado.strip().upper(),
        )
        perfil = jogador_repo.buscar_por_id(id_novo)
        if not perfil:
            raise RegraNegocioError("Falha ao carregar jogador recem-cadastrado.")
        perfil["is_admin"] = self.modo_admin_ativo()
        return perfil

    def buscar_perfil(self, id_jogador: int) -> dict[str, Any]:
        """Retorna perfil atualizado do jogador."""
        perfil = jogador_repo.buscar_por_id(id_jogador)
        if not perfil:
            raise RegraNegocioError(f"Jogador {id_jogador} nao encontrado.")
        perfil["is_admin"] = self.modo_admin_ativo()
        return perfil

    def listar_jogadores(self) -> list[dict[str, Any]]:
        """Lista todos os jogadores cadastrados."""
        return jogador_repo.listar_todos()

    def atualizar_status(self, id_jogador: int, status: str) -> None:
        """Atualiza status do jogador (Ativo, Inativo, Suspenso, Banido)."""
        if status not in {"Ativo", "Inativo", "Suspenso", "Banido"}:
            raise RegraNegocioError("Status de jogador invalido.")
        jogador_repo.atualizar_status(id_jogador, status)

    def inativar_conta(self, id_jogador: int) -> None:
        """Alternativa segura a exclusao quando ha historico vinculado."""
        jogador_repo.atualizar_status(id_jogador, "Inativo")

    def remover_jogador(self, id_jogador: int) -> tuple[bool, str]:
        """Tenta excluir o jogador; retorna mensagem amigavel se bloqueado por FK."""
        try:
            removidos = jogador_repo.remover(id_jogador)
            if removidos == 0:
                return False, "Jogador nao encontrado."
            return True, "Conta removida com sucesso."
        except ViolacaoChaveEstrangeiraError:
            return (
                False,
                "Este jogador possui apostas ou transacoes registradas e nao pode ser excluido. "
                "Voce pode inativar a conta como alternativa.",
            )

    def listar_conquistas(self, id_jogador: int) -> list[dict[str, Any]]:
        """Retorna todas as conquistas com status de desbloqueio do jogador."""
        return jogador_repo.listar_conquistas(id_jogador)

    def conceder_conquista_ao_vivo(self, id_jogador: int) -> None:
        """Concede a conquista 10 ('Participou de um jogo ao vivo')."""
        jogador_repo.conceder_conquista(id_jogador, 10)
