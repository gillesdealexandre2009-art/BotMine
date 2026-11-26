"""Jukebox Vulpus: regras de fila, repetir, aleatório, favoritas e playlists (JS puro) e arquivos do bloco de 2 alturas."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
BP = RAIZ / "addon" / "vulpus_bp"
RP = RAIZ / "addon" / "vulpus_rp"
MODULO = (BP / "scripts" / "sistemas" / "jukebox_regras.js").as_uri()


def js(corpo: str):
    codigo = f'import * as R from "{MODULO}"; console.log(JSON.stringify((() => {{ {corpo} }})()));'
    r = subprocess.run(["node", "--input-type=module", "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(r.stdout)


def test_blocos_da_jukebox_e_arquivos():
    baixo = json.loads((BP / "blocks" / "jukebox_baixo.json").read_text(encoding="utf-8"))["minecraft:block"]
    topo = json.loads((BP / "blocks" / "jukebox_topo.json").read_text(encoding="utf-8"))["minecraft:block"]
    assert baixo["description"]["identifier"] == "vulpus:jukebox_baixo" and "menu_category" in baixo["description"]
    assert topo["description"]["identifier"] == "vulpus:jukebox_topo" and "menu_category" not in topo["description"]  # a de cima não aparece no inventário
    assert baixo["description"]["menu_category"]["group"].startswith("vulpus:")
    assert len(baixo["permutations"]) == 4 and topo["components"]["minecraft:loot"] == "loot_tables/vulpus/jukebox.json"
    geo = json.loads((RP / "models" / "blocks" / "jukebox.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"]
    assert {g["description"]["identifier"] for g in geo} == {"geometry.vulpus_jukebox_baixo", "geometry.vulpus_jukebox_topo", "geometry.vulpus_jukebox_item"}
    for g in [g for g in geo if not g["description"]["identifier"].endswith("_item")]:  # cada parte cabe no bloco
        for b in g["bones"]:
            for c in b["cubes"]:
                assert -8 <= c["origin"][0] and c["origin"][0] + c["size"][0] <= 8 and 0 <= c["origin"][1] and c["origin"][1] + c["size"][1] <= 16
    assert (RP / "textures" / "blocks" / "jukebox.png").exists()
    assert "vulpus_jukebox" in json.loads((RP / "textures" / "terrain_texture.json").read_text(encoding="utf-8"))["texture_data"]
    loot = json.loads((BP / "loot_tables" / "vulpus" / "jukebox.json").read_text(encoding="utf-8"))
    assert loot["pools"][0]["entries"][0]["name"] == "vulpus:jukebox_baixo"
    sistema = (BP / "scripts" / "sistemas" / "jukebox.js").read_text(encoding="utf-8")
    assert "playerPlaceBlock" in sistema and "playerBreakBlock" in sistema and "sistemas/jukebox.js" in (BP / "scripts" / "main.js").read_text(encoding="utf-8").replace('"./', '"')


def test_sons_registrados_para_as_faixas_sem_mexer_nos_discos_do_jogo():
    sons = json.loads((RP / "sounds" / "sound_definitions.json").read_text(encoding="utf-8"))["sound_definitions"]
    for k in ("laco_ambar", "ecos_cidade", "canto_aguas"):
        assert f"vulpus.musica_{k}" in sons
    assert not any(n in sons for n in ("record.5", "record.11", "record.otherside"))
    for k in ("laco_ambar", "ecos_cidade", "canto_aguas"):  # o item do disco não tem mais o componente de toca-discos
        assert "minecraft:record" not in (BP / "items" / f"disco_{k}.json").read_text(encoding="utf-8")


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")
def test_fila_toca_em_ordem_e_acaba():
    r = js("""
      const dur = () => 1000;
      let j = R.novoJuke();
      j = R.enfileirar(j, "a").juke; j = R.enfileirar(j, "b").juke; j = R.enfileirar(j, "c").juke;
      const p0 = R.proxima(j); j = R.tocarAgora(p0.juke, p0.proxima, 0, 1000);                // toca "a"
      const antes = R.passo(j, 500, dur);                                                       // ainda tocando
      const s1 = R.passo(j, 1000, dur); const s2 = R.passo(s1.juke, 2000, dur); const s3 = R.passo(s2.juke, 3000, dur);
      return { p0: p0.proxima, antes: antes.tocar, t: [s1.tocar, s2.tocar, s3.tocar], fim: s3.juke.tocando, filaFim: s3.juke.fila };
    """)
    assert r["p0"] == "a" and r["antes"] == "" and r["t"] == ["b", "c", ""] and r["fim"] is None and r["filaFim"] == []


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")
def test_repetir_uma_repetir_fila_aleatorio_e_pular():
    r = js("""
      const dur = () => 1000;
      let j = R.tocarAgora(R.novoJuke(), "a", 0, 1000);
      const uma = R.passo(R.proximoModoRepetir(j), 1000, dur);                                  // modo "uma"
      const pulada = R.pular(R.proximoModoRepetir(R.enfileirar(j, "b").juke), 10, dur);        // pular ignora "uma"
      let f = R.enfileirar(R.enfileirar(j, "b").juke, "c").juke; f = { ...f, repetir: "fila" };
      const ordem = []; let cur = f; let agora = 1000;
      for (let i = 0; i < 6; i++) { const s = R.passo(cur, agora, dur); ordem.push(s.tocar); cur = s.juke; agora += 1000; }
      let al = R.alternarAleatorio(R.enfileirar(R.enfileirar(j, "b").juke, "c").juke);
      const sorteio = R.proxima(al, () => 0.99);                                                // índice 1 de 2
      return { modo: R.proximoModoRepetir(R.proximoModoRepetir(R.proximoModoRepetir(R.novoJuke()))).repetir, uma: uma.tocar, pulada: pulada.tocar, ordem, sorteio: sorteio.proxima, restou: sorteio.juke.fila };
    """)
    assert r["modo"] == "nenhum" and r["uma"] == "a" and r["pulada"] == "b"
    assert r["ordem"] == ["b", "c", "a", "b", "c", "a"] and r["sorteio"] == "c" and r["restou"] == ["b"]


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")
def test_limites_da_fila_favoritas_e_playlists():
    r = js("""
      let j = R.novoJuke();
      for (let i = 0; i < 25; i++) j = R.enfileirar(j, "x" + i).juke;
      const varias = R.enfileirarVarias(R.novoJuke(), Array.from({ length: 30 }, (_, i) => "y" + i));
      let b = R.novaBiblioteca();
      b = R.alternarFavorita(b, "a"); const fav1 = R.ehFavorita(b, "a"); b = R.alternarFavorita(b, "a");
      const c1 = R.criarPlaylist(b, "  Calmas  §c "); const c2 = R.criarPlaylist(c1.bib, "calmas"); const c3 = R.criarPlaylist(c1.bib, "   ");
      let bib = c1.bib;
      const a1 = R.adicionarNaPlaylist(bib, 0, "a"); const a2 = R.adicionarNaPlaylist(a1.bib, 0, "a");
      let cheia = a1.bib; for (let i = 0; i < 25; i++) cheia = R.adicionarNaPlaylist(cheia, 0, "z" + i).bib;
      let muitas = R.novaBiblioteca(); for (let i = 0; i < 9; i++) muitas = R.criarPlaylist(muitas, "p" + i).bib;
      return { fila: j.fila.length, varias: [varias.entraram, varias.sobraram], fav1, fav2: R.ehFavorita(b, "a"), nome: c1.bib.playlists[0].nome, dup: c2.motivo, vazio: c3.motivo, add: [a1.ok, a2.motivo],
               cheia: cheia.playlists[0].faixas.length, playlists: muitas.playlists.length, lib: R.soLiberadas(["a", "b", "c"], ["c", "a"]), tempo: R.mmss(251013),
               lixo: R.limparBiblioteca({ favoritas: ["a", 1, "a"], playlists: [{ nome: "x", faixas: ["q", 2] }, 5] }), tirar: R.tirarDaPlaylist(a1.bib, 0, "a").playlists[0].faixas, apagar: R.apagarPlaylist(a1.bib, 0).playlists.length };
    """)
    assert r["fila"] == 20 and r["varias"] == [20, 10] and r["fav1"] is True and r["fav2"] is False
    assert r["nome"] == "Calmas" and r["dup"] == "repetido" and r["vazio"] == "sem_nome" and r["add"] == [True, "ja_tem"]
    assert r["cheia"] == 20 and r["playlists"] == 6 and r["lib"] == ["a", "c"] and r["tempo"] == "4:11"
    assert r["lixo"] == {"favoritas": ["a"], "playlists": [{"nome": "x", "faixas": ["q"]}]} and r["tirar"] == [] and r["apagar"] == 0


def test_receita_orientacao_e_icone_de_duas_alturas():
    r = json.loads((BP / "recipes" / "jukebox_vulpus.json").read_text(encoding="utf-8"))["minecraft:recipe_shaped"]
    assert r["result"]["item"] == "vulpus:jukebox_baixo" and r["key"]["J"]["item"] == "minecraft:jukebox" and len(r["pattern"]) == 3
    for linha in r["pattern"]:
        assert all(c == " " or c in r["key"] for c in linha)
    baixo = json.loads((BP / "blocks" / "jukebox_baixo.json").read_text(encoding="utf-8"))["minecraft:block"]["components"]
    iv = baixo["minecraft:item_visual"]  # o inventário mostra as duas metades
    assert iv["geometry"] == "geometry.vulpus_jukebox_item" and set(iv["material_instances"]) == {"baixo", "topo"}
    geo = json.loads((RP / "models" / "blocks" / "jukebox.geo.json").read_text(encoding="utf-8"))["minecraft:geometry"]
    item = next(g for g in geo if g["description"]["identifier"] == "geometry.vulpus_jukebox_item")
    ys = [c["origin"][1] + c["size"][1] for b in item["bones"] for c in b["cubes"]]
    assert max(ys) <= 16 and min(c["origin"][1] for b in item["bones"] for c in b["cubes"]) >= 0
    for m in ("skybound", "backrooms", "hunter"):
        assert "minecraft:item_visual" in json.loads((BP / "blocks" / f"maquina_{m}_baixo.json").read_text(encoding="utf-8"))["minecraft:block"]["components"]


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")
def test_orientacao_oposta_e_volume():
    ori = (BP / "scripts" / "sistemas" / "orientacao_regras.js").as_uri()
    codigo = f'import * as O from "{ori}"; import * as R from "{MODULO}"; console.log(JSON.stringify({{ o: ["north","south","east","west","x"].map(O.oposta), f: ["vulpus:decor_mesa_baixa","vulpus:jukebox_baixo","vulpus:jukebox_topo","minecraft:stone","vulpus:moldura_sakura"].map(O.temFrente), v: [R.alcance(R.novoJuke()), R.alcance(R.proximoVolume(R.novoJuke())), R.alcance(R.proximoVolume(R.proximoVolume(R.proximoVolume(R.novoJuke()))))] }}));'
    r = json.loads(subprocess.run(["node", "--input-type=module", "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True).stdout)
    assert r["o"] == ["south", "north", "west", "east", "x"] and r["f"] == [True, True, False, False, False] and r["v"] == [80, 130, 80]


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")
def test_inserir_disco_uso_unico_e_so_quem_ganhou():
    dis = (BP / "scripts" / "sistemas" / "discos_regras.js").as_uri()
    codigo = f'''import * as D from "{dis}"; console.log(JSON.stringify((() => {{
      const nada = D.inserir(D.vazio(), "vulpus:disco_laco_ambar", 1);                         // não ganhou
      const ganhou = D.planejar(D.vazio(), 1, 5).reg;
      const a = D.inserir(ganhou, "vulpus:disco_laco_ambar", 9); const b = D.inserir(a.reg, "vulpus:disco_laco_ambar", 10);
      const c = D.inserir(ganhou, "minecraft:diamond", 11);
      return {{ nada: nada.motivo, a: [a.ok, a.reg.inseridos["vulpus:disco_laco_ambar"]], b: b.motivo, c: c.motivo, col: D.colecao(a.reg).map((x) => x.estado), lixo: D.limpar({{ inseridos: {{ x: "a", y: 3 }} }}).inseridos }};
    }})()));'''
    r = json.loads(subprocess.run(["node", "--input-type=module", "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True).stdout)
    assert r["nada"] == "nao_ganhou" and r["a"] == [True, 9] and r["b"] == "ja_inserido" and r["c"] == "nao_e_disco"
    assert r["col"] == ["inserido"] + ["falta"] * 8 and r["lixo"] == {"y": 3}


@pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")
def test_modo_lobby_toca_a_lista_toda_em_loop():
    r = js("""
      const dur = () => 1000;
      const todas = ["a", "b", "c"];
      const fora = R.reabastecerLobby(R.novoJuke(), todas, 0, dur);                              // sem lobby: nada
      let j = R.alternarLobby(R.novoJuke());
      const ini = R.reabastecerLobby(j, todas, 0, dur);                                          // começa pela primeira
      const ordem = [ini.tocar]; let cur = ini.juke; let agora = 1000;
      for (let i = 0; i < 7; i++) { const s = R.passo(cur, agora, dur); ordem.push(s.tocar); cur = s.juke; agora += 1000; }
      const ocupada = R.reabastecerLobby(ini.juke, todas, 5, dur);                               // já tocando: não mexe
      const alea = R.reabastecerLobby(R.alternarAleatorio(j), todas, 0, dur, () => 0.1);
      const off = R.alternarLobby(j);
      return { fora: fora.tocar, lobby: j.lobby, repetir: j.repetir, ordem, ocupada: ocupada.tocar, alea: alea.juke.fila.length, off: off.lobby };
    """)
    assert r["fora"] == "" and r["lobby"] is True and r["repetir"] == "fila" and r["ocupada"] == ""
    assert r["ordem"] == ["a", "b", "c", "a", "b", "c", "a", "b"] and r["alea"] == 2 and r["off"] is False


def test_lobby_so_o_dono_controla_e_o_estado_persiste():
    s = (BP / "scripts" / "sistemas" / "jukebox.js").read_text(encoding="utf-8")
    assert "ehDono(p)" in s and "LOBBY_AVISO" in s and "vulpus:jukebox_lobby" in s and "salvarLobby()" in s
    assert "system.run(() =>" in s  # a leitura do estado salvo espera o primeiro tick (propriedade do mundo não lê no carregamento)


def test_lobby_toca_sem_direcao_e_com_volume_igual_no_raio():
    sons = json.loads((RP / "sounds" / "sound_definitions.json").read_text(encoding="utf-8"))["sound_definitions"]
    for k in [k for k in sons if k.startswith("vulpus.musica_")]:
        irmao = sons["vulpus.lobby.musica_" + k[len("vulpus.musica_"):]]
        assert irmao["category"] == "music" and irmao["sounds"][0]["is3D"] is False
        assert irmao["sounds"][0]["name"] == sons[k]["sounds"][0]["name"]  # mesmo arquivo, sem copiar áudio
    s = (BP / "scripts" / "sistemas" / "jukebox.js").read_text(encoding="utf-8")
    assert "sincronizarLobby" in s and "VOLUME_LOBBY" in s and "p.playSound(somLobby(f.som), { volume: VOLUME_LOBBY })" in s
    assert "if (e.juke.lobby) sincronizarLobby(k, e)" in s  # acompanha quem entra e sai do raio
