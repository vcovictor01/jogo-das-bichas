"""Tela de Mesas Ao Vivo com cliente TCP, host autoritativo e descoberta UDP."""

from __future__ import annotations

import threading
import tkinter as tk
from typing import Any

import customtkinter as ctk

from services.ao_vivo import AoVivoService
from services.apostas import ApostasService
from ui.tema import (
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


class TelaMesaAoVivo(ctk.CTkFrame):
    """Lobby, apostas e acompanhamento em tempo real de mesas ao vivo (sem emojis)."""

    def __init__(
        self,
        master,
        apostas_service: ApostasService,
        ao_vivo_service: AoVivoService,
        on_saldo_alterado=None,
    ) -> None:
        super().__init__(master, fg_color=COR_FUNDO)
        self.apostas = apostas_service
        self.ao_vivo = ao_vivo_service
        self.on_saldo_alterado = on_saldo_alterado

        self._id_jogador: int | None = None
        self._nome_jogador: str = ""
        self._cliente = None
        self._after_id: str | None = None
        self._jogos_suportados: list[dict[str, Any]] = []
        self._id_jogo_atual: int = 6
        self._palpite_selecionado: str = ""
        self._palpites_botoes: dict[str, ctk.CTkButton] = {}

        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(2, weight=1)

        # --- Barra superior: Host, Descoberta UDP e Conexao TCP ---
        barra = criar_card(self, corner_radius=0)
        barra.grid(row=0, column=0, columnspan=2, sticky="ew", padx=6, pady=(4, 8))
        barra.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            barra,
            text="Mesas Ao Vivo (TCP + UDP)",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 6))

        controles_host = ctk.CTkFrame(barra, fg_color="transparent")
        controles_host.grid(row=0, column=1, sticky="e", padx=16, pady=(12, 6))

        self.combo_jogos = ctk.CTkComboBox(
            controles_host,
            values=["Corrida de Bichos", "Roleta Ao Vivo Brasil", "Bingo da Sorte"],
            width=210,
            height=34,
            corner_radius=17,
            border_color=COR_ROSA,
            fg_color=COR_BRANCO,
            button_color=COR_ROSA,
            text_color=COR_TEXTO,
        )
        self.combo_jogos.set("Corrida de Bichos")
        self.combo_jogos.pack(side="left", padx=(0, 8))

        self.btn_host = criar_botao_vermelho(
            controles_host, text="Hospedar Mesa", command=self._alternar_host, width=140, height=34
        )
        self.btn_host.pack(side="left", padx=4)

        criar_botao_rosa(
            controles_host, text="Buscar na Rede (UDP)", command=self._buscar_udp, width=170, height=34
        ).pack(side="left", padx=4)

        # Linha de conexao manual
        linha_conn = ctk.CTkFrame(barra, fg_color="transparent")
        linha_conn.grid(row=1, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 12))

        ctk.CTkLabel(linha_conn, text="Host:", text_color=COR_TEXTO, font=ctk.CTkFont(size=12, weight="bold")).pack(
            side="left", padx=(0, 4)
        )
        self.entry_host = ctk.CTkEntry(
            linha_conn, width=140, height=32, corner_radius=16, border_color=COR_BORDA_SUAVE, fg_color=COR_BRANCO, text_color=COR_TEXTO
        )
        self.entry_host.insert(0, "127.0.0.1")
        self.entry_host.pack(side="left", padx=(0, 10))

        ctk.CTkLabel(linha_conn, text="Porta TCP:", text_color=COR_TEXTO, font=ctk.CTkFont(size=12, weight="bold")).pack(
            side="left", padx=(0, 4)
        )
        self.entry_porta = ctk.CTkEntry(
            linha_conn, width=80, height=32, corner_radius=16, border_color=COR_BORDA_SUAVE, fg_color=COR_BRANCO, text_color=COR_TEXTO
        )
        self.entry_porta.insert(0, "5050")
        self.entry_porta.pack(side="left", padx=(0, 10))

        self.btn_conectar = criar_botao_suave(
            linha_conn, text="Conectar", command=self._alternar_conexao, width=120, height=32
        )
        self.btn_conectar.pack(side="left", padx=4)

        self.lbl_status_rede = ctk.CTkLabel(
            linha_conn,
            text="Desconectado",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COR_SUBTEXTO,
        )
        self.lbl_status_rede.pack(side="right")

        # --- Faixa de mesas descobertas via UDP ---
        self.frame_descobertas = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_descobertas.grid(row=1, column=0, columnspan=2, sticky="ew", padx=6, pady=(0, 6))

        # --- Coluna esquerda: Sala, participantes e aposta ---
        card_esq = criar_card(self, corner_radius=0)
        card_esq.grid(row=2, column=0, sticky="nsew", padx=(6, 8), pady=(0, 6))
        card_esq.grid_columnconfigure(0, weight=1)

        self.lbl_mesa_titulo = ctk.CTkLabel(
            card_esq,
            text="Nenhuma mesa conectada",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COR_TEXTO,
            anchor="w",
        )
        self.lbl_mesa_titulo.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 2))

        self.lbl_mesa_meta = ctk.CTkLabel(
            card_esq,
            text="Hospede uma mesa ou conecte-se via TCP/UDP.",
            font=ctk.CTkFont(size=12),
            text_color=COR_SUBTEXTO,
            wraplength=420,
            justify="left",
            anchor="w",
        )
        self.lbl_mesa_meta.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))

        self.lbl_fase = ctk.CTkLabel(
            card_esq,
            text="AGUARDANDO",
            fg_color=COR_ROSA_CLARO,
            text_color=COR_TEXTO,
            corner_radius=16,
            height=30,
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.lbl_fase.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 10))

        botoes_mesa = ctk.CTkFrame(card_esq, fg_color="transparent")
        botoes_mesa.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 10))
        botoes_mesa.grid_columnconfigure((0, 1), weight=1)

        self.btn_join = criar_botao_vermelho(
            botoes_mesa, text="Entrar na Mesa", command=self._entrar_mesa, height=36
        )
        self.btn_join.configure(state="disabled")
        self.btn_join.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.btn_leave = criar_botao_suave(
            botoes_mesa, text="Sair da Mesa", command=self._sair_mesa, height=36
        )
        self.btn_leave.configure(state="disabled")
        self.btn_leave.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        # Valor da aposta e palpites
        linha_ap = ctk.CTkFrame(card_esq, fg_color="transparent")
        linha_ap.grid(row=4, column=0, sticky="ew", padx=16, pady=(4, 8))
        ctk.CTkLabel(linha_ap, text="Valor (R$):", text_color=COR_TEXTO, font=ctk.CTkFont(size=12, weight="bold")).pack(
            side="left", padx=(0, 6)
        )
        self.entry_valor = ctk.CTkEntry(
            linha_ap, width=100, height=34, corner_radius=17, border_color=COR_BORDA_SUAVE, fg_color=COR_BRANCO, text_color=COR_TEXTO
        )
        self.entry_valor.insert(0, "5.00")
        self.entry_valor.pack(side="left", padx=(0, 10))

        self.entry_palpite = ctk.CTkEntry(
            linha_ap,
            placeholder_text="Palpite selecionado",
            height=34,
            corner_radius=17,
            border_color=COR_BORDA_SUAVE,
            fg_color=COR_BRANCO,
            text_color=COR_TEXTO,
        )
        self.entry_palpite.pack(side="left", fill="x", expand=True)

        self.frame_palpites = ctk.CTkFrame(card_esq, fg_color="transparent")
        self.frame_palpites.grid(row=5, column=0, sticky="ew", padx=14, pady=(0, 8))
        self.frame_palpites.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.btn_apostar = criar_botao_rosa(
            card_esq, text="Enviar Aposta", command=self._enviar_aposta, height=40
        )
        self.btn_apostar.configure(state="disabled")
        self.btn_apostar.grid(row=6, column=0, sticky="ew", padx=16, pady=(4, 10))

        self.lbl_participantes = ctk.CTkLabel(
            card_esq,
            text="Participantes: -",
            font=ctk.CTkFont(size=12),
            text_color=COR_SUBTEXTO,
            wraplength=420,
            justify="left",
            anchor="w",
        )
        self.lbl_participantes.grid(row=7, column=0, sticky="ew", padx=16, pady=(0, 14))

        # --- Coluna direita: Painel visual da rodada + Log ---
        card_dir = criar_card(self, corner_radius=0)
        card_dir.grid(row=2, column=1, sticky="nsew", padx=(8, 6), pady=(0, 6))
        card_dir.grid_columnconfigure(0, weight=1)
        card_dir.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            card_dir,
            text="Transmissao da Rodada",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))

        self.canvas_ao_vivo = tk.Canvas(card_dir, bg=COR_CARTAO_ALT, height=230, highlightthickness=1, highlightbackground=COR_BORDA_SUAVE)
        self.canvas_ao_vivo.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 10))

        self.lbl_resultado = ctk.CTkLabel(
            card_dir,
            text="Aguardando inicio da rodada.",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COR_VERMELHO,
            anchor="w",
        )
        self.lbl_resultado.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 6))

        self.txt_log = ctk.CTkTextbox(
            card_dir,
            height=110,
            corner_radius=8,
            fg_color=COR_CARTAO_ALT,
            text_color=COR_TEXTO,
            border_width=1,
            border_color=COR_BORDA_SUAVE,
        )
        self.txt_log.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 14))
        self.txt_log.configure(state="disabled")

    def atualizar(self, id_jogador: int, id_jogo: int | None = None, nome_jogador: str = "") -> None:
        self._id_jogador = id_jogador
        if nome_jogador:
            self._nome_jogador = nome_jogador
        jogos = [j for j in self.ao_vivo.listar_mesas_disponiveis() if j.get("suportado")]
        self._jogos_suportados = jogos
        if jogos:
            self.combo_jogos.configure(values=[j["nome"] for j in jogos])
            if id_jogo is not None:
                alvo = next((j for j in jogos if j["id_jogo"] == id_jogo), None)
                if alvo:
                    self._id_jogo_atual = alvo["id_jogo"]
                    self.combo_jogos.set(alvo["nome"])

    def desconectar_silencioso(self) -> None:
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        if self._cliente is not None:
            try:
                self._cliente.desconectar()
            except Exception:
                pass
            self._cliente = None

    def _log(self, texto: str) -> None:
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", texto + "\n")
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    def _alternar_host(self) -> None:
        if self.ao_vivo.host_ativo() is not None:
            self.desconectar_silencioso()
            self.ao_vivo.parar_host()
            self.btn_host.configure(text="Hospedar Mesa")
            self.lbl_status_rede.configure(text="Host encerrado", text_color=COR_SUBTEXTO)
            self._log("Servidor da mesa encerrado.")
            return

        nome_sel = self.combo_jogos.get()
        alvo = next((j for j in self._jogos_suportados if j["nome"] == nome_sel), None)
        id_jogo = alvo["id_jogo"] if alvo else 6
        try:
            porta_txt = self.entry_porta.get().strip()
            porta = int(porta_txt) if porta_txt else None
            dados = self.ao_vivo.iniciar_host(id_jogo=id_jogo, porta_tcp=porta)
            self.btn_host.configure(text="Encerrar Host")
            self.entry_host.delete(0, "end")
            self.entry_host.insert(0, str(dados["host"]))
            self.entry_porta.delete(0, "end")
            self.entry_porta.insert(0, str(dados["tcp_port"]))
            self._log(f"Hospedando {dados['nome_jogo']} em {dados['host']}:{dados['tcp_port']}")
            self._conectar_tcp(str(dados["host"]), int(dados["tcp_port"]))
        except Exception as exc:
            self.lbl_status_rede.configure(text=str(exc), text_color=COR_VERMELHO)

    def _buscar_udp(self) -> None:
        self.lbl_status_rede.configure(text="Buscando mesas UDP...", text_color=COR_ROSA)

        def _worker():
            mesas = self.ao_vivo.descobrir_mesas_rede(timeout_s=1.1)
            self.after(0, lambda m=mesas: self._renderizar_mesas_descobertas(m))

        threading.Thread(target=_worker, daemon=True).start()

    def _renderizar_mesas_descobertas(self, mesas: list[dict[str, Any]]) -> None:
        for w in self.frame_descobertas.winfo_children():
            w.destroy()
        if not mesas:
            self.lbl_status_rede.configure(text="Nenhuma mesa encontrada via UDP.", text_color=COR_SUBTEXTO)
            return

        self.lbl_status_rede.configure(text=f"{len(mesas)} mesa(s) encontrada(s)", text_color=COR_ROSA)
        for m in mesas:
            txt = f"{m['nome_jogo']} ({m['host']}:{m['tcp_port']} | {m['jogadores']}/{m['max_participantes']})"
            criar_botao_suave(
                self.frame_descobertas,
                text=txt,
                command=lambda h=m["host"], p=m["tcp_port"]: self._conectar_tcp(str(h), int(p)),
                height=32,
            ).pack(side="left", padx=4, pady=2)

    def _alternar_conexao(self) -> None:
        if self._cliente is not None:
            self.desconectar_silencioso()
            self.btn_conectar.configure(text="Conectar")
            self.btn_join.configure(state="disabled")
            self.btn_leave.configure(state="disabled")
            self.btn_apostar.configure(state="disabled")
            self.lbl_status_rede.configure(text="Desconectado", text_color=COR_SUBTEXTO)
            return
        try:
            host = self.entry_host.get().strip() or "127.0.0.1"
            porta = int(self.entry_porta.get().strip() or "5050")
            self._conectar_tcp(host, porta)
        except Exception as exc:
            self.lbl_status_rede.configure(text=str(exc), text_color=COR_VERMELHO)

    def _conectar_tcp(self, host: str, porta: int) -> None:
        if self._id_jogador is None:
            return
        self.desconectar_silencioso()
        try:
            self._cliente = self.ao_vivo.conectar(host, porta, self._id_jogador, self._nome_jogador)
            self.btn_conectar.configure(text="Desconectar")
            self.btn_join.configure(state="normal")
            self.lbl_status_rede.configure(text=f"Conectado a {host}:{porta}", text_color=COR_ROSA)
            self._log(f"Conectado ao servidor {host}:{porta}.")
            self._after_id = self.after(60, self._processar_fila)
        except Exception as exc:
            self.lbl_status_rede.configure(text=f"Erro ao conectar: {exc}", text_color=COR_VERMELHO)

    def _entrar_mesa(self) -> None:
        if self._cliente is not None and self._id_jogador is not None:
            self._cliente.enviar_join(self._id_jogador)
            self.btn_leave.configure(state="normal")

    def _sair_mesa(self) -> None:
        if self._cliente is not None:
            self._cliente.enviar_leave()
            self.btn_leave.configure(state="disabled")
            self.btn_apostar.configure(state="disabled")

    def _enviar_aposta(self) -> None:
        if self._cliente is None:
            return
        palpite = self.entry_palpite.get().strip() or self._palpite_selecionado
        valor = self.entry_valor.get().strip()
        if not palpite:
            self.lbl_resultado.configure(text="Escolha ou digite um palpite antes de apostar.", text_color=COR_VERMELHO)
            return
        try:
            self._cliente.enviar_bet(palpite, valor)
        except Exception as exc:
            self.lbl_resultado.configure(text=str(exc), text_color=COR_VERMELHO)

    def _selecionar_palpite(self, palpite: str) -> None:
        self._palpite_selecionado = palpite
        self.entry_palpite.delete(0, "end")
        self.entry_palpite.insert(0, palpite)
        for p, btn in self._palpites_botoes.items():
            if p == palpite:
                btn.configure(fg_color=COR_VERMELHO, text_color=COR_BRANCO)
            else:
                btn.configure(fg_color=COR_ROSA_CLARO, text_color=COR_TEXTO)

    def _montar_palpites(self, palpites: list[str]) -> None:
        atuais = list(self._palpites_botoes.keys())
        if atuais == palpites:
            return
        for w in self.frame_palpites.winfo_children():
            w.destroy()
        self._palpites_botoes.clear()
        for idx, p in enumerate(palpites[:12]):
            btn = criar_botao_suave(
                self.frame_palpites,
                text=p,
                command=lambda pal=p: self._selecionar_palpite(pal),
                height=30,
            )
            btn.grid(row=idx // 4, column=idx % 4, sticky="ew", padx=3, pady=3)
            self._palpites_botoes[p] = btn
        if palpites and not self.entry_palpite.get().strip():
            self._selecionar_palpite(palpites[0])

    def _processar_fila(self) -> None:
        if self._cliente is None:
            return
        for ev in self._cliente.drenar_eventos():
            self._tratar_evento(ev)
        if self._cliente is not None:
            self._after_id = self.after(60, self._processar_fila)

    def _tratar_evento(self, ev: dict[str, Any]) -> None:
        tipo = ev.get("tipo")

        if tipo == "LOBBY":
            self._id_jogo_atual = int(ev.get("id_jogo", self._id_jogo_atual))
            self.lbl_mesa_titulo.configure(text=f"{ev.get('nome_jogo')} ({ev.get('idioma')})")
            self.lbl_mesa_meta.configure(
                text=(
                    f"{ev.get('regras')}\n"
                    f"Transmissao: {ev.get('url_rotulo')}  |  "
                    f"Min aposta: R$ {ev.get('valor_min')}  |  "
                    f"Jogadores: {len(ev.get('participantes', []))}/{ev.get('max_participantes')} (min {ev.get('min_participantes')})"
                )
            )
            fase = str(ev.get("fase", "AGUARDANDO"))
            fase_txt = str(ev.get("fase_texto") or fase)
            tempo = ev.get("tempo_restante", 0)
            sufixo = f" ({tempo}s)" if fase == "APOSTAS_ABERTAS" else ""
            self.lbl_fase.configure(
                text=f"{fase_txt.upper()}{sufixo}",
                fg_color=COR_VERMELHO if fase == "APOSTAS_ABERTAS" else COR_ROSA_CLARO,
                text_color=COR_BRANCO if fase == "APOSTAS_ABERTAS" else COR_TEXTO,
            )
            nomes = [p["nome"] for p in ev.get("participantes", [])]
            self.lbl_participantes.configure(text=f"Na mesa: {', '.join(nomes) if nomes else 'ninguem ainda'}")
            self._montar_palpites(list(ev.get("palpites", [])))

            eu_na_mesa = any(p.get("id_jogador") == self._id_jogador for p in ev.get("participantes", []))
            self.btn_apostar.configure(state="normal" if (eu_na_mesa and fase == "APOSTAS_ABERTAS") else "disabled")
            return

        if tipo == "ROUND_OPEN":
            self._log(f"Rodada #{ev.get('id_rodada')} aberta ({ev.get('tempo_apostas')}s para apostar).")
            self.lbl_resultado.configure(text="Apostas abertas para a nova rodada.", text_color=COR_ROSA)
            self._montar_palpites(list(ev.get("palpites", [])))
            return

        if tipo == "BET_ACK":
            self._log(f"Aposta #{ev.get('id_aposta')} confirmada: {ev.get('palpite')} (R$ {ev.get('valor')}).")
            self.lbl_resultado.configure(text=f"Aposta confirmada em {ev.get('palpite')}.", text_color=COR_ROSA)
            if self.on_saldo_alterado:
                self.on_saldo_alterado()
            return

        if tipo == "BET_REJECT":
            motivo = ev.get("motivo", "Aposta rejeitada.")
            self._log(f"Aposta rejeitada: {motivo}")
            self.lbl_resultado.configure(text=motivo, text_color=COR_VERMELHO)
            return

        if tipo == "TICK":
            self._desenhar_tick(ev)
            return

        if tipo == "RESULT":
            res = ev.get("resultado", "")
            self.lbl_resultado.configure(text=f"Resultado: {res}", text_color=COR_VERMELHO)
            self._log(f"Rodada #{ev.get('id_rodada')} encerrada -> {res}")
            for p in ev.get("premios", []):
                if p.get("id_jogador") == self._id_jogador:
                    premio = float(p.get("premio", 0))
                    if premio > 0:
                        self._log(f"Voce ganhou {formatar_moeda(premio)} em {p.get('palpite')}!")
            if self.on_saldo_alterado:
                self.on_saldo_alterado()
            return

        if tipo == "ERROR":
            msg = ev.get("mensagem", "Erro na mesa.")
            self._log(f"Erro: {msg}")
            self.lbl_resultado.configure(text=msg, text_color=COR_VERMELHO)
            return

        if tipo == "DISCONNECTED":
            self.lbl_status_rede.configure(text="Conexao encerrada pelo servidor.", text_color=COR_VERMELHO)
            self.btn_conectar.configure(text="Conectar")
            self.btn_join.configure(state="disabled")
            self.btn_leave.configure(state="disabled")
            self.btn_apostar.configure(state="disabled")
            self._cliente = None

    def _desenhar_tick(self, ev: dict[str, Any]) -> None:
        c = self.canvas_ao_vivo
        c.delete("all")
        w = max(c.winfo_width(), 420)
        h = max(c.winfo_height(), 210)

        if "posicoes" in ev:
            posicoes: dict[str, int] = ev["posicoes"]
            itens = list(posicoes.items())
            passo_y = (h - 20) / max(1, len(itens))
            for idx, (bicho, pos) in enumerate(itens):
                y = 12 + idx * passo_y
                c.create_text(10, y + 8, text=bicho, anchor="w", fill=COR_TEXTO, font=("Sans", 9, "bold"))
                barra_x0 = 84
                barra_w = max(80, w - 135)
                c.create_rectangle(barra_x0, y + 2, barra_x0 + barra_w, y + 14, fill="#EFEFEF", outline="#CCCCCC")
                fill_w = (max(0, min(100, int(pos))) / 100.0) * barra_w
                cor = COR_VERMELHO if idx % 2 == 0 else COR_ROSA
                c.create_rectangle(barra_x0, y + 2, barra_x0 + fill_w, y + 14, fill=cor, outline="")
                c.create_text(barra_x0 + barra_w + 8, y + 8, text=f"{pos}m", anchor="w", fill=COR_TEXTO, font=("Sans", 9))
            return

        if "numero" in ev:
            num = ev["numero"]
            cor_roleta = str(ev.get("cor", "")).upper()
            bg = COR_VERMELHO if cor_roleta == "VERMELHO" else ("#222222" if cor_roleta == "PRETO" else COR_ROSA)
            c.create_oval(w / 2 - 58, h / 2 - 58, w / 2 + 58, h / 2 + 58, fill=bg, outline=COR_TEXTO, width=3)
            c.create_text(w / 2, h / 2 - 6, text=str(num), fill=COR_BRANCO, font=("Sans", 26, "bold"))
            c.create_text(w / 2, h / 2 + 24, text=cor_roleta, fill=COR_BRANCO, font=("Sans", 10, "bold"))
            return

        if "sorteadas" in ev:
            bolas = ev["sorteadas"]
            atual = ev.get("bola_atual")
            c.create_text(w / 2, 26, text=f"Bola sorteada: {atual}", fill=COR_VERMELHO, font=("Sans", 16, "bold"))
            cols = 6
            for idx, bola in enumerate(bolas):
                col = idx % cols
                row = idx // cols
                cx = 54 + col * ((w - 80) / max(1, cols - 1))
                cy = 76 + row * 56
                fill = COR_VERMELHO if idx == len(bolas) - 1 else COR_ROSA
                c.create_oval(cx - 20, cy - 20, cx + 20, cy + 20, fill=fill, outline=COR_TEXTO, width=2)
                c.create_text(cx, cy, text=str(bola), fill=COR_BRANCO, font=("Sans", 11, "bold"))
