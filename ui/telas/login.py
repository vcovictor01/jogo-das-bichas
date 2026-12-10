"""Tela de login simplificado (e-mail ou CPF) e cadastro de novos jogadores."""

from __future__ import annotations

import customtkinter as ctk

from services.cadastro import CadastroService
from ui.tema import (
    COR_BORDA_SUAVE,
    COR_BRANCO,
    COR_CARTAO,
    COR_CARTAO_ALT,
    COR_FUNDO,
    COR_ROSA,
    COR_ROSA_HOVER,
    COR_SUBTEXTO,
    COR_TEXTO,
    COR_VERMELHO,
    COR_VERMELHO_HOVER,
    criar_botao_rosa,
    criar_botao_suave,
    criar_botao_vermelho,
    criar_card,
)


class TelaLogin(ctk.CTkFrame):
    """Tela inicial limpa para entrar ou criar conta (sem emojis)."""

    def __init__(self, master, cadastro_service: CadastroService, on_login) -> None:
        super().__init__(master, fg_color=COR_FUNDO)
        self.cadastro = cadastro_service
        self.on_login = on_login

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Titulo centralizado estilo gui.svg
        ctk.CTkLabel(
            self,
            text="Jogo das Bichas",
            font=ctk.CTkFont(size=30, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, pady=(28, 6))

        card = criar_card(self, corner_radius=0, fg_color=COR_CARTAO, width=520)
        card.grid(row=1, column=0, padx=24, pady=(8, 28))
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Acesso ao Cassino Virtual",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COR_SUBTEXTO,
        ).grid(row=0, column=0, padx=24, pady=(18, 8))

        self.tabs = ctk.CTkTabview(
            card,
            width=470,
            height=390,
            corner_radius=10,
            fg_color=COR_CARTAO_ALT,
            segmented_button_fg_color=COR_ROSA,
            segmented_button_selected_color=COR_VERMELHO,
            segmented_button_selected_hover_color=COR_VERMELHO_HOVER,
            segmented_button_unselected_color=COR_ROSA,
            segmented_button_unselected_hover_color=COR_ROSA_HOVER,
            text_color=COR_BRANCO,
        )
        self.tabs.grid(row=1, column=0, padx=22, pady=(0, 20), sticky="nsew")

        tab_entrar = self.tabs.add("Entrar")
        tab_cadastrar = self.tabs.add("Criar Conta")

        self._montar_entrar(tab_entrar)
        self._montar_cadastrar(tab_cadastrar)

    def _montar_entrar(self, parent) -> None:
        parent.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            parent,
            text="E-mail ou CPF",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(20, 6))

        self.entry_ident = ctk.CTkEntry(
            parent,
            placeholder_text="ex.: ana.souza@email.com ou 11122233301",
            height=40,
            corner_radius=18,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            text_color=COR_TEXTO,
        )
        self.entry_ident.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 12))
        self.entry_ident.bind("<Return>", lambda _e: self._entrar())

        self.lbl_erro_login = ctk.CTkLabel(
            parent,
            text="",
            text_color=COR_VERMELHO,
            font=ctk.CTkFont(size=12, weight="bold"),
            wraplength=410,
        )
        self.lbl_erro_login.grid(row=2, column=0, padx=20, pady=(0, 8))

        criar_botao_vermelho(
            parent,
            text="ENTRAR",
            command=self._entrar,
            height=42,
        ).grid(row=3, column=0, sticky="ew", padx=20, pady=(4, 18))

        ctk.CTkLabel(
            parent,
            text="Acesso rapido:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COR_SUBTEXTO,
        ).grid(row=4, column=0, sticky="w", padx=20, pady=(4, 8))

        chips = ctk.CTkFrame(parent, fg_color="transparent")
        chips.grid(row=5, column=0, sticky="ew", padx=20)
        chips.grid_columnconfigure((0, 1), weight=1)

        exemplos = [
            ("Ana Beatriz", "ana.souza@email.com"),
            ("Bruno Lima", "bruno.lima@email.com"),
            ("Eduarda", "eduarda.nog@email.com"),
            ("Felipe Costa", "felipe.costa@email.com"),
        ]
        for idx, (rotulo, email) in enumerate(exemplos):
            criar_botao_suave(
                chips,
                text=rotulo,
                command=lambda em=email: self._login_rapido(em),
                height=34,
            ).grid(row=idx // 2, column=idx % 2, padx=5, pady=5, sticky="ew")

    def _montar_cadastrar(self, parent) -> None:
        parent.grid_columnconfigure(0, weight=1)
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent", height=310)
        scroll.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        scroll.grid_columnconfigure((0, 1), weight=1)

        campos = [
            ("Nome completo", "nome", 0, 0, 2),
            ("CPF (11 digitos)", "cpf", 1, 0, 1),
            ("Nascimento (DD/MM/AAAA)", "nasc", 1, 1, 1),
            ("E-mail", "email", 2, 0, 1),
            ("Telefone", "telefone", 2, 1, 1),
            ("CEP (8 digitos)", "cep", 3, 0, 1),
            ("Estado (UF)", "estado", 3, 1, 1),
            ("Cidade", "cidade", 4, 0, 1),
            ("Bairro", "bairro", 4, 1, 1),
            ("Rua", "rua", 5, 0, 1),
            ("Numero", "numero", 5, 1, 1),
        ]

        self.campos_cad: dict[str, ctk.CTkEntry] = {}
        for placeholder, chave, r, c, span in campos:
            entry = ctk.CTkEntry(
                scroll,
                placeholder_text=placeholder,
                height=34,
                corner_radius=14,
                border_color=COR_BORDA_SUAVE,
                fg_color=COR_BRANCO,
                text_color=COR_TEXTO,
            )
            entry.grid(row=r, column=c, columnspan=span, sticky="ew", padx=5, pady=5)
            self.campos_cad[chave] = entry

        self.lbl_erro_cad = ctk.CTkLabel(
            scroll,
            text="",
            text_color=COR_VERMELHO,
            font=ctk.CTkFont(size=12, weight="bold"),
            wraplength=400,
        )
        self.lbl_erro_cad.grid(row=6, column=0, columnspan=2, padx=6, pady=4)

        criar_botao_rosa(
            scroll,
            text="CRIAR CONTA (+18)",
            command=self._cadastrar,
            height=40,
        ).grid(row=7, column=0, columnspan=2, sticky="ew", padx=6, pady=(6, 10))

    def _login_rapido(self, email: str) -> None:
        self.entry_ident.delete(0, "end")
        self.entry_ident.insert(0, email)
        self._entrar()

    def _entrar(self) -> None:
        self.lbl_erro_login.configure(text="")
        try:
            perfil = self.cadastro.autenticar(self.entry_ident.get())
            self.on_login(perfil)
        except Exception as exc:
            self.lbl_erro_login.configure(text=str(exc))

    def _cadastrar(self) -> None:
        self.lbl_erro_cad.configure(text="")
        try:
            perfil = self.cadastro.cadastrar_jogador(
                nome=self.campos_cad["nome"].get(),
                cpf=self.campos_cad["cpf"].get(),
                email=self.campos_cad["email"].get(),
                data_nascimento=self.campos_cad["nasc"].get(),
                telefone=self.campos_cad["telefone"].get(),
                cep=self.campos_cad["cep"].get(),
                cidade=self.campos_cad["cidade"].get(),
                rua=self.campos_cad["rua"].get(),
                bairro=self.campos_cad["bairro"].get(),
                numero=self.campos_cad["numero"].get(),
                estado=self.campos_cad["estado"].get(),
            )
            self.on_login(perfil)
        except Exception as exc:
            self.lbl_erro_cad.configure(text=str(exc))
