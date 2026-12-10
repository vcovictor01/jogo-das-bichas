"""Tela da Carteira: saldo_atual, deposito, saque, transferencia e extrato."""

from __future__ import annotations

from tkinter import ttk
import customtkinter as ctk

from services.carteira import CarteiraService
from ui.tema import (
    COR_BORDA_SUAVE,
    COR_BRANCO,
    COR_CARTAO_ALT,
    COR_FUNDO,
    COR_ROSA,
    COR_ROSA_HOVER,
    COR_SUBTEXTO,
    COR_TEXTO,
    COR_VERMELHO,
    COR_VERMELHO_HOVER,
    configurar_estilo_treeview,
    criar_botao_rosa,
    criar_botao_suave,
    criar_botao_vermelho,
    criar_card,
    formatar_moeda,
)


class TelaCarteira(ctk.CTkFrame):
    """Gestao financeira da carteira do jogador (sem emojis)."""

    def __init__(self, master, carteira_service: CarteiraService, on_saldo_alterado) -> None:
        super().__init__(master, fg_color=COR_FUNDO)
        self.carteira = carteira_service
        self.on_saldo_alterado = on_saldo_alterado
        self._id_jogador: int | None = None

        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Topo esquerdo: saldo
        card_saldo = criar_card(self, corner_radius=0)
        card_saldo.grid(row=0, column=0, sticky="nsew", padx=(6, 8), pady=(4, 10))
        card_saldo.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card_saldo,
            text="Minha Carteira",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(16, 4))

        self.lbl_saldo = ctk.CTkLabel(
            card_saldo,
            text="R$ 0,00",
            font=ctk.CTkFont(size=32, weight="bold"),
            text_color=COR_VERMELHO,
        )
        self.lbl_saldo.grid(row=1, column=0, sticky="w", padx=20, pady=(0, 6))

        self.lbl_info = ctk.CTkLabel(
            card_saldo,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=COR_SUBTEXTO,
        )
        self.lbl_info.grid(row=2, column=0, sticky="w", padx=20, pady=(0, 16))

        # Topo direito: operacoes
        card_ops = criar_card(self, corner_radius=0)
        card_ops.grid(row=0, column=1, sticky="nsew", padx=(8, 6), pady=(4, 10))
        card_ops.grid_columnconfigure(0, weight=1)

        self.tabs = ctk.CTkTabview(
            card_ops,
            height=210,
            corner_radius=10,
            fg_color=COR_CARTAO_ALT,
            segmented_button_fg_color=COR_ROSA,
            segmented_button_selected_color=COR_VERMELHO,
            segmented_button_selected_hover_color=COR_VERMELHO_HOVER,
            segmented_button_unselected_color=COR_ROSA,
            segmented_button_unselected_hover_color=COR_ROSA_HOVER,
            text_color=COR_BRANCO,
        )
        self.tabs.grid(row=0, column=0, sticky="nsew", padx=14, pady=(10, 6))

        t_dep = self.tabs.add("Depositar")
        t_saq = self.tabs.add("Sacar")
        t_trf = self.tabs.add("Transferir")

        self.entry_dep = self._montar_form_valor(t_dep, "Valor do deposito (R$)", "Depositar", self._depositar, rosa=True)
        self.entry_saq = self._montar_form_valor(t_saq, "Valor do saque (R$)", "Sacar", self._sacar, rosa=False)
        self._montar_transferencia(t_trf)

        self.lbl_msg = ctk.CTkLabel(
            card_ops,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COR_TEXTO,
        )
        self.lbl_msg.grid(row=1, column=0, padx=14, pady=(0, 10))

        # Extrato com Treeview
        card_ext = criar_card(self, corner_radius=0)
        card_ext.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=6, pady=(0, 6))
        card_ext.grid_columnconfigure(0, weight=1)
        card_ext.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(card_ext, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 6))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Extrato de Movimentacoes",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, sticky="w")

        criar_botao_suave(header, text="Atualizar", command=self._recarregar, width=100, height=32).grid(
            row=0, column=1, sticky="e"
        )

        configurar_estilo_treeview()
        colunas = ("data", "tipo", "valor", "status", "destino")
        self.tree = ttk.Treeview(card_ext, columns=colunas, show="headings", style="Aero.Treeview")
        for cid, titulo, w in [
            ("data", "Data / Hora", 170),
            ("tipo", "Tipo", 120),
            ("valor", "Valor", 120),
            ("status", "Status", 110),
            ("destino", "Observacao / Destino", 260),
        ]:
            self.tree.heading(cid, text=titulo)
            self.tree.column(cid, width=w, anchor="w")

        self.tree.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 16))

    def _montar_form_valor(self, parent, label: str, texto_btn: str, cmd, rosa: bool) -> ctk.CTkEntry:
        parent.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(parent, text=label, text_color=COR_TEXTO, font=ctk.CTkFont(size=12, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(12, 4)
        )
        entry = ctk.CTkEntry(
            parent,
            placeholder_text="ex.: 50.00",
            height=36,
            corner_radius=18,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            text_color=COR_TEXTO,
        )
        entry.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 10))
        btn_fn = criar_botao_rosa if rosa else criar_botao_vermelho
        btn_fn(parent, text=texto_btn, command=cmd, height=38).grid(row=2, column=0, sticky="ew", padx=14)
        return entry

    def _montar_transferencia(self, parent) -> None:
        parent.grid_columnconfigure(0, weight=1)
        self.entry_dest = ctk.CTkEntry(
            parent,
            placeholder_text="E-mail, CPF ou ID da carteira destino",
            height=34,
            corner_radius=17,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            text_color=COR_TEXTO,
        )
        self.entry_dest.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 6))

        self.entry_trf_val = ctk.CTkEntry(
            parent,
            placeholder_text="Valor da transferencia (R$)",
            height=34,
            corner_radius=17,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            text_color=COR_TEXTO,
        )
        self.entry_trf_val.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 10))

        criar_botao_vermelho(parent, text="Enviar Transferencia", command=self._transferir, height=38).grid(
            row=2, column=0, sticky="ew", padx=14
        )

    def atualizar(self, id_jogador: int) -> None:
        self._id_jogador = id_jogador
        self._recarregar()

    def _recarregar(self) -> None:
        if self._id_jogador is None:
            return
        cart = self.carteira.obter_carteira(self._id_jogador)
        self.lbl_saldo.configure(text=formatar_moeda(cart["saldo_atual"]))
        self.lbl_info.configure(
            text=f"Carteira #{cart['id_carteira']}  |  Ultima atualizacao: {cart['ultima_atualizacao']:%d/%m/%Y %H:%M}"
        )

        for item in self.tree.get_children():
            self.tree.delete(item)

        for mov in self.carteira.listar_extrato(self._id_jogador):
            obs = "-"
            if mov["id_carteira_destino"]:
                if mov["id_jogador"] == self._id_jogador:
                    obs = f"Para {mov['nome_destino']} (carteira #{mov['id_carteira_destino']})"
                else:
                    obs = f"Recebida de {mov['nome_jogador']}"
            self.tree.insert(
                "",
                "end",
                values=(
                    f"{mov['data_hora']:%d/%m/%Y %H:%M:%S}",
                    mov["tipo"],
                    formatar_moeda(mov["valor"]),
                    mov["status"],
                    obs,
                ),
            )

    def _depositar(self) -> None:
        self._executar_op(lambda: self.carteira.depositar(self._id_jogador, self.entry_dep.get()), "Deposito realizado!")
        self.entry_dep.delete(0, "end")

    def _sacar(self) -> None:
        self._executar_op(lambda: self.carteira.sacar(self._id_jogador, self.entry_saq.get()), "Saque realizado!")
        self.entry_saq.delete(0, "end")

    def _transferir(self) -> None:
        self._executar_op(
            lambda: self.carteira.transferir(
                self._id_jogador, self.entry_dest.get(), self.entry_trf_val.get()
            ),
            "Transferencia concluida!",
        )
        self.entry_trf_val.delete(0, "end")

    def _executar_op(self, fn, msg_ok: str) -> None:
        if self._id_jogador is None:
            return
        try:
            fn()
            self.lbl_msg.configure(text=msg_ok, text_color=COR_ROSA)
            self._recarregar()
            self.on_saldo_alterado()
        except Exception as exc:
            self.lbl_msg.configure(text=str(exc), text_color=COR_VERMELHO)
