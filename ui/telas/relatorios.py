"""Tela de Relatorios: Historico de Apostas, Ranking e Desempenho/RTP."""

from __future__ import annotations

from tkinter import ttk
import customtkinter as ctk

from services.apostas import ApostasService
from services.relatorios import RelatoriosService
from ui.tema import (
    COR_BRANCO,
    COR_CARTAO_ALT,
    COR_FUNDO,
    COR_ROSA,
    COR_ROSA_HOVER,
    COR_TEXTO,
    COR_VERMELHO,
    COR_VERMELHO_HOVER,
    configurar_estilo_treeview,
    criar_botao_suave,
    criar_card,
    formatar_moeda,
)


class TelaRelatorios(ctk.CTkFrame):
    """Consultas consolidadas de historico, ranking e RTP observado vs. teorico."""

    def __init__(
        self,
        master,
        apostas_service: ApostasService,
        relatorios_service: RelatoriosService,
    ) -> None:
        super().__init__(master, fg_color=COR_FUNDO)
        self.apostas = apostas_service
        self.relatorios = relatorios_service
        self._id_jogador: int | None = None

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
            text="Relatorios e Ranking",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, sticky="w")

        criar_botao_suave(topo, text="Atualizar", command=self._recarregar, width=100, height=32).grid(
            row=0, column=1, sticky="e"
        )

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

        t_hist = self.tabs.add("Minhas Apostas")
        t_rank = self.tabs.add("Ranking")
        t_rtp = self.tabs.add("Desempenho e RTP")

        configurar_estilo_treeview()
        self.tree_hist = self._criar_tabela(
            t_hist,
            [
                ("data", "Data", 145),
                ("jogo", "Jogo", 170),
                ("palpite", "Palpite", 130),
                ("valor", "Aposta", 95),
                ("premio", "Premio", 95),
                ("status", "Status", 90),
                ("resultado", "Resultado", 180),
            ],
        )
        self.tree_rank = self._criar_tabela(
            t_rank,
            [
                ("pos", "#", 45),
                ("nome", "Jogador", 180),
                ("status", "Status", 90),
                ("partidas", "Partidas", 80),
                ("vitorias", "Vitorias", 80),
                ("apostado", "Apostado", 115),
                ("ganho", "Ganho", 115),
                ("fav", "Jogo Favorito", 160),
            ],
        )
        self.tree_rtp = self._criar_tabela(
            t_rtp,
            [
                ("jogo", "Jogo", 190),
                ("cat", "Categoria", 100),
                ("rodadas", "Rodadas", 80),
                ("apostado", "Total Apostado", 120),
                ("premios", "Premios", 115),
                ("rtp_teo", "RTP Teorico", 95),
                ("rtp_obs", "RTP Observado", 105),
            ],
        )

    def _criar_tabela(self, parent, cols: list[tuple[str, str, int]]) -> ttk.Treeview:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(0, weight=1)
        tree = ttk.Treeview(
            parent,
            columns=[c[0] for c in cols],
            show="headings",
            style="Aero.Treeview",
        )
        for cid, titulo, w in cols:
            tree.heading(cid, text=titulo)
            tree.column(cid, width=w, anchor="w")
        tree.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        return tree

    def atualizar(self, id_jogador: int) -> None:
        self._id_jogador = id_jogador
        self._recarregar()

    def _recarregar(self) -> None:
        for t in (self.tree_hist, self.tree_rank, self.tree_rtp):
            for item in t.get_children():
                t.delete(item)

        if self._id_jogador is not None:
            for a in self.apostas.listar_historico(self._id_jogador):
                self.tree_hist.insert(
                    "",
                    "end",
                    values=(
                        f"{a['data_hora']:%d/%m/%Y %H:%M}",
                        a["nome_jogo"],
                        a["palpite"],
                        formatar_moeda(a["valor_apostado"]),
                        formatar_moeda(a["premio"]),
                        a["status"],
                        a.get("resultado_rodada") or "-",
                    ),
                )

        for idx, r in enumerate(self.relatorios.ranking_jogadores(), start=1):
            self.tree_rank.insert(
                "",
                "end",
                values=(
                    idx,
                    r["nome"],
                    r["status"],
                    r["total_partidas_jogadas"],
                    r["quantidade_vitorias"],
                    formatar_moeda(r["total_creditos_apostados"]),
                    formatar_moeda(r["total_creditos_ganhos"]),
                    r.get("jogo_mais_jogado") or "-",
                ),
            )

        for d in self.relatorios.desempenho_jogos():
            teo = f"{d['rtp_teorico']}%" if d.get("rtp_teorico") is not None else "-"
            obs = f"{d['rtp_observado']}%" if d.get("rtp_observado") is not None else "-"
            self.tree_rtp.insert(
                "",
                "end",
                values=(
                    d["nome"],
                    d["categoria"],
                    d["qtd_rodadas"],
                    formatar_moeda(d["total_apostado"]),
                    formatar_moeda(d["total_premios"]),
                    teo,
                    obs,
                ),
            )
