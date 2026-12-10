"""Utilitarios de validacao e conversao segura de valores monetarios."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from db.conexao import RegraNegocioError

CENTAVO = Decimal("0.01")


def para_decimal(valor: Decimal | int | str) -> Decimal:
    """Converte entrada de usuario/dominio em Decimal com 2 casas decimais."""
    if isinstance(valor, float):
        raise RegraNegocioError("Valores monetarios nao devem usar float.")
    if isinstance(valor, Decimal):
        dec = valor
    elif isinstance(valor, int):
        dec = Decimal(valor)
    elif isinstance(valor, str):
        texto = valor.strip().replace(",", ".")
        if not texto:
            raise RegraNegocioError("Informe um valor numerico.")
        try:
            dec = Decimal(texto)
        except InvalidOperation as exc:
            raise RegraNegocioError("Valor monetario invalido.") from exc
    else:
        raise RegraNegocioError("Tipo de valor monetario nao suportado.")

    return dec.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def somente_digitos(texto: str) -> str:
    """Remove caracteres nao numericos de CPF/CEP/telefone."""
    return "".join(ch for ch in (texto or "") if ch.isdigit())


def parse_data_nascimento(valor: date | str) -> date:
    """Aceita date, 'YYYY-MM-DD' ou 'DD/MM/YYYY'."""
    if isinstance(valor, date) and not isinstance(valor, datetime):
        return valor
    texto = str(valor).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto, fmt).date()
        except ValueError:
            continue
    raise RegraNegocioError("Data de nascimento invalida. Use DD/MM/AAAA ou AAAA-MM-DD.")
