"""Validação e armazenamento das mídias das páginas (imagem, GIF, vídeo, áudio, fonte, cursor). Regras puras: nada de rede nem de Discord.

Nada que o navegador mandou é confiável: o tipo vem dos PRIMEIROS BYTES do arquivo (não do nome nem do Content-Type), o tamanho é limitado por tipo e
por pessoa, imagens e GIFs são reabertos e regravados com o Pillow (tira metadados e qualquer carga estranha) e o servidor devolve cada arquivo com um
Content-Type FIXO, `nosniff` e uma política de conteúdo que não executa nada.
"""
from __future__ import annotations

import io
import re
import secrets
from pathlib import Path
from typing import Any

TIPOS = ("imagem", "gif", "video", "audio", "fonte", "cursor")
LIMITE_BYTES = {"imagem": 3 * 1024 * 1024, "gif": 5 * 1024 * 1024, "video": 12 * 1024 * 1024, "audio": 8 * 1024 * 1024, "fonte": 1024 * 1024, "cursor": 128 * 1024}
LIMITE_TOTAL_POR_PESSOA = 60 * 1024 * 1024
MAX_ARQUIVOS_POR_PESSOA = 80
LADO_MAX = {"imagem": 2000, "gif": 600, "cursor": 128}
ROTULO = {"imagem": "imagem", "gif": "GIF", "video": "vídeo", "audio": "áudio", "fonte": "fonte", "cursor": "cursor"}
MIME_FIXO = {"webp": "image/webp", "gif": "image/gif", "mp4": "video/mp4", "webm": "video/webm", "mp3": "audio/mpeg", "ogg": "audio/ogg", "wav": "audio/wav", "m4a": "audio/mp4",
             "woff2": "font/woff2", "woff": "font/woff", "ttf": "font/ttf", "otf": "font/otf"}
_ID = re.compile(r"^[0-9a-f]{24}$")
_PASTA = re.compile(r"^[\wÀ-ÿ \-]{0,30}$")


class MidiaInvalida(ValueError):
    """Mensagem para o usuário em str(erro)."""


def novo_id() -> str:
    return secrets.token_hex(12)


def id_valido(valor: Any) -> bool:
    return isinstance(valor, str) and bool(_ID.match(valor))


def pasta_valida(valor: Any) -> str:
    v = " ".join(str(valor or "").split())
    return v if _PASTA.match(v) else ""


def nome_limpo(valor: Any) -> str:
    base = str(valor or "arquivo").replace("\\", "/").split("/")[-1]
    base = re.sub(r"[\x00-\x1f<>\"|?*]", "", base).strip()
    return (base or "arquivo")[:60]


def detectar(cabeca: bytes) -> str:
    """Formato pelos primeiros bytes: png/jpeg/gif/webp (imagem), mp4/webm, mp3/ogg/wav/m4a, woff2/woff/ttf/otf. '' se não reconhece."""
    c = cabeca
    if c.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if c.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if c.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if c[:4] == b"RIFF" and c[8:12] == b"WEBP":
        return "webp"
    if c[:4] == b"RIFF" and c[8:12] == b"WAVE":
        return "wav"
    if c[4:8] == b"ftyp":
        marca = c[8:12]
        return "m4a" if marca in (b"M4A ", b"M4B ") else "mp4"
    if c.startswith(b"\x1a\x45\xdf\xa3"):
        return "webm"
    if c.startswith(b"OggS"):
        return "ogg"
    if c.startswith(b"ID3") or (len(c) > 2 and c[0] == 0xFF and (c[1] & 0xE0) == 0xE0):
        return "mp3"
    if c.startswith(b"wOF2"):
        return "woff2"
    if c.startswith(b"wOFF"):
        return "woff"
    if c.startswith(b"\x00\x01\x00\x00") or c.startswith(b"true"):
        return "ttf"
    if c.startswith(b"OTTO"):
        return "otf"
    return ""


def _imagem(bruto: bytes, tipo: str) -> tuple[str, bytes, int, int]:
    from PIL import Image, UnidentifiedImageError

    Image.MAX_IMAGE_PIXELS = 40_000_000
    try:
        im = Image.open(io.BytesIO(bruto))
        formato = (im.format or "").upper()
        quadros = getattr(im, "n_frames", 1)
        im.load()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise MidiaInvalida("Não consegui abrir essa imagem. Ela está corrompida?")
    if im.width < 16 or im.height < 16:
        raise MidiaInvalida("A imagem é pequena demais (mínimo 16 px).")
    if tipo == "gif":
        if formato != "GIF":
            raise MidiaInvalida("Esse arquivo não é um GIF.")
        if quadros > 300:
            raise MidiaInvalida("O GIF tem quadros demais (máximo 300).")
        lado = LADO_MAX["gif"]
        quadros_img, duracoes = [], []
        for i in range(quadros):
            im.seek(i)
            q = im.convert("RGBA")
            if max(q.size) > lado:
                q.thumbnail((lado, lado), Image.LANCZOS)
            quadros_img.append(q)
            duracoes.append(int(im.info.get("duration", 80) or 80))
        saida = io.BytesIO()
        quadros_img[0].save(saida, format="GIF", save_all=True, append_images=quadros_img[1:], duration=duracoes, loop=0, disposal=2, optimize=True)
        dados = saida.getvalue()
        if len(dados) > LIMITE_BYTES["gif"]:
            raise MidiaInvalida("O GIF passou de 5 MB depois de otimizado. Reduza e tente de novo.")
        return "gif", dados, quadros_img[0].width, quadros_img[0].height
    if formato not in ("PNG", "JPEG", "WEBP"):
        raise MidiaInvalida("Use PNG, JPG, WebP (ou GIF no tipo GIF).")
    im = im.convert("RGBA" if "A" in im.getbands() or im.mode == "P" else "RGB")
    lado = LADO_MAX.get(tipo, 2000)
    if tipo == "cursor" and (im.width > lado or im.height > lado):
        raise MidiaInvalida("O cursor precisa ter no máximo 128 x 128 px.")
    if max(im.size) > lado:
        im.thumbnail((lado, lado), Image.LANCZOS)
    saida = io.BytesIO()
    im.save(saida, format="WEBP" if tipo != "cursor" else "PNG", quality=88, method=4)
    return ("webp" if tipo != "cursor" else "png"), saida.getvalue(), im.width, im.height


def validar(bruto: bytes, tipo: str) -> dict[str, Any]:
    """Confere o arquivo e devolve {formato, mime, dados, largura, altura}. Levanta MidiaInvalida com a mensagem para a pessoa."""
    if tipo not in TIPOS:
        raise MidiaInvalida("Tipo de arquivo inválido.")
    if not bruto:
        raise MidiaInvalida("O arquivo veio vazio.")
    if len(bruto) > LIMITE_BYTES[tipo]:
        raise MidiaInvalida(f"O {ROTULO[tipo]} passa de {LIMITE_BYTES[tipo] // (1024 * 1024) if LIMITE_BYTES[tipo] >= 1024 * 1024 else LIMITE_BYTES[tipo] // 1024} {'MB' if LIMITE_BYTES[tipo] >= 1024 * 1024 else 'KB'}.")
    formato = detectar(bruto[:16])
    if tipo in ("imagem", "gif", "cursor"):
        if formato not in ("png", "jpeg", "gif", "webp"):
            raise MidiaInvalida("Formato não reconhecido. Use PNG, JPG, WebP ou GIF.")
        fmt, dados, w, h = _imagem(bruto, tipo)
        return {"formato": fmt, "mime": MIME_FIXO.get(fmt, "image/png"), "dados": dados, "largura": w, "altura": h}
    if tipo == "video":
        if formato not in ("mp4", "webm"):
            raise MidiaInvalida("Vídeo precisa ser MP4 ou WebM.")
        return {"formato": formato, "mime": MIME_FIXO[formato], "dados": bruto, "largura": 0, "altura": 0}
    if tipo == "audio":
        if formato == "mp4":
            formato = "m4a"
        if formato not in ("mp3", "ogg", "wav", "m4a", "webm"):
            raise MidiaInvalida("Áudio precisa ser MP3, OGG, WAV, M4A ou WebM.")
        mime = "audio/webm" if formato == "webm" else MIME_FIXO[formato]
        return {"formato": formato, "mime": mime, "dados": bruto, "largura": 0, "altura": 0}
    if formato not in ("woff2", "woff", "ttf", "otf"):
        raise MidiaInvalida("Fonte precisa ser WOFF2, WOFF, TTF ou OTF.")
    return {"formato": formato, "mime": MIME_FIXO[formato], "dados": bruto, "largura": 0, "altura": 0}


def caminho(pasta: str | Path, midia_id: str) -> Path:
    """Arquivo no volume. O id já foi validado (24 hex): não há como escapar da pasta."""
    if not id_valido(midia_id):
        raise ValueError("id de mídia inválido")
    return Path(pasta) / midia_id[:2] / midia_id


def salvar_arquivo(pasta: str | Path, midia_id: str, dados: bytes) -> str:
    destino = caminho(pasta, midia_id)
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".tmp")
    tmp.write_bytes(dados)
    tmp.replace(destino)
    return str(destino.relative_to(Path(pasta)))


def apagar_arquivo(pasta: str | Path, midia_id: str) -> None:
    try:
        caminho(pasta, midia_id).unlink(missing_ok=True)
    except (OSError, ValueError):
        pass
