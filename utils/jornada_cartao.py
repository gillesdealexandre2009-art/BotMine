"""Cartão da JORNADA VULPUS (PNG 1100x400). Visual limpo e plano: fundo escuro liso, uma cor de destaque, tipografia com hierarquia clara e poucos elementos.

Mostra a sequência, os últimos 7 dias, Shards, Selos de Proteção e o progresso até o próximo marco. Só Pillow; os dados chegam prontos.
"""
from __future__ import annotations

import io
from datetime import date
from typing import Optional

from PIL import Image, ImageDraw

from utils import painel as P

L, A = 1100, 400
TEMAS = {  # (fundo, superfície, destaque)
    "padrao": ((20, 18, 17), (30, 27, 25), (229, 115, 28)),
    "ambar": ((24, 18, 12), (36, 28, 18), (238, 160, 40)),
    "azul": ((14, 18, 26), (22, 28, 40), (92, 150, 224)),
    "verde": ((14, 22, 18), (22, 34, 27), (104, 176, 112)),
}
TEXTO = (240, 235, 226)
SUAVE = (150, 143, 134)
LINHA = (52, 48, 45)
AZUL = (92, 150, 224)
SEMANA = ("SEG", "TER", "QUA", "QUI", "SEX", "SÁB", "DOM")


def _rotulo(d: ImageDraw.ImageDraw, xy: tuple[int, int], texto: str) -> None:
    d.text(xy, texto.upper(), font=P.fonte(15, 700), fill=SUAVE)


def renderizar(
    *, nome: str, sequencia: int, recorde: int, shards: int, protecoes: int, max_protecoes: int, calendario: list[tuple[str, str]], hoje: date,
    proximo: Optional[tuple[int, str]] = None, titulo: str = "", insignia: str = "", tema: str = "padrao", resgatado_hoje: bool = False,
) -> bytes:
    fundo, superficie, cor = TEMAS.get(tema, TEMAS["padrao"])
    img = Image.new("RGB", (L, A), fundo)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((16, 16, L - 16, A - 16), radius=18, fill=superficie, outline=LINHA, width=2)

    # coluna da esquerda: quem é e a sequência
    d.text((52, 44), P.limpar(nome, 24), font=P.fonte(28, 700), fill=TEXTO)
    sub = "  ·  ".join(x for x in (P.limpar(titulo, 28), P.limpar(insignia, 24)) if x)
    d.text((52, 84), sub or "Jornada Vulpus", font=P.fonte(18, 500), fill=SUAVE)
    d.text((52, 150), str(sequencia), font=P.fonte(118, 800), fill=cor if sequencia else SUAVE)
    d.text((56, 284), "dia seguido" if sequencia == 1 else "dias seguidos", font=P.fonte(24, 600), fill=TEXTO)
    d.text((56, 318), f"Recorde: {recorde}", font=P.fonte(18, 500), fill=SUAVE)

    # divisória
    d.line([(400, 48), (400, A - 48)], fill=LINHA, width=2)

    # últimos 7 dias
    _rotulo(d, (440, 46), "Últimos 7 dias")
    x0, passo = 462, 86
    for i, (dia, estado) in enumerate(calendario[-7:]):
        cx = x0 + i * passo
        d.text((cx, 84), SEMANA[date.fromisoformat(dia).weekday()], font=P.fonte(15, 600), fill=SUAVE, anchor="mt")
        cy = 140
        if estado == "resgatou":
            d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=cor)
            d.line([(cx - 9, cy), (cx - 3, cy + 7), (cx + 10, cy - 8)], fill=fundo, width=5, joint="curve")
        elif estado == "protegido":
            d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=AZUL)
            d.polygon([(cx - 9, cy - 10), (cx + 9, cy - 10), (cx + 9, cy + 1), (cx, cy + 12), (cx - 9, cy + 1)], fill=fundo)
        elif estado == "hoje":
            d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), outline=cor, width=3)
        else:
            d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), outline=LINHA, width=3)

    # números
    d.line([(440, 200), (L - 52, 200)], fill=LINHA, width=2)
    _rotulo(d, (440, 222), "Shards")
    d.text((440, 246), f"{shards:,}".replace(",", "."), font=P.fonte(46, 800), fill=TEXTO)
    _rotulo(d, (700, 222), "Selos de Proteção")
    d.text((700, 246), f"{protecoes} / {max_protecoes}", font=P.fonte(46, 800), fill=AZUL if protecoes else SUAVE)

    # próximo marco
    if proximo:
        dia_m, nome_m = proximo
        falta = max(0, dia_m - sequencia)
        _rotulo(d, (440, 318), f"Próximo marco: {P.limpar(nome_m, 26)}")
        d.rounded_rectangle((440, 346, L - 52, 356), radius=5, fill=LINHA)
        frac = min(1.0, sequencia / dia_m) if dia_m else 1.0
        if frac > 0:
            d.rounded_rectangle((440, 346, 440 + max(10, int((L - 52 - 440) * frac)), 356), radius=5, fill=cor)
        d.text((L - 52, 318), f"faltam {falta} dia{'s' if falta != 1 else ''}", font=P.fonte(15, 600), fill=SUAVE, anchor="ra")
    else:
        _rotulo(d, (440, 330), "Todos os marcos conquistados")
    if resgatado_hoje:
        d.rounded_rectangle((52, 342, 208, 370), radius=14, fill=cor)
        d.text((130, 356), "Resgatado hoje", font=P.fonte(15, 700), fill=fundo, anchor="mm")
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()
