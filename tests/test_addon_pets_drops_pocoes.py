"""Carinho nos pets, pólvora do Blaze, manual de poções e as chaves novas do painel da staff. Regras puras rodam em Node (sem o Minecraft);
o que depende do jogo (partículas, som, drop no mundo) fica checado só por leitura do código e precisa de teste no jogo."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
BP = RAIZ / "addon" / "vulpus_bp" / "scripts"
CORE = (BP / "core").as_uri()
SIS = (BP / "sistemas").as_uri()

SCRIPT = f"""
import * as P from "{SIS}/pets_carinho_regras.js";
import * as D from "{CORE}/drops_regras.js";
const out = {{}};
// ---- carinho: espera por pet
out.espera = [P.podeAcariciar(undefined, 100), P.podeAcariciar(100, 100 + P.ESPERA_CARINHO_TICKS - 1), P.podeAcariciar(100, 100 + P.ESPERA_CARINHO_TICKS), P.podeAcariciar(500, 10)];
// ---- frases nunca repetem a anterior (e ficam dentro do total)
let repetiu = false, fora = false, anterior = -1;
for (let i = 0; i < 400; i++) {{
  const n = P.proximaFrase(4, anterior, () => (i % 4) / 4);   // força o sorteio a cair de propósito na anterior
  if (n === anterior) repetiu = true;
  if (n < 0 || n > 3) fora = true;
  anterior = n;
}}
out.frases = [repetiu, fora, P.proximaFrase(1, 0, Math.random), P.proximaFrase(0, -1, Math.random)];
// ---- sorteio do drop
out.extremos = [D.sortear(0, () => 0), D.sortear(-5, () => 0), D.sortear(NaN, () => 0), D.sortear(undefined, () => 0), D.sortear(100, () => 0.999999), D.sortear(250, () => 0.999999)];
out.limite = [D.sortear(40, () => 0.39999), D.sortear(40, () => 0.4), D.sortear(40, () => 0)];
let acertos = 0;
let semente = 12345;
const lcg = () => (semente = (semente * 1664525 + 1013904223) % 4294967296) / 4294967296;
for (let i = 0; i < 20000; i++) if (D.sortear(40, lcg)) acertos++;
out.taxa = acertos / 20000;
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def d() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    r = subprocess.run([node, "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_carinho_respeita_a_espera_por_pet(d):
    assert d["espera"] == [True, False, True, True]  # nunca; ainda cedo; passou; relógio voltou (reinício) libera


def test_frases_do_carinho_nao_repetem_e_ficam_no_total(d):
    assert d["frases"] == [False, False, 0, 0]


def test_sorteio_de_drop_extremos_e_limite(d):
    assert d["extremos"] == [False, False, False, False, True, True]
    assert d["limite"] == [True, False, True]  # 40% = sorteio abaixo de 0,40


def test_pólvora_do_blaze_tem_taxa_perto_de_40_por_cento(d):
    assert 0.38 < d["taxa"] < 0.42


def test_blaze_so_solta_quando_um_jogador_mata_e_solta_uma_unidade():
    codigo = (BP / "sistemas" / "blaze_polvora.js").read_text(encoding="utf-8")
    assert "minecraft:blaze" in codigo and "minecraft:gunpowder" in codigo
    assert "Player" in codigo  # só conta morte causada por jogador (farm de dano de ambiente não rende)
    assert "blazePolvoraPct" in codigo
    assert 'import "./sistemas/blaze_polvora.js";' in (BP / "main.js").read_text(encoding="utf-8")


def test_carinho_so_no_proprio_pet_e_com_opcao_de_desligar():
    pets = (BP / "sistemas" / "pets.js").read_text(encoding="utf-8")
    assert 'getDynamicProperty("vulpus:dono") !== ev.player.id) return' in pets  # pet dos outros não reage
    assert "semEfeitos(player)" in pets and "dadosPet(player).semCarinho" in pets  # respeita "Efeitos especiais" e a opção própria
    bonus = (BP / "sistemas" / "pets_bonus.js").read_text(encoding="utf-8")
    assert re.search(r"semCarinho: s\.semCarinho === true", bonus)  # padrão: ligado


def test_chaves_novas_da_staff_tem_padrao_faixa_e_grupo():
    config = (BP / "config.js").read_text(encoding="utf-8")
    staff = (BP / "sistemas" / "staff.js").read_text(encoding="utf-8")
    assert re.search(r"combatePvpSegundos: 30,", config) and re.search(r"blazePolvoraPct: 40,", config)
    assert re.search(r"combatePvpSegundos: \[0, 120\]", staff) and re.search(r"blazePolvoraPct: \[0, 100\]", staff)
    assert '"combatePvpSegundos"' in staff and 'chaves: ["blazePolvoraPct"]' in staff  # aparecem no painel, não só no código


def test_manual_de_pocoes_esta_nas_duvidas_com_as_seis_perguntas():
    codigo = (BP / "textos" / "duvidas.js").read_text(encoding="utf-8")
    bloco = codigo.split('nome: "Poções (manual)"', 1)[1].split('nome: "Personalização"', 1)[0]
    assert len(re.findall(r"\bq: \"", bloco)) == 6
    for termo in ("Suporte para poções", "Blaze em pó", "Redstone", "Glowstone", "arremessável"):
        assert termo in bloco, termo
