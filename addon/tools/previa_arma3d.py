"""Prévia das armas 3D de um tema: python tools/previa_arma3d.py saida.png <tema>   (6 armas, cada uma de lado e em 3/4)."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import armas3d_base as B
import armas3d_designs as D
from PIL import Image
import armaduras_motor as M

tema = sys.argv[2]
at = B.atlas_arma(tema)
L, A = 170, 330
folha = Image.new("RGBA", (L * 6, A * 2), (34, 36, 52, 255))
for i, tipo in enumerate(D.TIPOS):
    cubos = D.cubos(tema, tipo)
    dy = 3 if tipo == "spear" else 0
    cs = [{**c, "o": (c["o"][0], c["o"][1] - dy, c["o"][2]), "p": (c["p"][0], c["p"][1] - dy, c["p"][2]) if c["p"] else None} for c in cubos]
    for j, yaw in enumerate((90, 45)):
        folha.paste(M.desenhar(cs, at, yaw, largura=L, altura=A, escala=8.2, pitch=0, com_base=False), (i * L, j * A))
folha.save(sys.argv[1])
print("ok")
