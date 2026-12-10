"""Tela de Mesas Ao Vivo (esqueleto inicial; TCP/UDP completo na Feature 5)."""

from __future__ import annotations

import customtkinter as ctk

from services.apostas import ApostasService
from ui.tema import COR_FUNDO, COR_ROSA, COR_SUBTEXTO, COR_TEXTO, COR_BRANCO, criar_card


class TelaMesaAoVivo(ctk.CTkFrame):
    """Lista mesas ao vivo disponiveis e conecta-se ao lobby na Feature 5."""

    def __init__(self, master, apostas_service: ApostasService, **_kwargs) -> None:
        super().__init__(master, fg_color=COR_FUNDO)
        self.apostas = apostas_service
        self.grid_columnconfigure(0, weight=1)

        card = criar_card(self, corner_radius=0)
        card.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Mesas Ao Vivo (Sockets TCP + UDP)",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, sticky="w", padx=22, pady=(18, 6))

        ctk.CTkLabel(
            card,
            text="EM BREVE",
            fg_color=COR_ROSA,
            text_color=COR_BRANCO,
            corner_radius=12,
            font=ctk.CTkFont(size=11, weight="bold"),
            padx=12,
            pady=4,
        ).grid(row=0, column=1, sticky="e", padx=22, pady=(18, 6))

        self.lbl_info = ctk.CTkLabel(
            card,
            text="O servidor autoritativo TCP, descoberta UDP e mesas de Corrida de Bichos, Roleta e Bingo serao integrados na proxima etapa.",
            font=ctk.CTkFont(size=13),
            text_color=COR_SUBTEXTO,
            wraplength=740,
            justify="left",
        )
        self.lbl_info.grid(row=1, column=0, columnspan=2, sticky="w", padx=22, pady=(0, 20))

    def atualizar(self, id_jogador: int, id_jogo: int | None = None) -> None:
        if id_jogo is not None:
            jogo = self.apostas.buscar_jogo(id_jogo)
            self.lbl_info.configure(
                text=f"Mesa selecionada: {jogo['nome']} ({jogo['idioma'] or 'Portugues'}).\n"
                "A comunicacao em tempo real via TCP/UDP sera ativada na Feature 5."
            )
