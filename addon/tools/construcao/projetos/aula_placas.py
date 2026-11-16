"""Acrescenta 3 placas por estrutura ao pack da aula (nome, o que deveria ser, palavras-chave).
As placas ficam 4 blocos ao norte da estrutura (fora da caixa de `salvar`), então não entram no aprendizado.
Uso: python aula_placas.py <pasta Downloads>   (lê .saida/aula/pack, adiciona e regera o .mcpack)"""
from __future__ import annotations

import struct
import sys
import textwrap
import zipfile
from pathlib import Path

PACK = Path(__file__).resolve().parents[1] / ".saida" / "aula" / "pack"

# (nome legível, o que era para ser, palavras-chave)
INFO = {
    1: ("Chale enxaimel", "Casinha de campo com estrutura de madeira aparente e telhado de duas aguas.", "aconchegante, vigas, chamine, jardim, lanterna na porta"),
    2: ("Casa de pedra 2 andares", "Casa robusta de pedra com dois pavimentos e telhado inclinado.", "pedra, andar superior, janelas simetricas, chamine"),
    3: ("Casa madeira escura", "Casa larga de madeira escura com telhado de quatro aguas.", "escura, larga, telhado piramidal, beiral grande"),
    4: ("Casa japonesa pagode", "Casa branca com telhado de pagode em dois niveis, beirais curvos e largos.", "pagode, beiral largo, branco e preto, serenidade"),
    5: ("Casa de fazenda", "Casa rural de tijolo e bege, simples e acolhedora.", "fazenda, tijolo, rustica, varanda"),
    6: ("Casinha pequena", "Casa minima, fofa, de quatro aguas, quase um chalezinho.", "pequena, fofa, compacta, porta central"),
    7: ("Torre de pedra", "Torre redonda de pedra com escada em espiral e telhado conico.", "redonda, escada espiral, cone, para-raios"),
    8: ("Casa na arvore", "Casa de madeira apoiada num tronco grande, com escada ate ela.", "tronco, plataforma, escada, copa de folhas"),
    9: ("Sobrado enxaimel", "Sobrado de dois andares no estilo chale, com telhado de duas aguas.", "dois andares, vigas, sacada possivel, chamine"),
    10: ("Arvore carvalho", "Arvore grande e redonda, copa cheia e tronco grosso.", "copa redonda, tronco grosso, raizes, natural"),
    11: ("Arvore cerejeira", "Arvore rosa, copa larga e irregular, petalas ao redor.", "rosa, petalas, copa larga, delicada"),
    12: ("Arvore pinheiro", "Conifera alta e afunilada em camadas.", "camadas, afunilada, alta, verde escuro"),
    13: ("Arvore betula", "Arvore clara de tronco branco e copa leve.", "tronco branco, copa leve, fina"),
    14: ("Arvore negra", "Arvore escura e retorcida, copa grande e pesada.", "escura, retorcida, pesada, misteriosa"),
    15: ("Arvore salgueiro", "Arvore com folhas pendentes caindo como cortina.", "folhas pendentes, cortina, perto da agua"),
    16: ("Moitas de azaleia", "Grupo de arbustos floridos para decorar.", "arbustos, flores, agrupar, tamanhos variados"),
    17: ("Canteiro de flores", "Canteiro baixo com varias flores organizadas.", "flores, borda, cores, ordem"),
    18: ("Formacao rochosa", "Conjunto natural de pedras de tamanhos variados.", "rochas, musgo, variedade, natural"),
    19: ("Lagoa com bambu", "Pequena lagoa com bambus e plantas na margem.", "agua, bambu, margem, nenufares"),
    20: ("Jardim zen", "Jardim japones de areia, pedras e lanterna.", "areia, pedras, calma, lanterna"),
    21: ("Poste pescoco de ganso", "Poste de rua curvo com lanterna pendurada.", "poste, braco curvo, lanterna, base"),
    22: ("Banco com poste", "Banco de praca ao lado de um poste de luz.", "banco, poste, descanso, luz"),
    23: ("Poco com telhado", "Poco de pedra com pequeno telhado e balde.", "poco, telhadinho, pedra, corda"),
    24: ("Fonte de praca", "Fonte circular com agua no centro.", "fonte, agua, circular, praca"),
    25: ("Barraca de feira", "Barraca com toldo colorido e balcao.", "toldo, balcao, feira, cores"),
    26: ("Portao de cerca", "Portao simples numa cerca de madeira.", "cerca, portao, postes, entrada"),
    27: ("Placa de caminho", "Placa de direcao na beira do caminho.", "placa, poste, trilha, direcao"),
    28: ("Ponte de pedra", "Ponte arqueada de pedra sobre a agua.", "arco, mureta, agua, passagem"),
    29: ("Escadaria de jardim", "Escadaria larga e longa subindo um desnivel, com muretas.", "degraus, murete, subida, jardim"),
    30: ("Carroca", "Carroca de madeira com carga de feno.", "rodas, feno, madeira, rural"),
    31: ("Torii", "Portal japones vermelho com duas vigas no topo.", "vermelho, duas vigas, portal, sagrado"),
    32: ("Arco de pedra", "Arco de pedra redondo, entrada monumental.", "arco redondo, pedra, entrada"),
    33: ("Moldura de portal", "Moldura decorativa para um portal magico.", "moldura, portal, brilho, simetria"),
    34: ("Portao de castelo", "Portao grande de castelo com torres laterais.", "muralha, torres, portao, ameias"),
    35: ("Sala quarto", "Quarto: cama, mesa de cabeceira, luz suave.", "cama, conforto, tapete, janela"),
    36: ("Sala cozinha", "Cozinha com fogao, bancada e armarios.", "fogao, bancada, funcional, mesa"),
    37: ("Sala biblioteca", "Biblioteca com estantes e cantinho de leitura.", "estantes, livros, poltrona, silencio"),
    38: ("Sala taverna", "Taverna com balcao, barris e mesas.", "balcao, barris, mesas, animada"),
    39: ("Sala oficina", "Oficina com bancadas e ferramentas.", "bancadas, forja, ferramentas, utilidade"),
    40: ("Sala de estar", "Sala com sofa, lareira e tapete.", "sofa, lareira, tapete, aconchego"),
    41: ("Ilhota flutuante", "Pequena ilha no ar com base de pedra e arvore.", "flutuante, raizes pendentes, base afunilada"),
    42: ("Penhasco gramado", "Penhasco com paredao de rocha e topo de grama.", "paredao, camadas, grama no topo, erosao"),
    43: ("Caminho de pedra", "Trilha de pedra irregular atravessando a grama.", "irregular, pedra, trilha, bordas macias"),
    44: ("Terraco de vista", "Mirante aberto com murete e vista para baixo.", "mirante, murete, vista, banco"),
    45: ("Cachoeira", "Queda d'agua descendo de uma pedra alta ate uma poca.", "queda, pedra, poca, espuma"),
    46: ("Moinho de vento", "Torre branca com cone e helice grande.", "torre, helice, cone, vento"),
    47: ("Farol", "Torre alta listrada com luz no topo.", "listras, luz, alta, mar"),
    48: ("Pergolado", "Cobertura de vigas com plantas e lanternas, area de estar.", "vigas, trepadeiras, lanternas, sombra"),
    49: ("Ruinas de pedra", "Muros antigos quebrados, cobertos de musgo.", "quebrado, musgo, arco, abandono"),
    50: ("Tenda de acampamento", "Tenda listrada com fogueira na frente.", "tenda, fogueira, toras, acampamento"),
}


# ---- NBT little-endian minimo
def _s(v: str) -> bytes:
    b = v.encode("utf-8")
    return struct.pack("<H", len(b)) + b


def _t(tipo: int, nome: str, corpo: bytes) -> bytes:
    return bytes([tipo]) + _s(nome) + corpo


def i32(n, v): return _t(3, n, struct.pack("<i", v))
def b8(n, v): return _t(1, n, struct.pack("<b", v))
def st(n, v): return _t(8, n, _s(v))
def lista(n, tipo, itens): return _t(9, n, bytes([tipo]) + struct.pack("<i", len(itens)) + b"".join(itens))
def comp(n, *filhos): return _t(10, n, b"".join(filhos) + b"\x00")


def lista_int(n, vs): return lista(n, 3, [struct.pack("<i", v) for v in vs])


def texto_placa(linhas: list[str]) -> str:
    return "\n".join(linhas[:4])


def quebra(t: str) -> list[str]:
    return textwrap.wrap(t, 14)[:4]


def estrutura(sx: int, sy: int, sz: int, blocos: dict, placas: dict) -> bytes:
    """blocos: {(x,y,z): idx_paleta}; paleta fixa: 0=ar, 1=tijolo de pedra, 2=placa em pe. placas: {(x,y,z): [linhas]}"""
    ordem = [(x, y, z) for x in range(sx) for y in range(sy) for z in range(sz)]
    idx = [blocos.get(p, 0) for p in ordem]
    pos = {}
    for k, p in enumerate(ordem):
        if p in placas:
            linhas = placas[p]
            fr = comp("FrontText", b8("HideGlowOutline", 0), b8("IgnoreLighting", 0), b8("PersistFormatting", 1), i32("SignTextColor", -16777216), st("Text", texto_placa(linhas)), st("TextOwner", ""))
            bk = comp("BackText", b8("HideGlowOutline", 0), b8("IgnoreLighting", 0), b8("PersistFormatting", 1), i32("SignTextColor", -16777216), st("Text", ""), st("TextOwner", ""))
            pos[k] = comp(str(k), comp("block_entity_data", fr, bk, b8("IsWaxed", 0), st("id", "Sign"), b8("isMovable", 1), i32("x", p[0]), i32("y", p[1]), i32("z", p[2])))
    palette = lista("block_palette", 10, [
        b"".join([st("name", "minecraft:air"), comp("states"), i32("version", 18153475), b"\x00"]),
        b"".join([st("name", "minecraft:stone_bricks"), comp("states"), i32("version", 18153475), b"\x00"]),
        b"".join([st("name", "minecraft:standing_sign"), comp("states", i32("ground_sign_direction", 0)), i32("version", 18153475), b"\x00"]),
    ])
    pdata = comp("block_position_data", *pos.values())
    layer1 = lista("", 3, [struct.pack("<i", -1)] * len(idx))
    indices = _t(9, "block_indices", bytes([9]) + struct.pack("<i", 2) + (bytes([3]) + struct.pack("<i", len(idx)) + b"".join(struct.pack("<i", v) for v in idx)) + (bytes([3]) + struct.pack("<i", len(idx)) + b"".join(struct.pack("<i", -1) for _ in idx)))
    raiz = comp("", i32("format_version", 1), lista_int("size", [sx, sy, sz]), lista_int("structure_world_origin", [0, 0, 0]),
                comp("structure", indices, lista("entities", 10, []), comp("palette", comp("default", palette, pdata))))
    return raiz


def main(destino: Path) -> None:
    funcs = PACK / "functions" / "aula" / "colocar.mcfunction"
    linhas = [l for l in funcs.read_text(encoding="utf-8").splitlines() if "placas_" not in l]
    extra = []
    for n in range(1, 51):
        nome, quer, chaves = INFO[n]
        # 3 colunas (poste de pedra + placa), espacadas 2 blocos: x 0,2,4 ; sy=2 ; sz=1
        blocos = {}
        placas = {}
        textos = [[f"{n:02d}", *quebra(nome)[:3]], quebra("Deveria ser: " + quer), quebra("Chaves: " + chaves)]
        for k, t in enumerate(textos):
            x = k * 2
            blocos[(x, 0, 0)] = 1
            blocos[(x, 1, 0)] = 2
            placas[(x, 1, 0)] = t
        arq = PACK / "structures" / "aula" / f"placas_{n:02d}.mcstructure"
        arq.write_bytes(estrutura(5, 2, 1, blocos, placas))
        gx, gz = ((n - 1) % 10) * 70, ((n - 1) // 10) * 70
        extra.append(f"structure load aula:placas_{n:02d} {gx} 100 {gz - 4}")
    funcs.write_text("\n".join(linhas + extra) + "\n", encoding="utf-8")
    out = destino / "VULPUS_Aula_BP.mcpack"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in PACK.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(PACK).as_posix())
    print("pack ->", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
