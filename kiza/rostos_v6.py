"""Propostas de rosto da Kiza (A, B e C), feitas a partir do estudo das referências de estilo facial. NÃO altera o modelo definitivo:
só troca a textura da face do cubo da cabeça da v5 e renderiza para o Luiz escolher.

O que as referências fazem (e que a v5 não fazia):
  * olhos ALONGADOS na horizontal (largura 2 a 3 vezes a altura), baixos no rosto, sem aro branco ao redor da íris;
  * cílio superior preto, grosso e delicado, com uma asinha leve no canto de fora, e a íris cortada pela pálpebra (olhar meio caído, simpático);
  * sobrancelha fina logo acima do olho; sombra suave na pálpebra; nariz quase inexistente; boca minúscula; blush suave;
  * a expressão vem da pálpebra, da sobrancelha e da boca, não do tamanho do olho.
Uso: python kiza/rostos_v6.py   (grava kiza/saida_v6_rostos)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gerar_kiza_v5 as v5  # noqa: E402
import render3d as r  # noqa: E402
from lib_kiza import misturar  # noqa: E402

SAIDA = Path(__file__).resolve().parent / "saida_v6_rostos"
FW = FH = v5.FW
PELE, PELE_S, ROSA, ROSA_D = v5.PELE, v5.PELE_S, v5.ROSA, v5.ROSA_D
AZ, AZ_D, AZ_L, PUPILA, CILIO, BOCA, SOBRANC = v5.AZ, v5.AZ_D, v5.AZ_L, v5.PUPILA, v5.CILIO, v5.BOCA, v5.SOBRANC
SS = 4

ESTILOS = {
    # A: suave, olhar meio caído e simpático (o que mais se parece com as referências)
    "A": dict(nome="Suave", ew=2.75, eh=1.5, ey=5.45, ex=(2.6, 6.6), ir=(0.24, 0.6), lid=0.1, cilio=0.27, asa=0.5, tilt=0.18, sombra=0.5,
              brow=(0.38, 2, -2), pupila=0.5, brilho=1, boca="w", fang=True, blush=0.34, nariz=False),
    # B: alegre, olho um pouco mais alto e brilhante, boca aberta com dentinhos (estilo da referência mais expressiva)
    "B": dict(nome="Alegre", ew=2.6, eh=1.95, ey=5.4, ex=(2.6, 6.6), ir=(0.2, 0.64), lid=0.05, cilio=0.27, asa=0.55, tilt=0.22, sombra=0.4,
              brow=(0.5, -3, 3), pupila=0.5, brilho=2, boca="D", fang=True, blush=0.4, nariz=False),
    # C: calma / sonolenta (a "Kiza Sonolenta"): pálpebra mais baixa, cílio reto e boquinha em ω
    "C": dict(nome="Calma", ew=2.85, eh=1.15, ey=5.5, ex=(2.55, 6.65), ir=(0.23, 0.55), lid=0.3, cilio=0.34, asa=0.28, tilt=0.1, sombra=0.55,
              brow=(0.34, 0, 0), pupila=0.45, brilho=1, boca="w", fang=False, blush=0.28, nariz=False),
}


def fazer_rosto(est: dict):
    def p(w: int, h: int, f: str) -> Image.Image:
        if f != "north":
            return v5.pintor_pele_cabeca(w, h, f)
        W, H = w * SS, h * SS
        im = Image.new("RGBA", (W, H), PELE + (255,))
        u = W / FW

        def e(x, y):
            return (x * u, y * u)

        sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sombra)
        for yy in range(int(3.4 * u)):
            sd.line((0, yy, W, yy), fill=PELE_S + (int(120 * (1 - yy / (3.4 * u)) ** 1.5),))
        for xx in range(int(0.9 * u)):
            a = int(70 * (1 - xx / (0.9 * u)))
            sd.line((xx, 0, xx, H), fill=PELE_S + (a,))
            sd.line((W - 1 - xx, 0, W - 1 - xx, H), fill=PELE_S + (a,))
        for yy in range(int(0.8 * u)):
            sd.line((0, H - 1 - yy, W, H - 1 - yy), fill=PELE_S + (int(70 * (1 - yy / (0.8 * u))),))
        im.alpha_composite(sombra)
        d = ImageDraw.Draw(im, "RGBA")
        ew, eh, ey = est["ew"], est["eh"], est["ey"]
        for lado, cx in ((-1, est["ex"][0]), (1, est["ex"][1])):
            def yU(t):
                return ey - eh * 0.5 * (math.sin(math.pi * t) ** 0.62) - est["tilt"] * (t - 0.5) * lado
            def yL(t):
                return ey + eh * 0.45 * (math.sin(math.pi * t) ** 0.85)
            xs = lambda t: cx - ew / 2 + ew * t
            topo = [e(xs(k / 40), yU(k / 40)) for k in range(41)]
            baixo = [e(xs(k / 40), yL(k / 40)) for k in range(40, -1, -1)]
            amendoa = topo + baixo
            # sombra suave da pálpebra (dá profundidade e funde o olho à pele)
            sb = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sb).polygon([(x, y - u * 0.15) for x, y in topo] + [(x, y - u * 0.55) for x, y in topo[::-1]], fill=(176, 120, 150, int(110 * est["sombra"])))
            im.alpha_composite(sb.filter(ImageFilter.GaussianBlur(u * 0.18)))
            d = ImageDraw.Draw(im, "RGBA")
            d.polygon(amendoa, fill=misturar(PELE, PELE_S, 0.55) + (255,))     # sem esclera branca (como nas referências): pele levemente sombreada ao redor da íris
            # íris: sai da pálpebra, em degradê (escura em cima, clara embaixo), e a pálpebra a corta
            irw, irh = ew * est["ir"][0], eh * est["ir"][1]
            icx, icy = cx + lado * -0.02 * ew, ey + eh * 0.04
            ir = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            idr = ImageDraw.Draw(ir)
            for yy in range(int((icy - irh) * u), int((icy + irh) * u) + 1):
                t = (yy / u - (icy - irh)) / (2 * irh)
                cor = misturar(AZ_D, AZ, min(1, t / 0.55)) if t < 0.55 else misturar(AZ, AZ_L, (t - 0.55) / 0.45 * 0.9)
                idr.line((0, yy, W, yy), fill=cor + (255,))
            m1 = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m1).ellipse((*e(icx - irw, icy - irh), *e(icx + irw, icy + irh)), fill=255)
            m2 = Image.new("L", (W, H), 0)
            ImageDraw.Draw(m2).polygon(amendoa, fill=255)
            im.paste(ir, (0, 0), ImageChops.multiply(m1, m2))
            d = ImageDraw.Draw(im, "RGBA")
            # pálpebra baixa por cima da íris (olhar meio caído)
            if est["lid"] > 0:
                cobre = [e(xs(k / 40), yU(k / 40) + eh * est["lid"] * (math.sin(math.pi * k / 40) ** 0.5)) for k in range(41)]
                d.polygon(topo + cobre[::-1], fill=misturar(PELE, PELE_S, 0.35) + (255,))
            d.ellipse((*e(icx - irw * 0.36, icy - irh * 0.42), *e(icx + irw * 0.36, icy + irh * 0.5)), fill=PUPILA + (255,))
            # brilhos pintados dentro da íris
            d.ellipse((*e(icx - irw * 0.55 - irh * 0.2, icy - irh * 0.62), *e(icx - irw * 0.55 + irh * 0.2, icy - irh * 0.22)), fill=(255, 255, 255, 255))
            d.ellipse((*e(icx + irw * 0.4 - irh * 0.09, icy + irh * 0.38), *e(icx + irw * 0.4 + irh * 0.09, icy + irh * 0.56)), fill=(255, 255, 255, 225))
            if est["brilho"] == 2:   # segundo brilho em estrelinha (4 pontas) para o olhar mais vivo
                sx, sy = icx + irw * 0.5, icy - irh * 0.2
                d.polygon([e(sx, sy - 0.2), e(sx + 0.07, sy - 0.07), e(sx + 0.2, sy), e(sx + 0.07, sy + 0.07), e(sx, sy + 0.2), e(sx - 0.07, sy + 0.07), e(sx - 0.2, sy), e(sx - 0.07, sy - 0.07)], fill=(255, 255, 255, 235))
            # cílio superior grosso e delicado (mais grosso para o lado de fora) com asinha no canto externo e um tique no interno
            d.line(topo, fill=CILIO + (255,), width=int(u * est["cilio"]))
            fora = topo[-1] if lado == 1 else topo[0]
            dentro = topo[0] if lado == 1 else topo[-1]
            dx = 1 if lado == 1 else -1
            d.line([fora, (fora[0] + dx * u * est["asa"], fora[1] - u * est["asa"] * 0.5)], fill=CILIO + (255,), width=int(u * est["cilio"] * 0.8))
            d.line([dentro, (dentro[0] - dx * u * 0.2, dentro[1] + u * 0.1)], fill=CILIO + (255,), width=int(u * est["cilio"] * 0.5))
            d.line(baixo[6:35], fill=(120, 96, 124, 80), width=int(u * 0.05))
            # sobrancelha fina logo acima do olho
            gap, a1, a2 = est["brow"]
            by = yU(0.5) - gap
            d.line([e(cx - ew * 0.34, by + 0.06 + (a1 * lado * 0.02)), e(cx, by - 0.04), e(cx + ew * 0.34, by + 0.06 + (a2 * lado * 0.02))], fill=(146, 140, 174, 245), width=int(u * 0.1))
            # blush suave
            bl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(bl).ellipse((*e(cx - 0.85, ey + 1.0), *e(cx + 0.85, ey + 1.6)), fill=(255, 140, 166, int(255 * est["blush"])))
            im.alpha_composite(bl.filter(ImageFilter.GaussianBlur(u * 0.22)))
            d = ImageDraw.Draw(im, "RGBA")
        mx, my = 4.6, 7.75
        if est["nariz"]:
            d.ellipse((*e(4.5, 6.9), *e(4.7, 7.1)), fill=ROSA_D + (170,))
        if est["boca"] == "w":
            d.line([e(mx - 0.62, my - 0.05), e(mx - 0.32, my + 0.14), e(mx, my - 0.02), e(mx + 0.32, my + 0.14), e(mx + 0.62, my - 0.05)], fill=BOCA + (255,), width=int(u * 0.1))
            if est["fang"]:
                d.polygon([e(mx + 0.2, my + 0.1), e(mx + 0.42, my + 0.1), e(mx + 0.31, my + 0.42)], fill=(255, 255, 255, 255))
        else:  # boca aberta pequena e alegre, com dois dentinhos e língua
            d.pieslice((*e(mx - 0.62, my - 0.3), *e(mx + 0.62, my + 0.62)), 0, 180, fill=(140, 62, 82, 255))
            d.pieslice((*e(mx - 0.32, my + 0.12), *e(mx + 0.32, my + 0.6)), 0, 180, fill=(236, 120, 140, 255))
            d.polygon([e(mx - 0.5, my + 0.02), e(mx - 0.24, my + 0.02), e(mx - 0.37, my + 0.34)], fill=(255, 255, 255, 255))
            d.polygon([e(mx + 0.24, my + 0.02), e(mx + 0.5, my + 0.02), e(mx + 0.37, my + 0.34)], fill=(255, 255, 255, 255))
        return im.resize((w, h), Image.LANCZOS)
    return p


def limpar(im: Image.Image, m: int = 10) -> Image.Image:
    bg = im.getpixel((0, 0))
    diff = ImageChops.difference(im.convert("RGBA"), Image.new("RGBA", im.size, bg)).convert("L").point(lambda v: 255 if v > 3 else 0)
    px, dp = im.load(), diff.load()
    for y in range(im.height):
        for x in range(im.width):
            if dp[x, y] == 0:
                px[x, y] = (0, 0, 0, 0)
    bb = diff.getbbox()
    return im.crop((max(0, bb[0] - m), max(0, bb[1] - m), min(im.width, bb[2] + m), min(im.height, bb[3] + m)))


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    M = v5.M
    cabeca = next(c for c in M.cubos if c.nome == "Head")
    FUNDO = (255, 0, 255, 255)
    ra, alvo = (0, 28.5, 0), (0, 19.8, 0)
    for k, est in ESTILOS.items():
        pint = fazer_rosto(est)
        cabeca.pintores["north"] = pint
        pint(92, 92, "north").save(SAIDA / f"rosto_{k}.png")
        M.montar_atlas(512)
        limpar(r.renderizar(M, r.camera(0, 0, 55, ra), ra, 720, 720, 15, FUNDO)).save(SAIDA / f"rosto_{k}_frente.png")
        limpar(r.renderizar(M, r.camera(28, 4, 55, ra), ra, 720, 720, 15, FUNDO)).save(SAIDA / f"rosto_{k}_tq.png")
        corpo = limpar(r.renderizar(M, r.camera(0, -3, 118, alvo), alvo, 560, 980, 27, FUNDO))
        corpo.thumbnail((200, 300), Image.LANCZOS)   # tamanho aproximado de jogo: a figura inteira com ~300 px
        corpo.save(SAIDA / f"rosto_{k}_escala_jogo.png")
    print("ok", list(ESTILOS))


if __name__ == "__main__":
    main()
