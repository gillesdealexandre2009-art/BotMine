"""THE HUNTER: regras puras (Node de verdade), mapas (em memória) e arquivos do sistema."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
BP = RAIZ / "addon/vulpus_bp"
REGRAS = (BP / "scripts/core/hunter_regras.js").as_uri()

SCRIPT = r"""
import * as r from "__REGRAS__";
const rng = r.sorteador(12345);
const seq = [rng(), rng(), rng()];
const rng2 = r.sorteador(12345);
const seq2 = [rng2(), rng2(), rng2()];
// contagem multi: 3 prontos, depois entra o 4º, depois enche
const sala = { modo: "multi", min: 3, max: 5 };
let e = { restante: -1, desde: 0 };
const trilha = [];
const passo = (prontos, antes) => { e = r.passoDaContagem(sala, e, prontos, antes); trilha.push([e.restante, e.iniciar]); };
passo(2, 2); passo(3, 2); passo(3, 3); passo(3, 3); passo(4, 3); passo(4, 4); passo(5, 4);
let ss = { restante: -1, desde: 0 }; const solo = [];
for (let i = 0; i < 6; i++) { ss = r.passoDaContagem({ modo: "solo", min: 1, max: 1 }, ss, 1, 1); solo.push([ss.restante, ss.iniciar]); }
// sorteio do monstro: quem nunca foi pesa mais
const cont = { a: 0, b: 0, c: 0 };
const rr = r.sorteador(7);
for (let i = 0; i < 3000; i++) cont[r.sortearMonstro([{ id: "a", desdeUltimo: 0, quer: false }, { id: "b", desdeUltimo: 99, quer: false }, { id: "c", desdeUltimo: 0, quer: true }], rr)]++;
console.log(JSON.stringify({
  seq, igual: JSON.stringify(seq) === JSON.stringify(seq2), trilha, solo, cont,
  postes: r.sortearPostes(4, 8, r.sorteador(3)), postes2: r.sortearPostes(4, 8, r.sorteador(3)),
  fases: [r.faseDoJogo("multi", 3), r.faseDoJogo("multi", 100), r.faseDoJogo("multi", 360), r.faseDoJogo("multi", 480), r.faseDoJogo("solo", 300)],
  lanternas: [r.lanternasNecessarias("solo", 1), r.lanternasNecessarias("multi", 2), r.lanternasNecessarias("multi", 4)],
  vel: [r.nivelDeVelocidade({ base: 0, lanternas: 0, capturas: 0, fase: "normal" }), r.nivelDeVelocidade({ base: 1, lanternas: 4, capturas: 2, fase: "tempestade" }), r.nivelDeVelocidade({ base: 2, lanternas: 8, capturas: 2, fase: "tempestade" })],
  dica: r.dicaDeDirecao({ x: 0, y: 0, z: 0 }, { x: 0, y: 0, z: -37 }),
  dica2: r.dicaDeDirecao({ x: 0, y: 0, z: 0 }, { x: 20, y: 0, z: 20 }),
  res: [r.resultado({ presas: 3, escaparam: 0, capturados: 3, tempoAcabou: false }), r.resultado({ presas: 3, escaparam: 3, capturados: 0, tempoAcabou: false }), r.resultado({ presas: 3, escaparam: 1, capturados: 2, tempoAcabou: false }) , r.resultado({ presas: 3, escaparam: 1, capturados: 0, tempoAcabou: false }) ?? null, r.resultado({ presas: 3, escaparam: 1, capturados: 0, tempoAcabou: true })],
  golpes: [r.golpeNaPresa({ feridas: 0, vidasExtras: 0 }), r.golpeNaPresa({ feridas: 1, vidasExtras: 0 }), r.golpeNaPresa({ feridas: 0, vidasExtras: 1 })],
  vagas: r.SALAS.map((s) => [s.id, s.modo, s.vaga, r.centroDaVaga(s.vaga).x]),
}));
"""


def rodar():
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    s = subprocess.run([node, "--input-type=module", "-e", SCRIPT.replace("__REGRAS__", REGRAS)], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(s.stdout)


def test_regras_puras():
    d = rodar()
    assert d["igual"] and len(set(d["seq"])) == 3  # mesma semente, mesma sequência
    # contagem: abaixo do mínimo aguarda; 3 prontos = 20 s e desce; o 4º que entra reinicia (com teto); sala cheia = 5 s
    t = d["trilha"]
    assert t[0] == [-1, False] and t[1] == [20, False] and t[2][0] == 19 and t[3][0] == 18
    assert t[4][0] >= 18 and t[4][0] <= 20  # entrou o 4º: reinicia, sem passar do teto
    assert t[6][0] <= 5  # sala cheia
    assert [x[1] for x in d["solo"]][:4] == [False, False, False, False] and d["solo"][4] == [1, False] or d["solo"][-1][1] is True  # solo: 5 s e começa
    assert d["cont"]["b"] > d["cont"]["a"] and d["cont"]["c"] > d["cont"]["a"]  # quem nunca foi (b) e quem pediu (c) pesam mais que quem foi agora (a)
    assert all(v > 100 for v in d["cont"].values())  # mas todo mundo tem chance
    assert d["postes"] == d["postes2"] and len(set(d["postes"])) == 4 and all(0 <= i < 8 for i in d["postes"])
    assert d["fases"] == ["preparo", "normal", "tempestade", "fim", "tempestade"]
    assert d["lanternas"] == [3, 3, 4]
    assert d["vel"][0] == 0 and d["vel"][1] == 3 and d["vel"][2] == 3  # nunca passa de 3
    assert d["dica"] == {"direcao": "norte", "distancia": 40} and d["dica2"]["direcao"] == "sudeste"
    assert d["res"] == ["monstro", "presas", "parcial", None, "parcial"]
    assert d["golpes"][0]["estado"] == "ferida" and d["golpes"][1]["capturada"] is True and d["golpes"][2]["vidasExtras"] == 0 and d["golpes"][2]["capturada"] is False
    assert [v[1] for v in d["vagas"]] == ["solo", "solo", "multi", "multi", "multi"]
    xs = [v[3] for v in d["vagas"]]
    assert xs == sorted(set(xs)) and min(b - a for a, b in zip(xs, xs[1:])) >= 150  # arenas longe umas das outras


ADDON = RAIZ / "addon"


def test_mapas_em_memoria_validos():
    """Constrói o lobby e a floresta em memória: todo bloco e estado existe no jogo e os pontos de jogo (nascimentos, postes, portão, câmara) funcionam."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    r = subprocess.run([node, "tools/hunter_previa.mjs"], capture_output=True, text=True, encoding="utf-8", timeout=180, cwd=ADDON)
    assert r.returncode == 0, r.stderr[-400:]
    resumo = {m["mapa"]: m for m in json.loads(r.stdout)}
    assert resumo["lobby"]["erros"] == [] and resumo["floresta"]["erros"] == []
    assert all(c["livre"] for c in resumo["lobby"]["cabines"]) and len(resumo["lobby"]["cabines"]) == 5
    f = resumo["floresta"]
    assert f["comLanterna"] == 4 and f["fechado"] and f["aberto"] and f["nascimentosOk"] and f["postesOk"] and f["camaraLivre"]
    assert f["capsulasOk"] and f["tetoOk"] and f["furos"] == 0  # cápsulas de captura, teto de copas e muralha sem furo (nada de vazio à vista)


def test_aprimoramento_das_cabines_vale_para_todas_e_e_idempotente():
    """O que o dono fez à mão numa cabine (pé de escada, forro, laje sobre a cerca, luz de cogumelo) é aplicado nas 5; a que já tem é pulada."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    r = subprocess.run([node, "tools/hunter_previa.mjs"], capture_output=True, text=True, encoding="utf-8", timeout=180, cwd=ADDON)
    c = next(m for m in json.loads(r.stdout) if m["mapa"] == "cabines")
    assert c["erros"] == [] and c["feitas"] == 5 and c["escadas"] >= 5 * 16 and c["refeitasNaSegundaPassada"] == 0
    hunter = (BP / "scripts/sistemas/hunter.js").read_text(encoding="utf-8")
    assert 'a === "cabines"' in hunter and "aprimorarCabines(new PincelMundo(dim))" in hunter


def test_entidades_do_monstro_e_neblina():
    monstro = json.loads((BP / "entities/hunter_monstro.json").read_text(encoding="utf-8"))["minecraft:entity"]
    assert monstro["description"]["identifier"] == "vulpus:hunter_monstro"
    comp = monstro["components"]
    assert "monster" not in comp["minecraft:type_family"]["family"]  # a limpeza e outros sistemas não o tratam como monstro comum
    alvo = comp["minecraft:behavior.nearest_attackable_target"]
    # dentro da Instalação 7 (tudo parede) must_see=true deixava o monstro cego: quem filtra quem ele persegue é a marca vulpus_presa,
    # tirada por script quando a presa se esconde (hunter_regras.presaEscondida)
    assert alvo["must_see"] is False
    assert "vulpus_presa" in json.dumps(alvo)  # só persegue quem é presa (nunca espectador, nunca o monstro-pessoa)
    assert {"vulpus:vel_0", "vulpus:vel_1", "vulpus:vel_2", "vulpus:vel_3"} == set(monstro["component_groups"])
    assert all(f"vulpus:vel_{i}" in monstro["events"] for i in range(4))
    vals = [monstro["component_groups"][f"vulpus:vel_{i}"]["minecraft:movement"]["value"] for i in range(4)]
    assert vals == sorted(vals) and vals[0] >= 0.25 and vals[-1] <= 0.38  # nível 0 alcança quem corre; o topo não é impossível
    assert json.loads((BP / "entities/hunter_sombra.json").read_text(encoding="utf-8"))["minecraft:entity"]["description"]["identifier"] == "vulpus:hunter_sombra"
    for nome in ("hunter_monstro", "hunter_sombra"):
        cli = json.loads((ADDON / f"vulpus_rp/entity/{nome}.entity.json").read_text(encoding="utf-8"))["minecraft:client_entity"]["description"]
        assert cli["identifier"] == f"vulpus:{nome}" and cli["geometry"]["default"] == "geometry.vulpus.vulto"
    fog = json.loads((ADDON / "vulpus_rp/fogs/hunter.json").read_text(encoding="utf-8"))["minecraft:fog_settings"]["description"]["identifier"]
    assert fog == "vulpus:nevoa_hunter"


def test_nasce_desligado_e_esta_ligado_ao_arcade():
    cfg = (BP / "scripts/config.js").read_text(encoding="utf-8")
    assert "hunterLigado: false" in cfg  # só abre depois que o dono monta e liga
    assert 'import "./sistemas/hunter.js"' in (BP / "scripts/main.js").read_text(encoding="utf-8")
    arcade = (BP / "scripts/sistemas/arcade.js").read_text(encoding="utf-8")
    assert "hunterAberto()" in arcade and "entrarNoHunter(p)" in arcade
    hunter = (BP / "scripts/sistemas/hunter.js").read_text(encoding="utf-8")
    assert "admitir(player" in hunter and "liberar(p" in hunter  # entrada e saída pelo guarda-volumes dos minigames
    assert "ev.cancel = true; // nada machuca de verdade" in hunter  # ninguém morre
    assert "registerCustomDimension(DIM_HUNTER)" in hunter and "vulpus:hunter" in hunter
    assert "minecraft:ender_eye" not in hunter  # o olho de ender seria arremessado: o Farejar usa a bússola


def test_lobby_e_uma_estrutura_com_ancoras_das_cabines():
    est = BP / "structures/vulpus/hunter_lobby.mcstructure"
    assert est.exists() and est.stat().st_size > 50_000
    geo = (BP / "scripts/sistemas/arcade_geo.js").read_text(encoding="utf-8")
    ini = geo.index("Object.freeze(") + len("Object.freeze(")
    d = json.loads(geo[ini : geo.rindex(");")])["hunter_lobby"]
    assert d["tamanho"][0] <= 64 and d["tamanho"][2] <= 64  # limite de uma estrutura
    for chave in ("chegada", "saida", "centro", "pad_solo1", "pad_solo2", "pad_caca1", "pad_caca2", "pad_caca3"):
        assert chave in d["ancoras"], chave
    mapas = (BP / "scripts/sistemas/hunter_mapas.js").read_text(encoding="utf-8")
    assert "GEO.hunter_lobby" in mapas and "@minecraft/server" not in mapas  # lê as âncoras da estrutura e continua testável em Node
    hunter = (BP / "scripts/sistemas/hunter.js").read_text(encoding="utf-8")
    assert "structureManager.place(LOBBY_ESTRUTURA" in hunter and "LOBBY_VERSAO" in hunter  # o lobby antigo (script) é refeito como estrutura
    # as salas SOLO ficam a oeste e as CAÇADA a leste do centro (como o desenho)
    assert d["ancoras"]["pad_solo1"][0] < d["ancoras"]["centro"][0] < d["ancoras"]["pad_caca1"][0]


def test_corredor_da_entrada_esta_livre_do_arco_ate_o_veu():
    """O corredor entre o arco e o véu de volta ao Arcade não tem parede no meio (a estrutura saiu fechada: erro de construção)."""
    import sys

    sys.path.insert(0, str(RAIZ / "addon/tools/construcao/projetos"))
    sys.dont_write_bytecode = True
    import hunter_lobby as H

    cena = H.main()
    z0 = H.CZ - H.R - 1
    for z in range(z0 - 7, z0 + 3):  # do véu (z0 - 8) até dentro do salão
        for y in (1, 2):
            b = cena.blocos.get((H.CX, y, z))
            assert b is None or "carpet" in str(b), (z, y, b)
    hunter = (BP / "scripts/sistemas/hunter.js").read_text(encoding="utf-8")
    assert "abrirEntrada(new PincelMundo(dim))" in hunter and "varredura de bichos" in hunter


def test_cabines_abrem_para_o_centro_e_tem_o_vidro_atras():
    """A frente de cada cabine (aberta, onde se entra) olha o centro do salão; o vitral fica na parede de trás (erro já cometido: estavam invertidas)."""
    import sys

    sys.path.insert(0, str(RAIZ / "addon/tools/construcao/projetos"))
    sys.dont_write_bytecode = True
    import hunter_lobby as H

    cena = H.main()
    for nome, ponto in H.ANCORAS.items():
        if not nome.startswith("pad_"):
            continue
        px, pz = ponto[0], ponto[2]
        atras = 1 if px > H.CX else -1  # a parede de trás fica do lado de fora (longe do centro)
        vidro = cena.blocos.get((px + 2 * atras, 2, pz))
        assert vidro is not None and "stained_glass" in str(vidro), nome
        for passo in (-2, -3, -4):  # na frente (rumo ao centro) o caminho até o pad está livre na altura da pessoa
            for dy in (1, 2):
                b = cena.blocos.get((px + passo * atras, dy, pz))
                assert b is None or "carpet" in str(b) or "stairs" in str(b) or "fence" in str(b) or "lantern" in str(b) or "slab" in str(b), (nome, passo, dy, b)
        assert (px - 2 * atras, 1, pz) not in cena.blocos or "carpet" in str(cena.blocos[(px - 2 * atras, 1, pz)])  # a entrada (centro do lado da frente) está livre


def test_a_estrutura_do_lobby_nao_tem_pecas_soltas():
    """A validação da biblioteca de construção acha peças que não encostam no resto (foi o "tronco voando"): aviso de peça solta é erro."""
    import sys

    sys.path.insert(0, str(RAIZ / "addon/tools/construcao/projetos"))
    sys.dont_write_bytecode = True
    import hunter_lobby as H

    soltas = [a for a in H.main().validar() if "SOLTA" in a.upper()]
    assert soltas == [], soltas[:3]
