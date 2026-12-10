"""Tela do Catalogo de Jogos (filtros por modalidade, categoria, busca e tags)."""

from __future__ import annotations

import customtkinter as ctk

from services.apostas import ApostasService
from ui.tema import (
    COR_BORDA_SUAVE,
    COR_BRANCO,
    COR_FUNDO,
    COR_ROSA,
    COR_ROSA_CLARO,
    COR_ROSA_HOVER,
    COR_SUBTEXTO,
    COR_TEXTO,
    COR_VERMELHO,
    COR_VERMELHO_HOVER,
    criar_botao_rosa,
    criar_botao_suave,
    criar_botao_vermelho,
    criar_card,
    formatar_moeda,
)


class TelaCatalogo(ctk.CTkFrame):
    """Catalogo simples com cards brancos de borda preta e botoes solidos."""

    def __init__(self, master, apostas_service: ApostasService, on_jogar_rng, on_abrir_ao_vivo) -> None:
        super().__init__(master, fg_color=COR_FUNDO)
        self.apostas = apostas_service
        self.on_jogar_rng = on_jogar_rng
        self.on_abrir_ao_vivo = on_abrir_ao_vivo

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Barra de filtros
        filtros = criar_card(self, corner_radius=0)
        filtros.grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 10))
        filtros.grid_columnconfigure(2, weight=1)

        self.seg_mod = ctk.CTkSegmentedButton(
            filtros,
            values=["TODOS", "RNG", "AO_VIVO"],
            command=lambda _v: self.atualizar(),
            corner_radius=18,
            fg_color=COR_ROSA,
            selected_color=COR_VERMELHO,
            selected_hover_color=COR_VERMELHO_HOVER,
            unselected_color=COR_ROSA,
            unselected_hover_color=COR_ROSA_HOVER,
            text_color=COR_BRANCO,
        )
        self.seg_mod.set("TODOS")
        self.seg_mod.grid(row=0, column=0, padx=(14, 8), pady=12)

        categorias = ["Todas"] + self.apostas.listar_categorias()
        self.combo_cat = ctk.CTkComboBox(
            filtros,
            values=categorias,
            command=lambda _v: self.atualizar(),
            width=150,
            corner_radius=18,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            button_color=COR_ROSA,
            text_color=COR_TEXTO,
        )
        self.combo_cat.set("Todas")
        self.combo_cat.grid(row=0, column=1, padx=6, pady=12)

        self.entry_busca = ctk.CTkEntry(
            filtros,
            placeholder_text="Buscar por nome, descricao ou tag...",
            height=36,
            corner_radius=18,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            text_color=COR_TEXTO,
        )
        self.entry_busca.grid(row=0, column=2, sticky="ew", padx=6, pady=12)
        self.entry_busca.bind("<Return>", lambda _e: self.atualizar())

        criar_botao_suave(filtros, text="Filtrar", command=self.atualizar, width=100, height=36).grid(
            row=0, column=3, padx=(6, 14), pady=12
        )

        # Lista de cards
        self.scroll = ctk.CTkScrollableFrame(self, fg_color=COR_FUNDO)
        self.scroll.grid(row=1, column=0, sticky="nsew", padx=2, pady=(0, 6))
        self.scroll.grid_columnconfigure((0, 1), weight=1)

    def atualizar(self) -> None:
        for w in self.scroll.winfo_children():
            w.destroy()

        jogos = self.apostas.listar_catalogo(
            modalidade=self.seg_mod.get(),
            categoria=self.combo_cat.get(),
            busca=self.entry_busca.get(),
        )

        if not jogos:
            ctk.CTkLabel(
                self.scroll,
                text="Nenhum jogo encontrado com os filtros atuais.",
                font=ctk.CTkFont(size=14),
                text_color=COR_SUBTEXTO,
            ).grid(row=0, column=0, columnspan=2, pady=30)
            return

        suportados = self.apostas.jogos_rng_suportados()

        for idx, jogo in enumerate(jogos):
            card = criar_card(self.scroll, corner_radius=0)
            card.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=6, pady=6)
            card.grid_columnconfigure(0, weight=1)

            eh_vivo = jogo["modalidade"] == "AO_VIVO"

            topo = ctk.CTkFrame(card, fg_color="transparent")
            topo.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))
            topo.grid_columnconfigure(0, weight=1)

            ctk.CTkLabel(
                topo,
                text=jogo["nome"],
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color=COR_TEXTO,
                anchor="w",
            ).grid(row=0, column=0, sticky="w")

            ctk.CTkLabel(
                topo,
                text="AO VIVO" if eh_vivo else "RNG",
                fg_color=COR_ROSA if eh_vivo else COR_ROSA_CLARO,
                text_color=COR_BRANCO if eh_vivo else COR_TEXTO,
                corner_radius=12,
                font=ctk.CTkFont(size=11, weight="bold"),
                padx=10,
                pady=2,
            ).grid(row=0, column=1, sticky="e")

            ctk.CTkLabel(
                card,
                text=jogo.get("descricao") or "",
                font=ctk.CTkFont(size=12),
                text_color=COR_SUBTEXTO,
                wraplength=390,
                justify="left",
                anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 6))

            detalhes = (
                f"Categoria: {jogo['categoria']}  |  Min: {formatar_moeda(jogo['valor_min_apostado'])}  |  "
                f"Retorno max: {jogo['retorno']}x"
            )
            if eh_vivo:
                detalhes += (
                    f"  |  Idioma: {jogo.get('idioma') or '-'} "
                    f"({jogo['quantidade_min_participantes']}-{jogo['quantidade_max_participantes']} jog.)"
                )
            else:
                detalhes += f"  |  RTP: {jogo.get('rtp_teorico')}% ({jogo.get('algoritmo_seed')})"

            ctk.CTkLabel(
                card,
                text=detalhes,
                font=ctk.CTkFont(size=11),
                text_color=COR_TEXTO,
                wraplength=400,
                justify="left",
                anchor="w",
            ).grid(row=2, column=0, sticky="w", padx=16, pady=(0, 6))

            if jogo.get("tags_texto"):
                ctk.CTkLabel(
                    card,
                    text=f"Tags: {jogo['tags_texto']}",
                    font=ctk.CTkFont(size=11),
                    text_color=COR_SUBTEXTO,
                    anchor="w",
                ).grid(row=3, column=0, sticky="w", padx=16, pady=(0, 8))

            if eh_vivo:
                criar_botao_rosa(
                    card,
                    text="Abrir Mesa Ao Vivo",
                    command=lambda j=jogo["id_jogo"]: self.on_abrir_ao_vivo(j),
                    height=36,
                ).grid(row=4, column=0, sticky="ew", padx=16, pady=(4, 14))
            elif jogo["id_jogo"] in suportados:
                criar_botao_vermelho(
                    card,
                    text="Jogar Agora",
                    command=lambda j=jogo["id_jogo"]: self.on_jogar_rng(j),
                    height=36,
                ).grid(row=4, column=0, sticky="ew", padx=16, pady=(4, 14))
