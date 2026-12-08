"""Skins de Minecraft enviadas pelas pessoas (THE THREE CROWNS): valida e normaliza para um PNG 64x64 limpo.

Nunca confia no arquivo: confere o tamanho ANTES de decodificar, aceita só PNG estático 64x64 ou 64x32 (antiga), e regrava do zero
(sem metadados). A skin antiga 64x32 é convertida para 64x64 como o jogo faz (braço e perna esquerdos espelham os direitos)."""
from __future__ import annotations

import io
from typing import Optional

from PIL import Image

MAX_BYTES = 200 * 1024
TAMANHOS = {(64, 64), (64, 32)}
# (sx, sy, dx, dy, w, h): cópias espelhadas da conversão 64x32 -> 64x64 (perna e braço esquerdos)
_LEGADO = (
    (4, 16, 16, 48, 4, 4), (8, 16, 24, 48, 4, 4), (0, 20, 24, 52, 4, 12), (4, 20, 20, 52, 4, 12), (8, 20, 16, 52, 4, 12), (12, 20, 28, 52, 4, 12),
    (44, 16, 36, 48, 4, 4), (48, 16, 40, 48, 4, 4), (40, 20, 40, 52, 4, 12), (44, 20, 36, 52, 4, 12), (48, 20, 32, 52, 4, 12), (52, 20, 44, 52, 4, 12),
)


def normalizar_skin(dados: bytes) -> Optional[bytes]:
    """PNG 64x64 regravado, ou None se o arquivo não é uma skin válida."""
    if not dados or len(dados) > MAX_BYTES or not dados.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    try:
        img = Image.open(io.BytesIO(dados))
        if img.format != "PNG" or img.size not in TAMANHOS or getattr(img, "n_frames", 1) > 1:
            return None
        img = img.convert("RGBA")
        if img.size == (64, 32):
            nova = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            nova.paste(img, (0, 0))
            for sx, sy, dx, dy, w, h in _LEGADO:
                nova.paste(img.crop((sx, sy, sx + w, sy + h)).transpose(Image.FLIP_LEFT_RIGHT), (dx, dy))
            img = nova
        saida = io.BytesIO()
        img.save(saida, format="PNG", optimize=True)
        return saida.getvalue()
    except Exception:
        return None
