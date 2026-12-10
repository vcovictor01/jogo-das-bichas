"""Tela inicial (Painel do Jogador) inspirada na composicao de gui.svg."""

from __future__ import annotations

import tkinter as tk
import customtkinter as ctk

from services.apostas import ApostasService
from services.cadastro import CadastroService
from services.carteira import CarteiraService
from services.relatorios import RelatoriosService
from ui.tema import (
    COR_BORDA,
    COR_BORDA_SUAVE,
    COR_BRANCO,
    COR_CARTAO_ALT,
    COR_FUNDO,
    COR_ROSA,
    COR_ROSA_CLARO,
    COR_SUBTEXTO,
    COR_TEXTO,
    COR_VERMELHO,
    criar_botao_rosa,
    criar_botao_suave,
    criar_botao_vermelho,
    criar_card,
    formatar_moeda,
)


class TelaPainel(ctk.CTkScrollableFrame):
    """Dashboard minimalista com tres colunas centrais e grafico de barras inferior."""

    def __init__(
        self,
        master,
        cadastro_service: CadastroService,
        carteira_service: CarteiraService,
        relatorios_service: RelatoriosService,
        apostas_service: ApostasService,
        on_abrir_jogo,
        on_ir_para,
    ) -> None:
        super().__init__(master, fg_color=COR_FUNDO)
        self.cadastro = cadastro_service
        self.carteira = carteira_service
        self.relatorios = relatorios_service
        self.apostas = apostas_service
        self.on_abrir_jogo = on_abrir_jogo
        self.on_ir_para = on_ir_para

        self.grid_columnconfigure((0, 1, 2), weight=1, uniform="painel_col")
        self._id_jogador: int | None = None
        self._jogos_rapidos: dict[str, int] = {
            "Cara ou Coroa": 19,
            "Roleta Virtual": 17,
            "Jogo do Bicho": 20,
            "Crash Foguete": 13,
            "Mines Tesouro": 14,
            "Blackjack Virtual": 18,
            "Dice Classico": 15,
            "Plinko Bichas": 16,
        }

        # --- Coluna Esquerda: Quadro branco com borda preta (resumo do jogador) ---
        self.card_esq = criar_card(self, corner_radius=0)
        self.card_esq.grid(row=0, column=0, sticky="nsew", padx=(4, 14), pady=(6, 10))
        self.card_esq.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.card_esq,
            text="Resumo da Conta",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 8))

        self.lbl_ola = ctk.CTkLabel(
            self.card_esq,
            text="Jogador",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COR_TEXTO,
            anchor="w",
        )
        self.lbl_ola.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 4))

        self.lbl_saldo = ctk.CTkLabel(
            self.card_esq,
            text="R$ 0,00",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color=COR_VERMELHO,
            anchor="w",
        )
        self.lbl_saldo.grid(row=2, column=0, sticky="ew", padx=18, pady=(2, 10))

        self.lbl_stats = ctk.CTkLabel(
            self.card_esq,
            text="Partidas: 0\nTotal ganho: R$ 0,00\nFavorito: -",
            font=ctk.CTkFont(size=13),
            text_color=COR_SUBTEXTO,
            justify="left",
            anchor="w",
        )
        self.lbl_stats.grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 18))

        self.pilula_esq = ctk.CTkLabel(
            self,
            text="CONTA ATIVA",
            fg_color=COR_VERMELHO,
            text_color=COR_BRANCO,
            corner_radius=20,
            height=34,
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.pilula_esq.grid(row=1, column=0, sticky="ew", padx=(4, 14), pady=(0, 18))

        # --- Coluna Central: Pilha de controles pilula solidos (ref. gui.svg) ---
        centro = ctk.CTkFrame(self, fg_color="transparent")
        centro.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=10, pady=6)
        centro.grid_columnconfigure(0, weight=1)

        criar_botao_rosa(
            centro,
            text="CATALOGO DE JOGOS",
            command=lambda: self.on_ir_para("catalogo"),
            height=42,
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 12))

        self.combo_rapido = ctk.CTkComboBox(
            centro,
            values=list(self._jogos_rapidos.keys()),
            height=42,
            corner_radius=21,
            border_width=2,
            border_color=COR_ROSA,
            fg_color=COR_BRANCO,
            button_color=COR_ROSA,
            button_hover_color=COR_VERMELHO,
            text_color=COR_TEXTO,
            dropdown_fg_color=COR_BRANCO,
            dropdown_text_color=COR_TEXTO,
            dropdown_hover_color=COR_ROSA_CLARO,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.combo_rapido.set("Cara ou Coroa")
        self.combo_rapido.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))

        criar_botao_vermelho(
            centro,
            text="JOGAR AGORA",
            command=self._abrir_selecionado,
            height=44,
        ).grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 12))

        criar_botao_rosa(
            centro,
            text="MINHA CARTEIRA",
            command=lambda: self.on_ir_para("carteira"),
            height=40,
        ).grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 10))

        criar_botao_suave(
            centro,
            text="RELATORIOS E RANKING",
            command=lambda: self.on_ir_para("relatorios"),
            height=38,
        ).grid(row=4, column=0, sticky="ew", padx=12, pady=(0, 10))

        # --- Coluna Direita: Quadro branco com borda preta (Conquistas) ---
        self.card_dir = criar_card(self, corner_radius=0)
        self.card_dir.grid(row=0, column=2, sticky="nsew", padx=(14, 4), pady=(6, 10))
        self.card_dir.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.card_dir,
            text="Conquistas",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 8))

        self.frame_conquistas = ctk.CTkFrame(self.card_dir, fg_color="transparent")
        self.frame_conquistas.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.frame_conquistas.grid_columnconfigure(0, weight=1)

        self.pilula_dir = ctk.CTkLabel(
            self,
            text="0 / 10 CONQUISTAS",
            fg_color=COR_ROSA,
            text_color=COR_BRANCO,
            corner_radius=20,
            height=34,
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.pilula_dir.grid(row=1, column=2, sticky="ew", padx=(14, 4), pady=(0, 18))

        # --- Secao Inferior: Grafico de barras vermelho/rosa (ref. histograma gui.svg) ---
        grafico_box = ctk.CTkFrame(self, fg_color="transparent")
        grafico_box.grid(row=2, column=0, columnspan=3, sticky="ew", padx=8, pady=(6, 12))
        grafico_box.grid_columnconfigure(0, weight=1)

        self.lbl_grafico_titulo = ctk.CTkLabel(
            grafico_box,
            text="Volume Apostado por Jogo (Top 8)",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COR_TEXTO,
        )
        self.lbl_grafico_titulo.grid(row=0, column=0, pady=(0, 4))

        self.canvas_grafico = tk.Canvas(
            grafico_box,
            height=210,
            bg=COR_FUNDO,
            highlightthickness=0,
        )
        self.canvas_grafico.grid(row=1, column=0, sticky="ew", padx=24)
        self.canvas_grafico.bind("<Configure>", lambda _e: self._desenhar_grafico())
        self._dados_grafico: list[tuple[str, float]] = []

    def _abrir_selecionado(self) -> None:
        nome = self.combo_rapido.get()
        id_jogo = self._jogos_rapidos.get(nome, 19)
        self.on_abrir_jogo(id_jogo)

    def atualizar(self, id_jogador: int) -> None:
        self._id_jogador = id_jogador
        perfil = self.cadastro.buscar_perfil(id_jogador)
        saldo = self.carteira.obter_saldo(id_jogador)
        resumo = self.relatorios.resumo_jogador(id_jogador) or {}
        conquistas = self.cadastro.listar_conquistas(id_jogador)

        primeiro_nome = perfil["nome"].split()[0]
        self.lbl_ola.configure(text=f"Ola, {primeiro_nome}")
        self.lbl_saldo.configure(text=formatar_moeda(saldo))

        partidas = resumo.get("total_partidas_jogadas", 0)
        ganhos = formatar_moeda(resumo.get("total_creditos_ganhos", 0))
        fav = resumo.get("jogo_mais_jogado") or "Nenhum ainda"
        self.lbl_stats.configure(
            text=f"E-mail: {perfil['email']}\nPartidas jogadas: {partidas}\nTotal ganho: {ganhos}\nFavorito: {fav}"
        )
        self.pilula_esq.configure(text=f"STATUS: {perfil['status'].upper()}")

        for w in self.frame_conquistas.winfo_children():
            w.destroy()

        total_conq = len(conquistas)
        desbloqueadas = sum(1 for c in conquistas if c.get("desbloqueada"))
        self.pilula_dir.configure(text=f"{desbloqueadas} / {total_conq} CONQUISTAS")

        for idx, item in enumerate(conquistas[:5]):
            desb = bool(item["desbloqueada"])
            caixa = ctk.CTkFrame(
                self.frame_conquistas,
                fg_color=COR_ROSA_CLARO if desb else COR_CARTAO_ALT,
                corner_radius=12,
                border_width=1,
                border_color=COR_ROSA if desb else COR_BORDA_SUAVE,
            )
            caixa.grid(row=idx, column=0, sticky="ew", pady=3)
            caixa.grid_columnconfigure(1, weight=1)

            badge = ctk.CTkLabel(
                caixa,
                text="OK" if desb else "--",
                width=34,
                fg_color=COR_VERMELHO if desb else "#D5D5D5",
                text_color=COR_BRANCO if desb else COR_SUBTEXTO,
                corner_radius=8,
                font=ctk.CTkFont(size=10, weight="bold"),
            )
            badge.grid(row=0, column=0, padx=(8, 8), pady=5)

            ctk.CTkLabel(
                caixa,
                text=item["descricao"],
                font=ctk.CTkFont(size=11, weight="bold" if desb else "normal"),
                text_color=COR_TEXTO if desb else COR_SUBTEXTO,
                anchor="w",
            ).grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=5)

        desempenho = self.relatorios.desempenho_jogos()
        ordenados = sorted(desempenho, key=lambda d: float(d.get("total_apostado") or 0), reverse=True)[:8]
        self._dados_grafico = [
            (d["nome"][:13], float(d.get("total_apostado") or 0))
            for d in ordenados
        ]
        self._desenhar_grafico()

    def _desenhar_grafico(self) -> None:
        c = self.canvas_grafico
        c.delete("all")
        w = max(c.winfo_width(), 600)
        h = max(c.winfo_height(), 200)

        margem_esq = 58
        margem_dir = 24
        margem_topo = 18
        margem_base = 34
        area_w = max(100, w - margem_esq - margem_dir)
        area_h = max(60, h - margem_topo - margem_base)

        dados = self._dados_grafico or [("Sem dados", 0.0)]
        max_val = max((v for _, v in dados), default=0.0)
        if max_val <= 0:
            max_val = 100.0

        # Linhas de grade horizontais discretas (como em gui.svg)
        for passo in range(5):
            frac = passo / 4
            y = margem_topo + area_h * (1 - frac)
            c.create_line(margem_esq, y, w - margem_dir, y, fill="#C7C7C7", width=1)
            val_label = int(round(max_val * frac))
            c.create_text(
                margem_esq - 8,
                y,
                text=f"{val_label}",
                anchor="e",
                fill=COR_SUBTEXTO,
                font=("Sans", 9),
            )

        n = len(dados)
        passo_x = area_w / max(1, n)
        largura_barra = max(18, passo_x - 8)

        for idx, (rotulo, valor) in enumerate(dados):
            x0 = margem_esq + idx * passo_x + (passo_x - largura_barra) / 2
            x1 = x0 + largura_barra
            altura_barra = (valor / max_val) * area_h if max_val > 0 else 0
            y0 = margem_topo + area_h - max(altura_barra, 4 if valor > 0 else 2)
            y1 = margem_topo + area_h

            cor = COR_VERMELHO if idx % 2 == 0 else COR_ROSA
            self._retangulo_topo_arredondado(c, x0, y0, x1, y1, raio=8, fill=cor)
            c.create_text(
                (x0 + x1) / 2,
                y1 + 14,
                text=rotulo,
                fill=COR_TEXTO,
                font=("Sans", 9),
            )

    @staticmethod
    def _retangulo_topo_arredondado(
        canvas: tk.Canvas, x0: float, y0: float, x1: float, y1: float, raio: float, fill: str
    ) -> None:
        r = min(raio, (x1 - x0) / 2, max(0.0, (y1 - y0) / 2))
        if r <= 1:
            canvas.create_rectangle(x0, y0, x1, y1, fill=fill, outline="")
            return
        pts = [
            x0, y1,
            x0, y0 + r,
            x0, y0,
            x0 + r, y0,
            x1 - r, y0,
            x1, y0,
            x1, y0 + r,
            x1, y1,
        ]
        canvas.create_polygon(pts, smooth=True, fill=fill, outline="")
