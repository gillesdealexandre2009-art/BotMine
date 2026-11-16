"""Renderiza a Sala de Computadores A: python renderizar.py <rodada> [fora|dentro|noite|sunset|olhos ...]
Saída em saida/r<rodada>_*.png (render real do Minecraft Creator Tools, ~45 s cada; fotos 'olhos' pela câmera própria, ~8 s)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sala_computadores_a import construir  # noqa: E402

SAIDA = Path(__file__).resolve().parent / "saida"
rodada = sys.argv[1] if len(sys.argv) > 1 else "1"
pedidos = sys.argv[2:] or ["fora", "dentro"]
cena, _ = construir()
sub = SAIDA / f"r{rodada}"
sub.mkdir(parents=True, exist_ok=True)


def mover(origem, nome):
    if origem and Path(origem).exists():
        destino = sub / nome
        Path(origem).replace(destino)
        print("->", destino)


if "fora" in pedidos:
    r = cena.construir(sub, renderizar=True, hora="noon", ambiente="plains")
    mover(r["png"], "fora_dia.png")
    print("avisos:", r["avisos"])
for hora in ("sunset", "night"):
    if hora in pedidos or (hora == "night" and "noite" in pedidos):
        r = cena.construir(sub, renderizar=True, hora=hora, ambiente="plains")
        mover(r["png"], f"fora_{hora}.png")
if "dentro" in pedidos:
    sem_teto = cena.recorte(0, 0, 0, 22, 5, 16, nome="hunter_sala_computadores_a_interior")
    r = sem_teto.construir(sub, renderizar=True, hora="noon", ambiente="plains")
    mover(r["png"], "dentro_sem_teto.png")
if "olhos" in pedidos:
    from construcao import camera  # a câmera do Build Skill (importada depois do caminho dele)
    for nome, pe, direcao in (("porta_oeste", (2.5, 1, 8.5), "leste"), ("porta_sul", (17.5, 1, 14.5), "norte"), ("canto_racks", (19.5, 1, 12.5), "oeste")):
        try:
            p = camera.olhos(cena, pe, direcao, sub / f"olhos_{nome}.png")
            print("->", p)
        except Exception as e:  # noqa: BLE001
            print("olhos falhou:", nome, type(e).__name__, e)
