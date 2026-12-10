"""Janela principal e navegacao minimalista inspirada em gui.svg."""

from __future__ import annotations

import customtkinter as ctk

from services.admin import AdminService
from services.ao_vivo import AoVivoService
from services.apostas import ApostasService
from services.cadastro import CadastroService
from services.carteira import CarteiraService
from services.relatorios import RelatoriosService
from ui.telas.admin import TelaAdmin
from ui.telas.carteira import TelaCarteira
from ui.telas.catalogo import TelaCatalogo
from ui.telas.jogar import TelaJogarRNG
from ui.telas.login import TelaLogin
from ui.telas.mesa_ao_vivo import TelaMesaAoVivo
from ui.telas.painel import TelaPainel
from ui.telas.relatorios import TelaRelatorios
from ui.tema import (
    COR_BORDA,
    COR_BRANCO,
    COR_CARTAO,
    COR_FUNDO,
    COR_ROSA,
    COR_ROSA_CLARO,
    COR_ROSA_CLARO_HOVER,
    COR_ROSA_HOVER,
    COR_SUBTEXTO,
    COR_TEXTO,
    COR_VERMELHO,
    COR_VERMELHO_HOVER,
    criar_botao_suave,
    criar_icone_hamburguer,
    formatar_moeda,
)


class CassinoApp(ctk.CTk):
    """Aplicacao desktop CustomTkinter do cassino virtual Jogo das Bichas."""

    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("light")

        self.title("Jogo das Bichas")
        self.geometry("1180x760")
        self.minsize(960, 660)
        self.configure(fg_color=COR_FUNDO)

        # Servicos (ui/ nunca acessa db/ ou games/ diretamente)
        self.cadastro_srv = CadastroService()
        self.carteira_srv = CarteiraService()
        self.apostas_srv = ApostasService()
        self.ao_vivo_srv = AoVivoService()
        self.relatorios_srv = RelatoriosService()
        self.admin_srv = AdminService()

        self.perfil_atual: dict | None = None
        self._tela_login: TelaLogin | None = None
        self._shell: ctk.CTkFrame | None = None
        self._menu_drawer: ctk.CTkFrame | None = None
        self._menu_aberto = False
        self._botoes_nav: dict[str, ctk.CTkButton] = {}
        self._telas: dict[str, ctk.CTkFrame] = {}
        self._destino_atual = "painel"
        self._icone_menu = criar_icone_hamburguer(36, 26)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._mostrar_login()

    def _mostrar_login(self) -> None:
        self._fechar_menu()
        if "ao_vivo" in self._telas:
            self._telas["ao_vivo"].desconectar_silencioso()
        self.ao_vivo_srv.parar_host()
        if self._shell is not None:
            self._shell.destroy()
            self._shell = None
        self.perfil_atual = None
        self._tela_login = TelaLogin(self, self.cadastro_srv, on_login=self._ao_logar)
        self._tela_login.grid(row=0, column=0, sticky="nsew")

    def destroy(self) -> None:
        if "ao_vivo" in self._telas:
            self._telas["ao_vivo"].desconectar_silencioso()
        self.ao_vivo_srv.parar_host()
        super().destroy()

    def _ao_logar(self, perfil: dict) -> None:
        self.perfil_atual = perfil
        if self._tela_login is not None:
            self._tela_login.destroy()
            self._tela_login = None
        self._montar_shell()
        self._atualizar_barra_superior()
        self._navegar("painel")

    def _montar_shell(self) -> None:
        self._shell = ctk.CTkFrame(self, fg_color=COR_FUNDO)
        self._shell.grid(row=0, column=0, sticky="nsew", padx=20, pady=16)
        self._shell.grid_columnconfigure(0, weight=1)
        self._shell.grid_rowconfigure(1, weight=1)

        # Cabecalho limpo inspirado em gui.svg (usuario/saldo a esq, titulo ao centro, menu a dir)
        barra_topo = ctk.CTkFrame(self._shell, fg_color=COR_FUNDO, height=64)
        barra_topo.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        barra_topo.grid_columnconfigure(0, weight=1, uniform="topo")
        barra_topo.grid_columnconfigure(1, weight=1, uniform="topo")
        barra_topo.grid_columnconfigure(2, weight=1, uniform="topo")

        esq = ctk.CTkFrame(barra_topo, fg_color="transparent")
        esq.grid(row=0, column=0, sticky="w")

        self.btn_voltar = criar_botao_suave(
            esq,
            text="Inicio",
            command=lambda: self._navegar("painel"),
            width=76,
            height=32,
        )
        self.btn_voltar.pack(side="left", padx=(0, 8))

        self.lbl_saldo_topo = ctk.CTkLabel(
            esq,
            text="R$ 0,00",
            fg_color=COR_VERMELHO,
            text_color=COR_BRANCO,
            corner_radius=18,
            font=ctk.CTkFont(size=13, weight="bold"),
            padx=14,
            pady=5,
        )
        self.lbl_saldo_topo.pack(side="left", padx=(0, 8))

        self.lbl_usuario_topo = ctk.CTkLabel(
            esq,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COR_SUBTEXTO,
        )
        self.lbl_usuario_topo.pack(side="left")

        ctk.CTkLabel(
            barra_topo,
            text="Jogo das Bichas",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=COR_TEXTO,
        ).grid(row=0, column=1)

        dir_box = ctk.CTkFrame(barra_topo, fg_color="transparent")
        dir_box.grid(row=0, column=2, sticky="e")

        self.btn_menu = ctk.CTkButton(
            dir_box,
            text="",
            image=self._icone_menu,
            command=self._alternar_menu,
            width=48,
            height=40,
            corner_radius=8,
            fg_color=COR_FUNDO,
            hover_color="#D0D0D0",
        )
        self.btn_menu.pack(side="right")

        # Container principal das telas
        self._conteudo = ctk.CTkFrame(self._shell, fg_color=COR_FUNDO)
        self._conteudo.grid(row=1, column=0, sticky="nsew")
        self._conteudo.grid_columnconfigure(0, weight=1)
        self._conteudo.grid_rowconfigure(0, weight=1)

        self._telas = {
            "painel": TelaPainel(
                self._conteudo,
                self.cadastro_srv,
                self.carteira_srv,
                self.relatorios_srv,
                self.apostas_srv,
                on_abrir_jogo=self._abrir_jogo_rng,
                on_ir_para=self._navegar,
            ),
            "catalogo": TelaCatalogo(
                self._conteudo,
                self.apostas_srv,
                on_jogar_rng=self._abrir_jogo_rng,
                on_abrir_ao_vivo=self._abrir_mesa_ao_vivo,
            ),
            "jogar": TelaJogarRNG(
                self._conteudo,
                self.apostas_srv,
                on_saldo_alterado=self._atualizar_barra_superior,
            ),
            "ao_vivo": TelaMesaAoVivo(
                self._conteudo,
                self.apostas_srv,
                self.ao_vivo_srv,
                on_saldo_alterado=self._atualizar_barra_superior,
            ),
            "carteira": TelaCarteira(
                self._conteudo,
                self.carteira_srv,
                on_saldo_alterado=self._atualizar_barra_superior,
            ),
            "relatorios": TelaRelatorios(
                self._conteudo,
                self.apostas_srv,
                self.relatorios_srv,
            ),
        }
        if self.perfil_atual and self.perfil_atual.get("is_admin"):
            self._telas["admin"] = TelaAdmin(
                self._conteudo,
                self.admin_srv,
                self.apostas_srv,
                self.cadastro_srv,
            )

        for frame in self._telas.values():
            frame.grid(row=0, column=0, sticky="nsew")

        self._construir_menu_drawer()

    def _construir_menu_drawer(self) -> None:
        if self._menu_drawer is not None:
            self._menu_drawer.destroy()
        self._menu_drawer = ctk.CTkFrame(
            self,
            fg_color=COR_CARTAO,
            border_color=COR_BORDA,
            border_width=3,
            corner_radius=0,
            width=220,
        )

        itens = [
            ("painel", "Inicio"),
            ("catalogo", "Catalogo"),
            ("jogar", "Jogar RNG"),
            ("ao_vivo", "Ao Vivo"),
            ("carteira", "Carteira"),
            ("relatorios", "Relatorios"),
        ]
        if self.perfil_atual and self.perfil_atual.get("is_admin"):
            itens.append(("admin", "Admin"))

        self._botoes_nav.clear()
        for idx, (chave, rotulo) in enumerate(itens):
            btn = ctk.CTkButton(
                self._menu_drawer,
                text=rotulo,
                height=38,
                corner_radius=19,
                fg_color=COR_ROSA_CLARO,
                hover_color=COR_ROSA_CLARO_HOVER,
                text_color=COR_TEXTO,
                font=ctk.CTkFont(size=13, weight="bold"),
                command=lambda k=chave: self._navegar(k),
            )
            btn.pack(fill="x", padx=14, pady=(14 if idx == 0 else 4, 4))
            self._botoes_nav[chave] = btn

        ctk.CTkButton(
            self._menu_drawer,
            text="Sair",
            height=38,
            corner_radius=19,
            fg_color=COR_ROSA,
            hover_color=COR_ROSA_HOVER,
            text_color=COR_BRANCO,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._mostrar_login,
        ).pack(fill="x", padx=14, pady=(10, 14))

    def _alternar_menu(self) -> None:
        if self._menu_aberto:
            self._fechar_menu()
        elif self._menu_drawer is not None:
            self._menu_drawer.place(relx=1.0, x=-22, y=68, anchor="ne")
            self._menu_drawer.tkraise()
            self._menu_aberto = True

    def _fechar_menu(self) -> None:
        if self._menu_drawer is not None:
            self._menu_drawer.place_forget()
        self._menu_aberto = False

    def _atualizar_barra_superior(self) -> None:
        if not self.perfil_atual:
            return
        id_jog = int(self.perfil_atual["id"])
        saldo = self.carteira_srv.obter_saldo(id_jog)
        primeiro_nome = self.perfil_atual["nome"].split()[0]
        admin_txt = " | Admin" if self.perfil_atual.get("is_admin") else ""
        self.lbl_usuario_topo.configure(text=f"{primeiro_nome}{admin_txt}")
        self.lbl_saldo_topo.configure(text=formatar_moeda(saldo))

    def _navegar(self, destino: str, id_jogo: int | None = None) -> None:
        self._fechar_menu()
        if destino not in self._telas or not self.perfil_atual:
            return
        self._destino_atual = destino
        id_jog = int(self.perfil_atual["id"])

        for k, btn in self._botoes_nav.items():
            if k == destino:
                btn.configure(fg_color=COR_VERMELHO, hover_color=COR_VERMELHO_HOVER, text_color=COR_BRANCO)
            else:
                btn.configure(fg_color=COR_ROSA_CLARO, hover_color=COR_ROSA_CLARO_HOVER, text_color=COR_TEXTO)

        if destino == "painel":
            self.btn_voltar.pack_forget()
        else:
            if not self.btn_voltar.winfo_ismapped():
                self.btn_voltar.pack(side="left", before=self.lbl_saldo_topo, padx=(0, 8))

        tela = self._telas[destino]
        if destino == "painel":
            tela.atualizar(id_jog)
        elif destino == "catalogo":
            tela.atualizar()
        elif destino == "jogar":
            tela.carregar(id_jog, id_jogo=id_jogo)
        elif destino == "ao_vivo":
            tela.atualizar(id_jog, id_jogo=id_jogo, nome_jogador=self.perfil_atual["nome"])
        elif destino == "carteira":
            tela.atualizar(id_jog)
        elif destino == "relatorios":
            tela.atualizar(id_jog)
        elif destino == "admin":
            tela.atualizar()

        tela.tkraise()

    def _abrir_jogo_rng(self, id_jogo: int) -> None:
        self._navegar("jogar", id_jogo=id_jogo)

    def _abrir_mesa_ao_vivo(self, id_jogo: int) -> None:
        self._navegar("ao_vivo", id_jogo=id_jogo)
