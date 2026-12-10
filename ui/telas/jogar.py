"""Tela interativa para jogar os 10 jogos RNG (visual simples vermelho e rosa)."""

from __future__ import annotations

import customtkinter as ctk

from services.apostas import ApostasService, SessaoBlackjack, SessaoMines
from ui.tema import (
    COR_BORDA_SUAVE,
    COR_BRANCO,
    COR_CARTAO_ALT,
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


class TelaJogarRNG(ctk.CTkScrollableFrame):
    """Arena simples para jogos RNG sem emojis e com botoes solidos."""

    def __init__(self, master, apostas_service: ApostasService, on_saldo_alterado) -> None:
        super().__init__(master, fg_color=COR_FUNDO)
        self.apostas = apostas_service
        self.on_saldo_alterado = on_saldo_alterado

        self._id_jogador: int | None = None
        self._id_jogo: int = 19
        self._jogos_rng: list[dict] = []
        self._sessao_mines: SessaoMines | None = None
        self._sessao_bj: SessaoBlackjack | None = None
        self._botoes_mines: dict[int, ctk.CTkButton] = {}

        self.grid_columnconfigure(0, weight=1)

        # Topo: selecao de jogo + regras
        self.card_topo = criar_card(self, corner_radius=0)
        self.card_topo.grid(row=0, column=0, sticky="ew", padx=6, pady=(4, 10))
        self.card_topo.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self.card_topo,
            text="Jogos RNG",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 6))

        self.combo_jogos = ctk.CTkComboBox(
            self.card_topo,
            values=["Cara ou Coroa"],
            command=self._ao_trocar_combo,
            width=260,
            height=36,
            corner_radius=18,
            border_color=COR_ROSA,
            fg_color=COR_BRANCO,
            button_color=COR_ROSA,
            button_hover_color=COR_VERMELHO,
            text_color=COR_TEXTO,
        )
        self.combo_jogos.grid(row=0, column=1, sticky="e", padx=18, pady=(14, 6))

        self.lbl_regras = ctk.CTkLabel(
            self.card_topo,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=COR_SUBTEXTO,
            wraplength=760,
            justify="left",
            anchor="w",
        )
        self.lbl_regras.grid(row=1, column=0, columnspan=2, sticky="w", padx=18, pady=(0, 14))

        # Barra de valor da aposta
        self.card_valor = criar_card(self, corner_radius=0)
        self.card_valor.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 10))
        self.card_valor.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self.card_valor,
            text="Valor da Aposta (R$):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, padx=(18, 10), pady=12)

        self.entry_valor = ctk.CTkEntry(
            self.card_valor,
            width=120,
            height=36,
            corner_radius=18,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            text_color=COR_TEXTO,
        )
        self.entry_valor.insert(0, "5.00")
        self.entry_valor.grid(row=0, column=1, sticky="w", pady=12)

        chips = ctk.CTkFrame(self.card_valor, fg_color="transparent")
        chips.grid(row=0, column=2, padx=14, pady=10)
        for v in ("1.00", "5.00", "10.00", "25.00", "50.00"):
            criar_botao_suave(
                chips,
                text=f"R$ {v.split('.')[0]}",
                command=lambda val=v: self._definir_valor(val),
                width=60,
                height=32,
            ).pack(side="left", padx=4)

        # Area especifica do jogo
        self.card_jogo = criar_card(self, corner_radius=0)
        self.card_jogo.grid(row=2, column=0, sticky="ew", padx=6, pady=(0, 10))
        self.card_jogo.grid_columnconfigure(0, weight=1)

        # Card de resultado
        self.card_resultado = criar_card(self, corner_radius=0, fg_color=COR_CARTAO_ALT)
        self.card_resultado.grid(row=3, column=0, sticky="ew", padx=6, pady=(0, 12))
        self.card_resultado.grid_columnconfigure(0, weight=1)

        self.lbl_res_titulo = ctk.CTkLabel(
            self.card_resultado,
            text="Pronto para jogar. Escolha seu palpite acima.",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COR_TEXTO,
        )
        self.lbl_res_titulo.grid(row=0, column=0, sticky="w", padx=18, pady=(14, 2))

        self.lbl_res_detalhe = ctk.CTkLabel(
            self.card_resultado,
            text="",
            font=ctk.CTkFont(size=13),
            text_color=COR_SUBTEXTO,
            wraplength=760,
            justify="left",
        )
        self.lbl_res_detalhe.grid(row=1, column=0, sticky="w", padx=18, pady=(0, 14))

    def _definir_valor(self, v: str) -> None:
        self.entry_valor.delete(0, "end")
        self.entry_valor.insert(0, v)

    def carregar(self, id_jogador: int, id_jogo: int | None = None) -> None:
        self._id_jogador = id_jogador
        catalogo = self.apostas.listar_catalogo(modalidade="RNG")
        suportados = self.apostas.jogos_rng_suportados()
        self._jogos_rng = [j for j in catalogo if j["id_jogo"] in suportados]

        nomes = [j["nome"] for j in self._jogos_rng]
        if nomes:
            self.combo_jogos.configure(values=nomes)

        if id_jogo is not None:
            self._id_jogo = id_jogo
        elif self._jogos_rng and not any(j["id_jogo"] == self._id_jogo for j in self._jogos_rng):
            self._id_jogo = self._jogos_rng[0]["id_jogo"]

        alvo = next((j for j in self._jogos_rng if j["id_jogo"] == self._id_jogo), None)
        if alvo:
            self.combo_jogos.set(alvo["nome"])
        self._renderizar_jogo()

    def _ao_trocar_combo(self, nome: str) -> None:
        encontrado = next((j for j in self._jogos_rng if j["nome"] == nome), None)
        if encontrado:
            self._id_jogo = encontrado["id_jogo"]
            self._renderizar_jogo()

    def _renderizar_jogo(self) -> None:
        self._sessao_mines = None
        self._sessao_bj = None
        for w in self.card_jogo.winfo_children():
            w.destroy()

        info = self.apostas.obter_detalhes_rng(self._id_jogo)
        self.lbl_regras.configure(
            text=(
                f"{info['regras']}  |  Algoritmo: {info['algoritmo_seed']}  |  "
                f"RTP teorico: {info['rtp_teorico']}%  |  Aposta minima: {formatar_moeda(info['valor_min_apostado'])}"
            )
        )

        builders = {
            19: self._ui_cara_coroa,
            17: self._ui_roleta,
            20: self._ui_bicho,
            11: self._ui_slots,
            12: self._ui_slots,
            13: self._ui_crash,
            14: self._ui_mines,
            15: self._ui_dice,
            16: self._ui_plinko,
            18: self._ui_blackjack,
        }
        builders.get(self._id_jogo, self._ui_generico)(info)

    def _jogar_direto(self, palpite: str) -> None:
        if self._id_jogador is None:
            return
        try:
            res = self.apostas.jogar_rng(self._id_jogador, self._id_jogo, palpite, self.entry_valor.get())
            if res["ganhou"]:
                self.lbl_res_titulo.configure(
                    text=f"Vitoria: {formatar_moeda(res['premio'])} ({res['multiplicador']:.2f}x)",
                    text_color=COR_ROSA,
                )
            else:
                self.lbl_res_titulo.configure(
                    text="Sem premio nesta rodada. Tente novamente.",
                    text_color=COR_VERMELHO,
                )
            self.lbl_res_detalhe.configure(
                text=f"Palpite: {palpite}  |  Resultado: {res['descricao']}  |  Apostado: {formatar_moeda(res['valor_apostado'])}"
            )
            self.on_saldo_alterado()
        except Exception as exc:
            self.lbl_res_titulo.configure(text="Erro na jogada", text_color=COR_VERMELHO)
            self.lbl_res_detalhe.configure(text=str(exc))

    # --- UI especifica por jogo ---

    def _ui_cara_coroa(self, _info) -> None:
        box = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        box.pack(fill="x", padx=18, pady=18)
        box.grid_columnconfigure((0, 1), weight=1)
        criar_botao_vermelho(
            box, text="Apostar em CARA (1.98x)", command=lambda: self._jogar_direto("Cara"), height=46
        ).grid(row=0, column=0, sticky="ew", padx=8)
        criar_botao_rosa(
            box, text="Apostar em COROA (1.98x)", command=lambda: self._jogar_direto("Coroa"), height=46
        ).grid(row=0, column=1, sticky="ew", padx=8)

    def _ui_roleta(self, _info) -> None:
        box = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        box.pack(fill="x", padx=18, pady=16)
        box.grid_columnconfigure((0, 1, 2), weight=1)

        opcoes = [
            ("Vermelho (2x)", "Vermelho", "vermelho"),
            ("Preto (2x)", "Preto", "preto"),
            ("Par (2x)", "Par", "rosa"),
            ("Impar (2x)", "Impar", "suave"),
            ("1-18 (2x)", "1-18", "suave"),
            ("19-36 (2x)", "19-36", "suave"),
            ("1a Duzia (3x)", "1a Duzia", "suave"),
            ("2a Duzia (3x)", "2a Duzia", "suave"),
            ("3a Duzia (3x)", "3a Duzia", "suave"),
        ]
        for i, (txt, palpite, estilo) in enumerate(opcoes):
            if estilo == "vermelho":
                btn = criar_botao_vermelho(box, text=txt, command=lambda p=palpite: self._jogar_direto(p), height=38)
            elif estilo == "rosa":
                btn = criar_botao_rosa(box, text=txt, command=lambda p=palpite: self._jogar_direto(p), height=38)
            elif estilo == "preto":
                btn = ctk.CTkButton(
                    box,
                    text=txt,
                    command=lambda p=palpite: self._jogar_direto(p),
                    height=38,
                    corner_radius=20,
                    fg_color="#222222",
                    hover_color="#000000",
                    text_color=COR_BRANCO,
                    font=ctk.CTkFont(size=12, weight="bold"),
                )
            else:
                btn = criar_botao_suave(box, text=txt, command=lambda p=palpite: self._jogar_direto(p), height=38)
            btn.grid(row=i // 3, column=i % 3, sticky="ew", padx=5, pady=5)

        linha_num = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        linha_num.pack(fill="x", padx=18, pady=(0, 16))
        entry_num = ctk.CTkEntry(
            linha_num,
            placeholder_text="Numero exato (0 a 36)",
            width=180,
            height=36,
            corner_radius=18,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            text_color=COR_TEXTO,
        )
        entry_num.pack(side="left", padx=(5, 8))
        criar_botao_vermelho(
            linha_num,
            text="Apostar no Numero (36x)",
            command=lambda: self._jogar_direto(f"Numero {entry_num.get().strip()}"),
            height=36,
        ).pack(side="left")

    def _ui_bicho(self, info) -> None:
        box = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        box.pack(fill="x", padx=14, pady=14)
        box.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)
        for idx, palpite in enumerate(info["palpites"]):
            rotulo = palpite.replace("Grupo ", "").replace(" - ", " ")
            criar_botao_suave(
                box,
                text=rotulo,
                command=lambda p=palpite: self._jogar_direto(p),
                height=34,
            ).grid(row=idx // 5, column=idx % 5, sticky="ew", padx=4, pady=4)

    def _ui_slots(self, info) -> None:
        box = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        box.pack(fill="x", padx=18, pady=20)
        criar_botao_vermelho(
            box,
            text=f"Girar {info['nome']}",
            command=lambda: self._jogar_direto("Girar"),
            height=46,
            width=260,
        ).pack()

    def _ui_crash(self, _info) -> None:
        box = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        box.pack(fill="x", padx=18, pady=18)
        lbl = ctk.CTkLabel(
            box,
            text="Saque automatico em: 2.00x",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COR_TEXTO,
        )
        lbl.pack(pady=(0, 8))

        alvo_var = ctk.DoubleVar(value=2.0)

        def _atualizar(val):
            lbl.configure(text=f"Saque automatico em: {float(val):.2f}x")

        slider = ctk.CTkSlider(
            box,
            from_=1.10,
            to=15.0,
            number_of_steps=139,
            variable=alvo_var,
            command=_atualizar,
            width=380,
            button_color=COR_VERMELHO,
            button_hover_color=COR_VERMELHO_HOVER,
            progress_color=COR_ROSA,
        )
        slider.pack(pady=(0, 12))

        criar_botao_vermelho(
            box,
            text="Lancar Foguete",
            command=lambda: self._jogar_direto(f"Saque em {alvo_var.get():.2f}x"),
            height=44,
            width=220,
        ).pack()

    def _ui_dice(self, _info) -> None:
        box = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        box.pack(fill="x", padx=18, pady=18)
        alvo_var = ctk.IntVar(value=50)
        lbl = ctk.CTkLabel(
            box,
            text="Dado (1 a 100) | Alvo: 50",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COR_TEXTO,
        )
        lbl.pack(pady=(0, 8))

        slider = ctk.CTkSlider(
            box,
            from_=15,
            to=85,
            number_of_steps=70,
            variable=alvo_var,
            command=lambda v: lbl.configure(text=f"Dado (1 a 100) | Alvo: {int(float(v))}"),
            width=360,
            button_color=COR_VERMELHO,
            button_hover_color=COR_VERMELHO_HOVER,
            progress_color=COR_ROSA,
        )
        slider.pack(pady=(0, 12))

        btns = ctk.CTkFrame(box, fg_color="transparent")
        btns.pack()
        criar_botao_vermelho(
            btns, text="Abaixo do Alvo", command=lambda: self._jogar_direto(f"Abaixo de {alvo_var.get()}"), width=160
        ).pack(side="left", padx=6)
        criar_botao_rosa(
            btns, text="Acima do Alvo", command=lambda: self._jogar_direto(f"Acima de {alvo_var.get()}"), width=160
        ).pack(side="left", padx=6)

    def _ui_plinko(self, _info) -> None:
        box = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        box.pack(fill="x", padx=18, pady=20)
        ctk.CTkLabel(
            box,
            text="Canaletas: 15x  |  3.05x  |  1.35x  |  0.60x  |  0.40x  |  0.60x  |  1.35x  |  3.05x  |  15x",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COR_SUBTEXTO,
        ).pack(pady=(0, 12))
        criar_botao_vermelho(
            box, text="Soltar Bolinha", command=lambda: self._jogar_direto("Soltar bolinha"), height=46, width=220
        ).pack()

    def _ui_mines(self, _info) -> None:
        top = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        top.pack(fill="x", padx=18, pady=(14, 8))
        self.combo_minas = ctk.CTkComboBox(
            top,
            values=["1", "3", "5", "8", "10"],
            width=90,
            corner_radius=16,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            button_color=COR_ROSA,
            text_color=COR_TEXTO,
        )
        self.combo_minas.set("3")
        ctk.CTkLabel(top, text="Minas:", text_color=COR_TEXTO, font=ctk.CTkFont(size=12, weight="bold")).pack(
            side="left", padx=(0, 6)
        )
        self.combo_minas.pack(side="left", padx=(0, 12))

        criar_botao_vermelho(top, text="Iniciar Tabuleiro", command=self._iniciar_mines, width=160, height=36).pack(
            side="left", padx=4
        )
        self.btn_sacar_mines = criar_botao_rosa(top, text="Sacar Premio", command=self._sacar_mines, width=150, height=36)
        self.btn_sacar_mines.configure(state="disabled")
        self.btn_sacar_mines.pack(side="left", padx=8)

        grid = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        grid.pack(padx=18, pady=(4, 16))
        self._botoes_mines.clear()
        for idx in range(1, 26):
            btn = criar_botao_suave(
                grid,
                text=f"{idx}",
                command=lambda c=idx: self._clicar_mines(c),
                width=58,
                height=44,
            )
            btn.configure(state="disabled")
            btn.grid(row=(idx - 1) // 5, column=(idx - 1) % 5, padx=4, pady=4)
            self._botoes_mines[idx] = btn

    def _iniciar_mines(self) -> None:
        if self._id_jogador is None:
            return
        try:
            qtd = int(self.combo_minas.get())
            self._sessao_mines = self.apostas.iniciar_mines(self._id_jogador, self.entry_valor.get(), qtd_minas=qtd)
            for idx, btn in self._botoes_mines.items():
                btn.configure(text=f"{idx}", fg_color=COR_ROSA_CLARO, text_color=COR_TEXTO, state="normal")
            self.btn_sacar_mines.configure(state="disabled")
            self.lbl_res_titulo.configure(text="Partida Mines iniciada. Abra casas seguras.", text_color=COR_ROSA)
            self.lbl_res_detalhe.configure(text=f"{qtd} minas escondidas no tabuleiro 5x5.")
            self.on_saldo_alterado()
        except Exception as exc:
            self.lbl_res_titulo.configure(text="Erro", text_color=COR_VERMELHO)
            self.lbl_res_detalhe.configure(text=str(exc))

    def _clicar_mines(self, casa: int) -> None:
        if not self._sessao_mines:
            return
        try:
            r = self.apostas.abrir_casa_mines(self._sessao_mines, casa)
            if r["segura"]:
                self._botoes_mines[casa].configure(text="OK", fg_color=COR_ROSA, text_color=COR_BRANCO, state="disabled")
                self.btn_sacar_mines.configure(state="normal", text=f"Sacar {formatar_moeda(r['premio_potencial'])}")
                self.lbl_res_titulo.configure(
                    text=f"Casa {casa} segura. Multiplicador atual: {r['multiplicador']:.2f}x",
                    text_color=COR_ROSA,
                )
            else:
                for idx, btn in self._botoes_mines.items():
                    btn.configure(state="disabled")
                    if idx in r["minas"]:
                        btn.configure(text="MINA", fg_color=COR_VERMELHO, text_color=COR_BRANCO)
                self.btn_sacar_mines.configure(state="disabled", text="Sacar Premio")
                self._sessao_mines = None
                self.lbl_res_titulo.configure(text=f"Mina na casa {casa}.", text_color=COR_VERMELHO)
                self.lbl_res_detalhe.configure(text="A aposta foi encerrada.")
        except Exception as exc:
            self.lbl_res_detalhe.configure(text=str(exc))

    def _sacar_mines(self) -> None:
        if not self._sessao_mines:
            return
        try:
            r = self.apostas.sacar_mines(self._sessao_mines)
            for idx, btn in self._botoes_mines.items():
                btn.configure(state="disabled")
                if idx in r["minas"]:
                    btn.configure(text="MINA", fg_color=COR_ROSA_CLARO, text_color=COR_VERMELHO)
            self.btn_sacar_mines.configure(state="disabled", text="Sacar Premio")
            self._sessao_mines = None
            self.lbl_res_titulo.configure(
                text=f"Saque Mines: {formatar_moeda(r['premio'])} ({r['multiplicador']:.2f}x)",
                text_color=COR_ROSA,
            )
            self.on_saldo_alterado()
        except Exception as exc:
            self.lbl_res_detalhe.configure(text=str(exc))

    def _ui_blackjack(self, _info) -> None:
        box = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        box.pack(fill="x", padx=18, pady=16)

        self.lbl_bj_banca = ctk.CTkLabel(
            box, text="Banca: -", font=ctk.CTkFont(size=14, weight="bold"), text_color=COR_TEXTO
        )
        self.lbl_bj_banca.pack(anchor="w", pady=(0, 6))

        self.lbl_bj_jogador = ctk.CTkLabel(
            box, text="Suas cartas: -", font=ctk.CTkFont(size=14, weight="bold"), text_color=COR_VERMELHO
        )
        self.lbl_bj_jogador.pack(anchor="w", pady=(0, 12))

        btns = ctk.CTkFrame(box, fg_color="transparent")
        btns.pack(anchor="w")
        self.btn_bj_iniciar = criar_botao_vermelho(btns, text="Nova Mao", command=self._bj_iniciar, width=140)
        self.btn_bj_iniciar.pack(side="left", padx=(0, 8))
        self.btn_bj_hit = criar_botao_suave(btns, text="Pedir Carta", command=self._bj_hit, width=130)
        self.btn_bj_hit.configure(state="disabled")
        self.btn_bj_hit.pack(side="left", padx=4)
        self.btn_bj_stand = criar_botao_rosa(btns, text="Parar", command=self._bj_stand, width=120)
        self.btn_bj_stand.configure(state="disabled")
        self.btn_bj_stand.pack(side="left", padx=4)

    def _bj_iniciar(self) -> None:
        if self._id_jogador is None:
            return
        try:
            self._sessao_bj = self.apostas.iniciar_blackjack(self._id_jogador, self.entry_valor.get())
            est = self.apostas.estado_blackjack(self._sessao_bj)
            self._atualizar_labels_bj(est)
            self.btn_bj_hit.configure(state="normal")
            self.btn_bj_stand.configure(state="normal")
            self.lbl_res_titulo.configure(text="Mao em andamento. Pedir carta ou parar?", text_color=COR_ROSA)
            self.lbl_res_detalhe.configure(text="")
            self.on_saldo_alterado()
        except Exception as exc:
            self.lbl_res_titulo.configure(text="Erro", text_color=COR_VERMELHO)
            self.lbl_res_detalhe.configure(text=str(exc))

    def _bj_hit(self) -> None:
        if not self._sessao_bj:
            return
        est = self.apostas.pedir_carta_blackjack(self._sessao_bj)
        self._atualizar_labels_bj(est)
        if est["encerrada"]:
            self._finalizar_ui_bj(est)

    def _bj_stand(self) -> None:
        if not self._sessao_bj:
            return
        est = self.apostas.parar_blackjack(self._sessao_bj)
        self._atualizar_labels_bj(est)
        self._finalizar_ui_bj(est)

    def _atualizar_labels_bj(self, est: dict) -> None:
        self.lbl_bj_banca.configure(text=f"Banca ({est['pontos_banca']}): {', '.join(est['banca'])}")
        self.lbl_bj_jogador.configure(text=f"Suas cartas ({est['pontos_jogador']}): {', '.join(est['jogador'])}")

    def _finalizar_ui_bj(self, est: dict) -> None:
        self.btn_bj_hit.configure(state="disabled")
        self.btn_bj_stand.configure(state="disabled")
        self._sessao_bj = None
        if est.get("ganhou"):
            self.lbl_res_titulo.configure(
                text=f"{est.get('resultado')} | Premio: {formatar_moeda(est.get('premio'))}",
                text_color=COR_ROSA,
            )
        else:
            self.lbl_res_titulo.configure(text=f"{est.get('resultado')}", text_color=COR_VERMELHO)
        self.on_saldo_alterado()

    def _ui_generico(self, info) -> None:
        box = ctk.CTkFrame(self.card_jogo, fg_color="transparent")
        box.pack(fill="x", padx=18, pady=18)
        for p in info["palpites"]:
            criar_botao_vermelho(box, text=p, command=lambda pal=p: self._jogar_direto(pal)).pack(side="left", padx=6)
