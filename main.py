"""Ponto de entrada do cassino virtual Jogo das Bichas."""

from __future__ import annotations

from db.conexao import close_pool
from ui.app import CassinoApp


def main() -> None:
    app = CassinoApp()
    try:
        app.mainloop()
    finally:
        close_pool()


if __name__ == "__main__":
    main()
