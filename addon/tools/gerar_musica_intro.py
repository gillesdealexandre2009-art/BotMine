"""Prepara a música de entrada da Introdução: a MARÉ com uma entrada suave (fade-in de 6 s), para a música não chegar de repente.

    python tools/gerar_musica_intro.py

Lê o disco `disco_canto_aguas.ogg` (que continua intacto, é o do Jukebox) e grava `intro_mare.ogg` com a mesma duração, só com o começo subindo do silêncio.
As outras duas faixas da Introdução (chuva de arroz e Sobre Nós 2) entram no meio da sequência e usam os arquivos dos discos sem alteração.
Para mudar o tempo da entrada, troque FADE_S e rode de novo (o arquivo é regravado).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SONS = Path(__file__).resolve().parents[1] / "vulpus_rp" / "sounds" / "vulpus"
ORIGEM = SONS / "disco_canto_aguas.ogg"
DESTINO = SONS / "intro_mare.ogg"
FADE_S = 6


def main() -> int:
    if not ORIGEM.is_file():
        print("não achei", ORIGEM)
        return 1
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(ORIGEM), "-af", f"afade=t=in:st=0:d={FADE_S}:curve=qsin", "-vn", "-map_metadata", "-1", "-ac", "1", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "2", str(DESTINO)],
        check=True,
    )
    print(f"{DESTINO.name}: {DESTINO.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
