"""Renderização do cartão visual de perfil da Kiza.

O template é uma imagem estática; todos os dados pessoais e o avatar são
renderizados em tempo de execução. Não acessa o banco nem depende do Discord.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any, Optional

from PIL import Image, ImageDraw, ImageFont, ImageOps

RAIZ = Path(__file__).resolve().parents[1]
CAMINHO_TEMPLATE = RAIZ / "assets" / "perfil_kiza_template.png"
CAMINHO_FONTE = RAIZ / "assets" / "fonts" / "Fredoka.ttf"

LARGURA = 1672
ALTURA = 941
COR_TEXTO = (244, 239, 255, 255)
COR_SECUNDARIA = (192, 174, 240, 255)
COR_DESTAQUE = (183, 126, 255, 255)
FUNDO_PAINEL = (10, 8, 28, 235)


def _fonte(tamanho: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype(str(CAMINHO_FONTE), tamanho)
    except OSError:
        return ImageFont.load_default()


def _ajustar_fonte(
    desenho: ImageDraw.ImageDraw,
    texto: str,
    largura_maxima: int,
    tamanho: int,
    minimo: int = 18,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    atual = tamanho
    while atual > minimo:
        fonte = _fonte(atual)
        if desenho.textbbox((0, 0), texto, font=fonte)[2] <= largura_maxima:
            return fonte
        atual -= 1
    return _fonte(minimo)


def _limpar(texto: Any, limite: int = 64) -> str:
    """Remove controles e limita texto dinâmico para não estourar o cartão."""
    valor = " ".join(str(texto or "").replace("\n", " ").split())
    return "".join(ch for ch in valor if ch.isprintable())[:limite]


def _texto_centralizado(
    desenho: ImageDraw.ImageDraw,
    centro: tuple[int, int],
    texto: str,
    fonte: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    cor: tuple[int, int, int, int] = COR_TEXTO,
) -> None:
    desenho.text(centro, texto, font=fonte, fill=cor, anchor="mm", stroke_width=0)


def _colar_avatar(imagem: Image.Image, avatar_bytes: Optional[bytes], nome: str) -> None:
    """Coloca o avatar no espaço circular do template; usa iniciais se falhar."""
    diametro = 286
    x, y = 111, 106
    avatar: Optional[Image.Image] = None

    if avatar_bytes:
        try:
            avatar = Image.open(BytesIO(avatar_bytes)).convert("RGBA")
            avatar = ImageOps.fit(avatar, (diametro, diametro), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        except (OSError, ValueError):
            avatar = None

    mascara = Image.new("L", (diametro, diametro), 0)
    ImageDraw.Draw(mascara).ellipse((1, 1, diametro - 2, diametro - 2), fill=255)

    if avatar is None:
        avatar = Image.new("RGBA", (diametro, diametro), (23, 15, 48, 255))
        partes = ["".join(ch for ch in parte if ch.isalnum()) for parte in nome.split()]
        iniciais = "".join(parte[0] for parte in partes if parte)[:2].upper() or "K"
        d = ImageDraw.Draw(avatar)
        d.text((diametro // 2, diametro // 2), iniciais, font=_fonte(76), fill=COR_SECUNDARIA, anchor="mm")

    imagem.paste(avatar, (x, y), mascara)
    desenho = ImageDraw.Draw(imagem)
    desenho.ellipse((x - 3, y - 3, x + diametro + 3, y + diametro + 3), outline=(193, 142, 255, 245), width=5)


def renderizar_cartao_perfil(
    *,
    nome: str,
    titulo: str,
    saldo: int,
    nivel: int,
    xp_total: int,
    sequencia: int,
    duelo: Optional[dict[str, Any]] = None,
    dupla: Optional[str] = None,
    pvp: Optional[dict[str, Any]] = None,
    avatar_bytes: Optional[bytes] = None,
) -> bytes:
    """Gera o cartão PNG completo a partir dos dados já consultados pelo cog."""
    if not CAMINHO_TEMPLATE.is_file():
        raise FileNotFoundError(f"Template do perfil não encontrado: {CAMINHO_TEMPLATE}")

    imagem = Image.open(CAMINHO_TEMPLATE).convert("RGBA")
    if imagem.size != (LARGURA, ALTURA):
        imagem = imagem.resize((LARGURA, ALTURA), Image.Resampling.LANCZOS)

    nome = _limpar(nome, 32) or "Membro da toca"
    titulo = _limpar(titulo, 42) or "Visitante da toca"
    _colar_avatar(imagem, avatar_bytes, nome)

    desenho = ImageDraw.Draw(imagem, "RGBA")

    # Cabeçalho: substitui o texto demonstrativo do template por dados reais.
    desenho.rounded_rectangle((468, 205, 1211, 431), radius=25, fill=FUNDO_PAINEL, outline=(145, 94, 235, 150), width=2)
    fonte_nome = _ajustar_fonte(desenho, nome, 670, 57, 29)
    desenho.text((505, 266), nome, font=fonte_nome, fill=COR_TEXTO, anchor="lm")
    desenho.line((505, 319, 1165, 319), fill=(145, 103, 226, 220), width=3)
    fonte_titulo = _ajustar_fonte(desenho, titulo, 640, 34, 22)
    desenho.text((507, 370), titulo, font=fonte_titulo, fill=COR_SECUNDARIA, anchor="lm")

    # Valores das quatro estatísticas. As caixas discretas cobrem os "---" do modelo.
    caixas = (
        ((140, 552, 397, 613), (269, 582), f"{max(0, int(saldo)):,}".replace(",", ".")),
        ((535, 552, 752, 613), (644, 582), str(max(0, int(nivel)))),
        ((900, 552, 1112, 613), (1006, 582), f"{max(0, int(xp_total)):,}".replace(",", ".")),
        ((1273, 552, 1567, 613), (1420, 582), f"{max(0, int(sequencia))} {'dia' if int(sequencia) == 1 else 'dias'}"),
    )
    for caixa, centro, valor in caixas:
        desenho.rounded_rectangle(caixa, radius=16, fill=(12, 9, 31, 228), outline=(141, 99, 221, 105), width=2)
        fonte = _ajustar_fonte(desenho, valor, caixa[2] - caixa[0] - 24, 34, 21)
        _texto_centralizado(desenho, centro, valor, fonte, COR_TEXTO)

    # Duelos: mantém o painel no cartão, mesmo para quem ainda não vinculou o Minecraft.
    desenho.rounded_rectangle((105, 730, 411, 790), radius=14, fill=(12, 9, 31, 228), outline=(141, 99, 221, 105), width=2)
    if duelo:
        div = _limpar(duelo.get("divisao", ""), 14) or "Sem divisão"
        elo = max(0, int(duelo.get("elo", 0)))
        vitorias = max(0, int(duelo.get("v", 0)))
        derrotas = max(0, int(duelo.get("d", 0)))
        linha_duelo = f"{div} · {elo} ELO · {vitorias}V/{derrotas}D"
    else:
        linha_duelo = "Sem partidas registradas"
    fonte_duelo = _ajustar_fonte(desenho, linha_duelo, 280, 25, 17)
    _texto_centralizado(desenho, (258, 760), linha_duelo, fonte_duelo, COR_SECUNDARIA)

    # Área livre: dados que antes apareciam como campos opcionais do embed antigo.
    desenho.rounded_rectangle((486, 669, 1237, 787), radius=17, fill=(11, 8, 29, 205), outline=(126, 87, 211, 95), width=2)
    desenho.text((516, 695), "DETALHES DA TOCA", font=_fonte(24), fill=COR_DESTAQUE, anchor="lm")
    texto_dupla = f"Dupla de toca: {_limpar(dupla, 36)}" if dupla else "Dupla de toca: ainda sem par"
    if pvp is not None:
        texto_pvp = f"PvP: {max(0, int(pvp.get('kills', 0)))} abates · {max(0, int(pvp.get('mortes', 0)))} mortes"
    else:
        texto_pvp = "PvP: sem registros disponíveis"
    desenho.text((516, 730), _limpar(texto_dupla, 54), font=_ajustar_fonte(desenho, texto_dupla, 690, 23, 17), fill=COR_TEXTO, anchor="lm")
    desenho.text((516, 765), _limpar(texto_pvp, 54), font=_ajustar_fonte(desenho, texto_pvp, 690, 23, 17), fill=COR_SECUNDARIA, anchor="lm")

    saida = BytesIO()
    imagem.convert("RGB").save(saida, format="PNG", optimize=False, compress_level=5)
    return saida.getvalue()
