"""Regras puras da equipe conhecida (proteção offline) e da fila de pedidos do mute ao bot. Rodam em Node, sem o Minecraft.
Só prova a lógica; a tag, o menu e o envio real dependem de teste no jogo."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
BP = RAIZ / "addon" / "vulpus_bp" / "scripts"
CORE = (BP / "core").as_uri()
S = (BP / "sistemas").as_uri()

SCRIPT = f"""
import * as E from "{CORE}/equipe_regras.js";
import * as M from "{S}/mute_regras.js";
const out = {{}};
const agora = 10_000_000_000;
// ---- equipe conhecida
let l = [];
let r = E.anotar(l, {{ id: "a1", nome: "Luiz  Admin", dono: false }}, agora); l = r.lista;
out.anotou = [r.mudou, l.length, l[0].n];
r = E.anotar(l, {{ id: "a1", nome: "Luiz Admin", dono: false }}, agora + 1000); out.igual = r.mudou;   // nada mudou: não grava
r = E.anotar(l, {{ id: "a1", nome: "Luiz Admin", dono: false }}, agora + E.REFRESCO_MS + 1); out.refresco = r.mudou;
r = E.anotar(l, {{ id: "a1", nome: "Luiz Novo", dono: true }}, agora + 2000); l = r.lista;               // trocou de nick e virou dono
out.renomeou = [r.mudou, l.length, l[0].n, l[0].dono];
out.buscaId = E.buscar(l, "a1", "qualquer")?.nome;
out.buscaNick = E.buscar(l, "", "  LUIZ   novo ")?.id;
out.buscaNada = E.buscar(l, "zz", "outro") ?? null;
r = E.esquecer(l, "a1", "x"); out.esqueceu = [r.mudou, r.lista.length];
out.esqueceNinguem = E.esquecer(l, "zz", "outro").mudou;
out.limpaLixo = E.limpar([null, 3, {{ id: 5 }}, {{ nome: "Ok" }}, {{ id: "x" }}]).length;
let grande = [];
for (let i = 0; i < 200; i++) grande = E.anotar(grande, {{ id: "i" + i, nome: "n" + i, dono: false }}, agora).lista;
out.teto = grande.length;
// ---- quem pode silenciar quem
const D = (autor, alvo) => E.decidirAlvo(autor, alvo);
const dono = {{ dono: true, admin: false }}, admin = {{ dono: false, admin: true }}, staff = {{ dono: false, admin: false }};
out.regras = [
  D(staff, {{ dono: false, equipe: false }}), D(staff, {{ dono: false, equipe: true }}), D(staff, {{ dono: true, equipe: true }}),
  D(admin, {{ dono: false, equipe: true }}), D(admin, {{ dono: true, equipe: true }}), D(dono, {{ dono: false, equipe: true }}), D(dono, {{ dono: true, equipe: true }}),
];
// ---- fila de pedidos
let seq = 0.123456;
const p1 = M.novoPedido("mute", {{ nome: "§cToxeque\\n", id: "i1", por: "Luiz", motivo: "  spam  ", dur: 1800.7, ate: agora + 5 }}, agora, () => (seq += 0.1));
const p2 = M.novoPedido("desmute", {{ nome: "Toxeque", por: "Luiz" }}, agora, () => (seq += 0.1));
out.chave = [/^[A-Za-z0-9_-]{{6,40}}$/.test(p1.k), p1.k !== p2.k];
out.campos = [p1.nome, p1.motivo, p1.dur, p2.dur, p2.id];
out.limpaPedidos = M.limparPedidos([p1, null, 5, {{ ...p2, k: "a b" }}, {{ ...p2, k: "x" }}, {{ ...p2, nome: "", id: "" }}, {{ ...p2, t: "ban" }}, p2]).map((p) => p.t);
// aceito sai; enviado e recusado conta tentativa; quem entrou durante o envio fica; passou do limite desiste
const fila = [p1, p2, {{ ...p1, k: "chavenova1" }}];
let a = M.aposEnvio(fila, [p1.k, p2.k], new Set([p1.k]), 3);
out.apos = [a.restantes.map((p) => [p.k === p2.k ? "p2" : "novo", p.tentativas]), a.desistiu.length];
a = M.aposEnvio([{{ ...p2, tentativas: 3 }}], [p2.k], new Set(), 3);
out.desiste = [a.restantes.length, a.desistiu];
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


def test_equipe_conhecida_anota_atualiza_e_esquece(d):
    assert d["anotou"] == [True, 1, "luiz admin"]
    assert d["igual"] is False  # mesma pessoa, nada novo: não regrava o mundo à toa
    assert d["refresco"] is True  # só atualiza o "visto por último" depois de um bom tempo
    assert d["renomeou"] == [True, 1, "luiz novo", True]  # a mesma conta com outro nick não duplica
    assert d["buscaId"] == "Luiz Novo" and d["buscaNick"] == "a1" and d["buscaNada"] is None
    assert d["esqueceu"] == [True, 0] and d["esqueceNinguem"] is False
    assert d["limpaLixo"] == 2
    assert d["teto"] == 120  # o mundo não grava acima de 30.000 caracteres


def test_quem_pode_silenciar_quem_inclusive_offline(d):
    # staff: membro ok, equipe NÃO, dono NÃO | admin: equipe ok, dono NÃO | dono: equipe ok, outro dono NÃO
    assert d["regras"] == ["ok", "equipe", "dono", "ok", "dono", "ok", "dono"]


def test_pedido_de_mute_tem_chave_unica_e_texto_limpo(d):
    assert d["chave"] == [True, True]
    assert d["campos"] == ["Toxeque", "spam", 1800, 0, ""]


def test_fila_descarta_lixo_e_conta_tentativas(d):
    assert d["limpaPedidos"] == ["mute", "desmute"]
    assert d["apos"] == [[["p2", 1], ["novo", 0]], 0]  # o aceito saiu, o recusado ganhou tentativa, o novo ficou intacto
    assert d["desiste"][0] == 0 and len(d["desiste"][1]) == 1


def test_o_silenciar_e_o_ban_usam_a_protecao_da_equipe_offline():
    mute = (BP / "sistemas" / "mute.js").read_text(encoding="utf-8")
    ban = (BP / "sistemas" / "banimento.js").read_text(encoding="utf-8")
    assert "alvoOffline" in mute and "decidirAlvo" in mute  # o mesmo critério para online e offline
    assert re.search(r"!alvo && alvoOffline\(nome\)\.equipe", ban)
    assert "mute_ok" in mute and '"/mc/eventos"' in mute  # espera o aceite do bot antes de esquecer o pedido
