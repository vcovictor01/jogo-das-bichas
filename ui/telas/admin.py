"""Tela administrativa (visivel apenas com ADMIN_MODE=true)."""

from __future__ import annotations

from tkinter import messagebox, ttk
import customtkinter as ctk

from services.admin import AdminService
from services.apostas import ApostasService
from services.cadastro import CadastroService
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


class TelaAdmin(ctk.CTkFrame):
    """Painel de gestao de jogadores, jogos, tags e conquistas."""

    def __init__(
        self,
        master,
        admin_service: AdminService,
        apostas_service: ApostasService,
        cadastro_service: CadastroService,
    ) -> None:
        super().__init__(master, fg_color=COR_FUNDO)
        self.admin = admin_service
        self.apostas = apostas_service
        self.cadastro = cadastro_service

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        card = criar_card(self, corner_radius=0)
        card.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)

        topo = ctk.CTkFrame(card, fg_color="transparent")
        topo.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 4))
        topo.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            topo,
            text="Administracao da Casa",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, sticky="w")

        self.lbl_feedback = ctk.CTkLabel(
            topo,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COR_SUBTEXTO,
        )
        self.lbl_feedback.grid(row=0, column=1, sticky="e")

        self.tabs = ctk.CTkTabview(
            card,
            corner_radius=10,
            fg_color=COR_CARTAO_ALT,
            segmented_button_fg_color=COR_ROSA,
            segmented_button_selected_color=COR_VERMELHO,
            segmented_button_selected_hover_color=COR_VERMELHO_HOVER,
            segmented_button_unselected_color=COR_ROSA,
            segmented_button_unselected_hover_color=COR_ROSA_HOVER,
            text_color=COR_BRANCO,
        )
        self.tabs.grid(row=1, column=0, sticky="nsew", padx=14, pady=(4, 14))

        t_jog = self.tabs.add("Jogadores")
        t_games = self.tabs.add("Jogos e Tags")
        t_conq = self.tabs.add("Conquistas")

        configurar_estilo_treeview()
        self._montar_jogadores(t_jog)
        self._montar_jogos(t_games)
        self._montar_conquistas(t_conq)

    def _montar_jogadores(self, parent) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(0, weight=1)

        self.tree_jog = ttk.Treeview(
            parent,
            columns=("id", "nome", "email", "status", "saldo"),
            show="headings",
            style="Aero.Treeview",
        )
        for cid, txt, w in [
            ("id", "ID", 50),
            ("nome", "Nome", 210),
            ("email", "E-mail", 220),
            ("status", "Status", 110),
            ("saldo", "Saldo", 120),
        ]:
            self.tree_jog.heading(cid, text=txt)
            self.tree_jog.column(cid, width=w, anchor="w")
        self.tree_jog.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        barra = ctk.CTkFrame(parent, fg_color="transparent")
        barra.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))

        self.combo_status = ctk.CTkComboBox(
            barra,
            values=["Ativo", "Inativo", "Suspenso", "Banido"],
            width=130,
            corner_radius=18,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            button_color=COR_ROSA,
            text_color=COR_TEXTO,
        )
        self.combo_status.set("Ativo")
        self.combo_status.pack(side="left", padx=(0, 6))

        criar_botao_rosa(barra, text="Alterar Status", command=self._alterar_status, width=130, height=34).pack(
            side="left", padx=4
        )
        criar_botao_vermelho(barra, text="Excluir Conta", command=self._excluir_jogador, width=130, height=34).pack(
            side="left", padx=4
        )
        criar_botao_suave(barra, text="Recarregar", command=self.atualizar, width=100, height=34).pack(side="right")

    def _montar_jogos(self, parent) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(0, weight=1)

        self.tree_jogos = ttk.Treeview(
            parent,
            columns=("id", "nome", "mod", "cat", "tags"),
            show="headings",
            style="Aero.Treeview",
        )
        for cid, txt, w in [
            ("id", "ID", 50),
            ("nome", "Nome", 210),
            ("mod", "Modalidade", 100),
            ("cat", "Categoria", 110),
            ("tags", "Tags", 240),
        ]:
            self.tree_jogos.heading(cid, text=txt)
            self.tree_jogos.column(cid, width=w, anchor="w")
        self.tree_jogos.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        barra = ctk.CTkFrame(parent, fg_color="transparent")
        barra.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 6))

        self.entry_tag = ctk.CTkEntry(
            barra,
            placeholder_text="Tag (ex.: popular)",
            width=180,
            height=34,
            corner_radius=17,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            text_color=COR_TEXTO,
        )
        self.entry_tag.pack(side="left", padx=(0, 6))
        criar_botao_rosa(barra, text="+ Tag", command=self._add_tag, width=85, height=34).pack(side="left", padx=3)
        criar_botao_suave(barra, text="- Tag", command=self._rem_tag, width=85, height=34).pack(side="left", padx=3)
        criar_botao_vermelho(barra, text="Excluir Jogo", command=self._excluir_jogo, width=120, height=34).pack(
            side="right"
        )

        novo = ctk.CTkFrame(parent, fg_color="transparent")
        novo.grid(row=2, column=0, sticky="ew", padx=8, pady=(4, 8))
        self.entry_jg_nome = ctk.CTkEntry(
            novo, placeholder_text="Nome novo jogo RNG", width=180, height=32, corner_radius=16, fg_color=COR_BRANCO, text_color=COR_TEXTO
        )
        self.entry_jg_nome.pack(side="left", padx=3)
        self.entry_jg_cat = ctk.CTkEntry(
            novo, placeholder_text="Categoria", width=110, height=32, corner_radius=16, fg_color=COR_BRANCO, text_color=COR_TEXTO
        )
        self.entry_jg_cat.pack(side="left", padx=3)
        self.entry_jg_ret = ctk.CTkEntry(
            novo, placeholder_text="Retorno (ex 2.0)", width=110, height=32, corner_radius=16, fg_color=COR_BRANCO, text_color=COR_TEXTO
        )
        self.entry_jg_ret.pack(side="left", padx=3)
        self.entry_jg_rtp = ctk.CTkEntry(
            novo, placeholder_text="RTP % (ex 97.5)", width=110, height=32, corner_radius=16, fg_color=COR_BRANCO, text_color=COR_TEXTO
        )
        self.entry_jg_rtp.pack(side="left", padx=3)
        criar_botao_rosa(novo, text="Criar Jogo RNG", command=self._criar_jogo_rng, width=130, height=32).pack(
            side="left", padx=4
        )

    def _montar_conquistas(self, parent) -> None:
        parent.grid_columnconfigure(0, weight=1)
        barra = ctk.CTkFrame(parent, fg_color="transparent")
        barra.grid(row=0, column=0, sticky="ew", padx=14, pady=18)
        self.entry_conq_jog = ctk.CTkEntry(
            barra, placeholder_text="ID Jogador", width=120, height=34, corner_radius=17, fg_color=COR_BRANCO, text_color=COR_TEXTO
        )
        self.entry_conq_jog.pack(side="left", padx=4)
        self.entry_conq_id = ctk.CTkEntry(
            barra, placeholder_text="ID Conquista (1..10)", width=150, height=34, corner_radius=17, fg_color=COR_BRANCO, text_color=COR_TEXTO
        )
        self.entry_conq_id.pack(side="left", padx=4)
        criar_botao_vermelho(barra, text="Remover Conquista", command=self._remover_conquista, width=160, height=34).pack(
            side="left", padx=6
        )

    def atualizar(self) -> None:
        for t in (self.tree_jog, self.tree_jogos):
            for item in t.get_children():
                t.delete(item)

        try:
            for j in self.admin.listar_jogadores():
                self.tree_jog.insert(
                    "",
                    "end",
                    values=(j["id"], j["nome"], j["email"], j["status"], formatar_moeda(j["saldo_atual"])),
                )
        except Exception as exc:
            self.lbl_feedback.configure(text=str(exc), text_color=COR_VERMELHO)
            return

        for g in self.apostas.listar_catalogo():
            self.tree_jogos.insert(
                "",
                "end",
                values=(g["id_jogo"], g["nome"], g["modalidade"], g["categoria"], g.get("tags_texto") or "-"),
            )

    def _id_selecionado(self, tree: ttk.Treeview) -> int | None:
        sel = tree.selection()
        if not sel:
            self.lbl_feedback.configure(text="Selecione uma linha na tabela.", text_color=COR_VERMELHO)
            return None
        return int(tree.item(sel[0])["values"][0])

    def _alterar_status(self) -> None:
        id_jog = self._id_selecionado(self.tree_jog)
        if id_jog is None:
            return
        try:
            self.admin.alterar_status_jogador(id_jog, self.combo_status.get())
            self.lbl_feedback.configure(text=f"Status do jogador {id_jog} atualizado!", text_color=COR_ROSA)
            self.atualizar()
        except Exception as exc:
            self.lbl_feedback.configure(text=str(exc), text_color=COR_VERMELHO)

    def _excluir_jogador(self) -> None:
        id_jog = self._id_selecionado(self.tree_jog)
        if id_jog is None:
            return
        ok, msg = self.admin.remover_jogador(id_jog)
        if ok:
            self.lbl_feedback.configure(text=msg, text_color=COR_ROSA)
            self.atualizar()
        else:
            self.lbl_feedback.configure(text=msg, text_color=COR_VERMELHO)
            if messagebox.askyesno(
                "Exclusao bloqueada",
                f"{msg}\n\nDeseja inativar a conta #{id_jog} agora?",
            ):
                self.admin.alterar_status_jogador(id_jog, "Inativo")
                self.lbl_feedback.configure(text=f"Jogador #{id_jog} inativado.", text_color=COR_ROSA)
                self.atualizar()

    def _add_tag(self) -> None:
        id_jogo = self._id_selecionado(self.tree_jogos)
        if id_jogo is None:
            return
        try:
            self.admin.adicionar_tag(id_jogo, self.entry_tag.get())
            self.entry_tag.delete(0, "end")
            self.lbl_feedback.configure(text="Tag adicionada!", text_color=COR_ROSA)
            self.atualizar()
        except Exception as exc:
            self.lbl_feedback.configure(text=str(exc), text_color=COR_VERMELHO)

    def _rem_tag(self) -> None:
        id_jogo = self._id_selecionado(self.tree_jogos)
        if id_jogo is None:
            return
        if self.admin.remover_tag(id_jogo, self.entry_tag.get()):
            self.lbl_feedback.configure(text="Tag removida!", text_color=COR_ROSA)
            self.atualizar()
        else:
            self.lbl_feedback.configure(text="Tag nao encontrada neste jogo.", text_color=COR_VERMELHO)

    def _excluir_jogo(self) -> None:
        id_jogo = self._id_selecionado(self.tree_jogos)
        if id_jogo is None:
            return
        ok, msg = self.admin.remover_jogo(id_jogo)
        self.lbl_feedback.configure(text=msg, text_color=COR_ROSA if ok else COR_VERMELHO)
        if ok:
            self.atualizar()

    def _criar_jogo_rng(self) -> None:
        try:
            self.admin.criar_jogo_rng(
                nome=self.entry_jg_nome.get(),
                categoria=self.entry_jg_cat.get() or "Arcade",
                descricao="Jogo criado pelo administrador",
                retorno=self.entry_jg_ret.get() or "2.00",
                valor_min_apostado="1.00",
                algoritmo_seed="ChaCha20",
                rtp=self.entry_jg_rtp.get() or "97.00",
            )
            self.lbl_feedback.configure(text="Jogo RNG criado!", text_color=COR_ROSA)
            self.atualizar()
        except Exception as exc:
            self.lbl_feedback.configure(text=str(exc), text_color=COR_VERMELHO)

    def _remover_conquista(self) -> None:
        try:
            ok = self.admin.remover_conquista_jogador(
                int(self.entry_conq_jog.get()),
                int(self.entry_conq_id.get()),
            )
            self.lbl_feedback.configure(
                text="Conquista removida!" if ok else "Conquista nao encontrada.",
                text_color=COR_ROSA if ok else COR_VERMELHO,
            )
        except Exception as exc:
            self.lbl_feedback.configure(text=str(exc), text_color=COR_VERMELHO)
