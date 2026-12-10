"""Paleta minimalista vermelho e rosa, botoes solidos e helpers visuais (ref. gui.svg)."""

from __future__ import annotations

from decimal import Decimal
from tkinter import ttk

import customtkinter as ctk
from PIL import Image, ImageDraw

# Paleta simples inspirada em gui.svg com elementos vermelho e rosa
COR_FUNDO = "#E1E1E1"
COR_FUNDO_BARRA = "#E1E1E1"
COR_CARTAO = "#FFFFFF"
COR_CARTAO_ALT = "#FDF2F4"
COR_BORDA = "#111111"
COR_BORDA_SUAVE = "#E6B8C3"

COR_VERMELHO = "#D62839"
COR_VERMELHO_HOVER = "#B21E2C"
COR_ROSA = "#E85D88"
COR_ROSA_HOVER = "#C9436D"
COR_ROSA_CLARO = "#FADCE6"
COR_ROSA_CLARO_HOVER = "#F4B8CB"

# Aliases semanticos para manter consistencia entre telas
COR_PRIMARIA = COR_VERMELHO
COR_PRIMARIA_HOVER = COR_VERMELHO_HOVER
COR_MENTA = COR_ROSA
COR_MENTA_HOVER = COR_ROSA_HOVER
COR_SUAVE = COR_ROSA_CLARO
COR_SUAVE_HOVER = COR_ROSA_CLARO_HOVER

COR_TEXTO = "#111111"
COR_SUBTEXTO = "#4F4F4F"
COR_BRANCO = "#FFFFFF"


def formatar_moeda(valor: Decimal | int | float | None) -> str:
    """Formata valor monetario no padrao brasileiro (R$ 1.234,56)."""
    if valor is None:
        return "R$ 0,00"
    dec = valor if isinstance(valor, Decimal) else Decimal(str(valor))
    s = f"{dec:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def gerar_fundo_aero(largura: int = 1280, altura: int = 800) -> ctk.CTkImage:
    """Gera fundo plano neutro (#E1E1E1) conforme gui.svg."""
    img = Image.new("RGB", (largura, altura), (225, 225, 225))
    return ctk.CTkImage(light_image=img, dark_image=img, size=(largura, altura))


def criar_icone_hamburguer(largura: int = 38, altura: int = 30) -> ctk.CTkImage:
    """Desenha icone de menu com tres barras horizontais solidas (sem emoji)."""
    escala = 2
    w, h = largura * escala, altura * escala
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    barra_h = 8
    espaco = (h - 3 * barra_h) // 2
    for i in range(3):
        y0 = i * (barra_h + espaco)
        draw.rounded_rectangle((2, y0, w - 2, y0 + barra_h), radius=4, fill=(17, 17, 17, 255))
    return ctk.CTkImage(light_image=img, dark_image=img, size=(largura, altura))


def criar_card(
    master,
    corner_radius: int = 0,
    fg_color: str = COR_CARTAO,
    border_color: str = COR_BORDA,
    border_width: int = 3,
    **kwargs,
) -> ctk.CTkFrame:
    """Quadro branco limpo com borda solida preta inspirado em gui.svg."""
    return ctk.CTkFrame(
        master,
        fg_color=fg_color,
        border_color=border_color,
        border_width=border_width,
        corner_radius=corner_radius,
        **kwargs,
    )


def criar_subcard(master, corner_radius: int = 12, fg_color: str = COR_CARTAO_ALT, **kwargs) -> ctk.CTkFrame:
    """Bloco interno suave com borda rosa discreta."""
    return ctk.CTkFrame(
        master,
        fg_color=fg_color,
        border_color=COR_BORDA_SUAVE,
        border_width=1,
        corner_radius=corner_radius,
        **kwargs,
    )


def criar_botao_vermelho(
    master,
    text: str,
    command=None,
    width: int = 150,
    height: int = 40,
    **kwargs,
) -> ctk.CTkButton:
    """Botao pilula em vermelho solido para acoes principais."""
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=22,
        fg_color=COR_VERMELHO,
        hover_color=COR_VERMELHO_HOVER,
        text_color=COR_BRANCO,
        border_width=0,
        font=ctk.CTkFont(size=13, weight="bold"),
        **kwargs,
    )


def criar_botao_rosa(
    master,
    text: str,
    command=None,
    width: int = 150,
    height: int = 40,
    **kwargs,
) -> ctk.CTkButton:
    """Botao pilula em rosa solido para acoes secundarias."""
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=22,
        fg_color=COR_ROSA,
        hover_color=COR_ROSA_HOVER,
        text_color=COR_BRANCO,
        border_width=0,
        font=ctk.CTkFont(size=13, weight="bold"),
        **kwargs,
    )


def criar_botao_suave(
    master,
    text: str,
    command=None,
    width: int = 130,
    height: int = 36,
    **kwargs,
) -> ctk.CTkButton:
    """Botao pilula em rosa claro solido para filtros, chips e opcoes."""
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=20,
        fg_color=COR_ROSA_CLARO,
        hover_color=COR_ROSA_CLARO_HOVER,
        text_color=COR_TEXTO,
        border_width=0,
        font=ctk.CTkFont(size=12, weight="bold"),
        **kwargs,
    )


def criar_botao_branco(
    master,
    text: str,
    command=None,
    width: int = 180,
    height: int = 40,
    **kwargs,
) -> ctk.CTkButton:
    """Botao pilula branco solido inspirado nos controles centrais de gui.svg."""
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=22,
        fg_color=COR_BRANCO,
        hover_color=COR_ROSA_CLARO,
        text_color=COR_TEXTO,
        border_width=0,
        font=ctk.CTkFont(size=13, weight="bold"),
        **kwargs,
    )


# Aliases para compatibilidade de chamadas existentes
criar_botao_aero = criar_botao_vermelho
criar_botao_menta = criar_botao_rosa


def configurar_estilo_treeview() -> None:
    """Estiliza ttk.Treeview com fundo branco, cabecalho rosa claro e selecao rosa."""
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure(
        "Aero.Treeview",
        background=COR_BRANCO,
        foreground=COR_TEXTO,
        fieldbackground=COR_BRANCO,
        rowheight=30,
        borderwidth=0,
        font=("Sans", 10),
    )
    style.configure(
        "Aero.Treeview.Heading",
        background=COR_ROSA_CLARO,
        foreground=COR_TEXTO,
        relief="flat",
        font=("Sans", 10, "bold"),
        padding=(8, 6),
    )
    style.map(
        "Aero.Treeview",
        background=[("selected", COR_ROSA_CLARO_HOVER)],
        foreground=[("selected", COR_TEXTO)],
    )
