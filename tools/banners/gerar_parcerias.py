"""Imagens do sistema de parcerias (infográficos dos canais #parcerias, #pedir-parceria e #requisitos), no estilo dos painéis da Kiza.
   python tools/banners/gerar_parcerias.py
Saída em assets/banners/: parcerias_modalidades.webp, parcerias_passos.webp, requisitos_tabela.webp.
Os números dos requisitos vêm de tools/banners/parcerias_requisitos.json (mantenha igual a config.AJUSTES; ao mudar, rode de novo)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from utils import painel as P  # noqa: E402

SAIDA = RAIZ / "assets" / "banners"
REQ = json.loads((Path(__file__).with_name("parcerias_requisitos.json")).read_text(encoding="utf-8"))
W = 1500


def quebrar(d: ImageDraw.ImageDraw, texto: str, f, largura: int) -> list[str]:
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = f"{atual} {palavra}".strip()
        if d.textlength(teste, font=f) <= largura:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def salvar(img: Image.Image, nome: str) -> None:
    img.convert("RGB").save(SAIDA / f"{nome}.webp", quality=90, method=6)
    print(nome, img.size)


def cabecalho(img: Image.Image, titulo: str, sub: str = "") -> None:
    d = ImageDraw.Draw(img)
    P.selo(img, W - 48, 22)
    P.escrever(d, (64, 92), titulo, P.ajustar(d, titulo, 1000, 84, 40, 600), P.CREME, "ls", 6, P.CONTORNO, sombra=6)
    if sub:
        P.escrever(d, (68, 128), sub, P.fonte(30, 500), P.BRASA, "lm", 4, P.CONTORNO)


def modalidades() -> None:
    H = 700
    img = P.base(W, H, None, semente=41)
    cabecalho(img, "Duas formas de parceria", "")
    colunas = (
        (50, "pergaminho", "Parceria Normal", "pontual e simples", [
            "Registro da parceria na Vulpus",
            "Mensagem oficial pronta para divulgar",
            "Cada comunidade divulga por conta própria",
            "Sem divulgação recorrente da Kiza",
            "A Kiza pode ficar no servidor, se vocês quiserem",
        ]),
        (770, "estrela", "Mega Parceria", f"vagas limitadas: {REQ['teto_mega']}", [
            "A Kiza divulga os dois servidores, de vez em quando",
            "Página do parceiro no site da Vulpus",
            "Convite próprio e relatório mensal de entradas",
            "Seu servidor no mural de parceiros",
            "Aprovada por uma pessoa da equipe, sempre",
        ]),
    )
    for x0, ic, nome, nota, itens in colunas:
        x1 = x0 + 680
        ix0, iy0, ix1, iy1 = P.folha(img, (x0, 168, x1, 670), 51 + x0, True)
        d = ImageDraw.Draw(img)
        P.medalhao(img, ic, (ix0 + 46, iy0 + 50), 88)
        P.escrever(d, (ix0 + 110, iy0 + 30), nome, P.fonte(46, 600), P.TINTA, "lm")
        P.escrever(d, (ix0 + 110, iy0 + 72), nota, P.fonte(26, 500), P.LARANJA, "lm")
        d.line((ix0, iy0 + 112, ix1, iy0 + 112), fill=(150, 105, 55, 170), width=3)
        y = iy0 + 140
        for item in itens:
            d.ellipse((ix0 + 4, y + 12, ix0 + 20, y + 28), fill=P.LARANJA, outline=P.CONTORNO, width=3)
            f = P.fonte(28, 500)
            for linha in quebrar(d, item, f, ix1 - ix0 - 50):
                P.escrever(d, (ix0 + 38, y + 20), linha, f, P.TINTA, "lm")
                y += 34
            y += 14
    P.trilho(img, H - 20, 20)
    salvar(img, "parcerias_modalidades")


def passos() -> None:
    H = 620
    img = P.base(W, H, None, semente=43)
    cabecalho(img, "Como funciona", "")
    passos_ = [
        ("pergaminho", "Abra o pedido", "pelo botão do canal #pedir-parceria"),
        ("bussola", "A equipe analisa", "confere os requisitos e gera um código"),
        ("raposa", "Convide a Kiza", "e use o código no seu servidor"),
        ("ouro", "Aprovação", "uma pessoa da equipe decide, sempre"),
        ("fogueira", "Tudo ativo", "o que a modalidade prevê começa a valer"),
    ]
    largura = (W - 100) // 5
    d = ImageDraw.Draw(img)
    # corda ligando os passos
    d.line((90, 300, W - 90, 300), fill=(215, 190, 150, 255), width=6)
    for i, (ic, titulo, texto) in enumerate(passos_):
        cx = 50 + largura * i + largura // 2
        x0, y0, x1, y1 = P.folha(img, (cx - largura // 2 + 8, 200, cx + largura // 2 - 8, 580), 60 + i, True)
        d = ImageDraw.Draw(img)
        # ficha numerada, pregada na corda
        d.ellipse((cx - 30, 268, cx + 30, 328), fill=P.LARANJA, outline=P.CONTORNO, width=6)
        P.escrever(d, (cx, 298), str(i + 1), P.fonte(40, 600), P.CREME, "mm", 3, P.CONTORNO)
        P.medalhao(img, ic, (cx, y0 + 84), 100)
        P.escrever(d, (cx, y0 + 168), titulo, P.ajustar(d, titulo, x1 - x0, 34, 22, 600), P.TINTA, "mm")
        f = P.fonte(24, 500)
        yy = y0 + 218
        for linha in quebrar(d, texto, f, x1 - x0 - 4):
            P.escrever(d, (cx, yy), linha, f, P.TINTA_SUAVE, "mm")
            yy += 30
    P.trilho(img, H - 20, 20)
    salvar(img, "parcerias_passos")


def requisitos() -> None:
    H = 830
    img = P.base(W, H, None, semente=47)
    cabecalho(img, "Requisitos", "a equipe decide em cima disso")
    x0, y0, x1, y1 = P.folha(img, (50, 168, W - 50, 600), 71, True)
    d = ImageDraw.Draw(img)
    cx_normal, cx_mega = x0 + 780, x0 + 1090
    P.escrever(d, (cx_normal, y0 + 22), "Normal", P.fonte(36, 600), P.TINTA, "mm")
    P.escrever(d, (cx_mega, y0 + 22), "Mega", P.fonte(36, 600), P.LARANJA, "mm")
    d.line((x0, y0 + 56, x1, y0 + 56), fill=(150, 105, 55, 170), width=3)
    linhas = [
        ("Membros", f"{REQ['normal']['membros']}+", f"{REQ['mega']['membros']}+"),
        ("Tempo de servidor", f"{REQ['normal']['dias']}+ dias", f"{REQ['mega']['dias']}+ dias"),
        ("Convite permanente", "sim", "sim"),
        ("Equipe ativa", "não exigida", "sim"),
        ("Idioma", "português (BR)", "português (BR)"),
    ]
    y = y0 + 84
    for i, (rot, a, b) in enumerate(linhas):
        if i % 2 == 0:
            faixa = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(faixa).rectangle((x0 - 10, y - 8, x1 + 10, y + 52), fill=(170, 120, 64, 30))
            img.alpha_composite(faixa)
            d = ImageDraw.Draw(img)
        P.escrever(d, (x0 + 6, y + 22), rot, P.fonte(32, 500), P.TINTA, "lm")
        P.escrever(d, (cx_normal, y + 22), a, P.fonte(32, 600), P.TINTA, "mm")
        P.escrever(d, (cx_mega, y + 22), b, P.fonte(32, 600), P.TINTA, "mm")
        y += 64
    # vetos
    tx0, ty0, tx1, ty1 = 50, 628, W - 50, 770
    P.tabua(img, (tx0, ty0, tx1, ty1), 9)
    d = ImageDraw.Draw(img)
    P.escrever(d, (tx0 + 40, ty0 + 36), "Não entram", P.fonte(34, 600), P.BRASA, "lm", 4, P.CONTORNO)
    texto = "conteúdo adulto  ·  golpe  ·  discurso de ódio  ·  raid  ·  servidor que não seja em português do Brasil"
    f = P.ajustar(d, texto, tx1 - tx0 - 80, 30, 18, 500)
    P.escrever(d, (tx0 + 40, ty0 + 96), texto, f, P.CREME, "lm", 3, P.CONTORNO)
    P.trilho(img, H - 20, 20)
    salvar(img, "requisitos_tabela")


if __name__ == "__main__":
    modalidades()
    passos()
    requisitos()
