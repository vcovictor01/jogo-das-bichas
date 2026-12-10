"""Gerenciamento de pool de conexoes, transacoes e traducao de erros do PostgreSQL."""

from __future__ import annotations

import os
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator

import psycopg
from dotenv import load_dotenv
from psycopg import errors as pg_errors
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

load_dotenv()


class ErroBanco(Exception):
    """Erro generico da camada de banco de dados."""


class RegraNegocioError(ErroBanco):
    """Erro de regra de negocio disparado pelo banco ou validacao."""


class SaldoInsuficienteError(RegraNegocioError):
    """Saldo insuficiente na carteira para concluir a operacao."""


class ViolacaoChaveEstrangeiraError(ErroBanco):
    """Registro nao pode ser removido por possuir vinculos sem cascata."""


class RegistroDuplicadoError(ErroBanco):
    """Violacao de unicidade (CPF, e-mail, nome de jogo, etc.)."""


@dataclass(frozen=True)
class DatabaseConfig:
    """Parametros de conexao e configuracao carregados do ambiente."""

    host: str
    port: int
    dbname: str
    user: str
    password: str
    min_size: int = 1
    max_size: int = 10
    admin_mode: bool = False

    @classmethod
    def from_env(cls) -> DatabaseConfig:
        load_dotenv()
        return cls(
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=int(os.getenv("DB_PORT", "5432")),
            dbname=os.getenv("DB_NAME", "jogo_das_bichas"),
            user=os.getenv("DB_USER", "admdacasa"),
            password=os.getenv("DB_PASSWORD", "87654321"),
            min_size=int(os.getenv("DB_MIN_CONN", "1")),
            max_size=int(os.getenv("DB_MAX_CONN", "10")),
            admin_mode=os.getenv("ADMIN_MODE", "false").strip().lower() in {"1", "true", "sim", "yes"},
        )

    def conninfo(self) -> str:
        return (
            f"host={self.host} port={self.port} dbname={self.dbname} "
            f"user={self.user} password={self.password}"
        )


_pool: ConnectionPool | None = None


def get_pool(config: DatabaseConfig | None = None) -> ConnectionPool:
    """Retorna o pool singleton de conexoes psycopg_pool."""
    global _pool
    if _pool is None:
        cfg = config or DatabaseConfig.from_env()
        _pool = ConnectionPool(
            conninfo=cfg.conninfo(),
            min_size=cfg.min_size,
            max_size=cfg.max_size,
            kwargs={"row_factory": dict_row},
            open=True,
        )
    return _pool


def close_pool() -> None:
    """Fecha o pool de conexoes ativo, se existir."""
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


def traduzir_erro_pg(exc: Exception) -> ErroBanco:
    """Converte excecoes do psycopg em erros semanticos da aplicacao."""
    msg = str(exc).split("\n")[0].strip()

    if isinstance(exc, pg_errors.ForeignKeyViolation):
        return ViolacaoChaveEstrangeiraError(
            "Nao foi possivel excluir o registro porque existem movimentacoes ou apostas vinculadas."
        )
    if isinstance(exc, pg_errors.UniqueViolation):
        return RegistroDuplicadoError(f"Registro ja cadastrado: {msg}")
    if isinstance(exc, pg_errors.CheckViolation):
        if "carteira_saldo_atual_check" in msg or "saldo" in msg.lower():
            return SaldoInsuficienteError("Saldo insuficiente para realizar a operacao.")
        return RegraNegocioError(f"Dados invalidos pela restricao do banco: {msg}")
    if isinstance(exc, pg_errors.RaiseException):
        if "saldo insuficiente" in msg.lower():
            return SaldoInsuficienteError("Saldo insuficiente para realizar a operacao.")
        return RegraNegocioError(msg)
    if isinstance(exc, psycopg.Error):
        return ErroBanco(msg)
    return ErroBanco(str(exc))


@contextmanager
def obter_conexao() -> Iterator[psycopg.Connection]:
    """Empresta uma conexao do pool com traducao de erros."""
    pool = get_pool()
    with pool.connection() as conn:
        try:
            yield conn
        except psycopg.Error as exc:
            raise traduzir_erro_pg(exc) from exc


@contextmanager
def transacao() -> Iterator[tuple[psycopg.Connection, psycopg.Cursor]]:
    """Abre uma transacao atomica (commit automatico ou rollback em erro)."""
    pool = get_pool()
    with pool.connection() as conn:
        try:
            with conn.transaction():
                with conn.cursor() as cur:
                    yield conn, cur
        except psycopg.Error as exc:
            raise traduzir_erro_pg(exc) from exc
