"""Segurança das apostas em duelos: interruptor desligado, "devolver todas", ids, corrida da staff, reentrega, vigia, teto de saldo, identidade do item,
duplicação em "liquidando" (reproduzida e corrigida), falha de gravação, limites do dia, janela de reconexão e formulário esquecido.
Roda o código de verdade (sistemas/apostas.js e core/apostas_regras.js) em Node com um MUNDO FALSO (tests/js_stubs_apostas/seguranca.mjs): isto NÃO prova
que funciona dentro do Minecraft (durabilidade das gravações, NBT pelo armazém e a API real continuam sem prova)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "tests" / "js_stubs_apostas"
SCRIPTS = RAIZ / "addon" / "vulpus_bp" / "scripts"
REGRAS = (SCRIPTS / "core" / "apostas_regras.js").as_uri()


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    return node


@pytest.fixture(scope="module")
def d() -> dict:
    saida = subprocess.run(
        [_node(), "--import", (PASTA / "register.mjs").as_uri(), str(PASTA / "seguranca.mjs")], capture_output=True, text=True, encoding="utf-8", timeout=180, cwd=str(PASTA)
    )
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


# ---------------------------------------------------------------- regras puras
SCRIPT_REGRAS = rf"""
import * as r from "{REGRAS}";
const H = 3600000;
const out = {{}};
out.recipientes = ["minecraft:shulker_box", "minecraft:white_shulker_box", "minecraft:undyed_shulker_box", "minecraft:bundle", "minecraft:blue_bundle", "minecraft:diamond", "minecraft:shulker_shell", "minecraft:bundler"].map(r.ehRecipiente);
out.loreServidor = [r.loreDoServidor(["§8mgfrasco:x"]), r.loreDoServidor(["§8mghub:a", "x"]), r.loreDoServidor(["§7Use para beber."]), r.loreDoServidor([])];
const it = (extra) => r.erroItem({{ typeId: "minecraft:diamond_sword", travado: false, modo: "Survival", ...extra }});
out.itens = [it({{}}), it({{ servidor: true }}), it({{ conteudo: true }}), it({{ typeId: "minecraft:bundle" }}), it({{ typeId: "vulpus:x", servidor: true }}), it({{ servidor: true, travado: true }}), it({{ travado: true }}), it({{ modo: "Creative", servidor: true }})];
const lim = {{ idadeHoras: 24, nivelMin: 5, horasJogoMin: 5 }};
const ok = {{ primeiraMs: 1, agoraMs: 100 * H, nivel: 9 }};
out.elegivel = [r.erroElegibilidade({{ ...ok, tempoSeg: 6 * 3600 }}, lim), r.erroElegibilidade({{ ...ok, tempoSeg: 4 * 3600 }}, lim), r.erroElegibilidade({{ ...ok }}, lim), r.erroElegibilidade({{ ...ok }}, {{ idadeHoras: 24, nivelMin: 5 }}), r.erroElegibilidade({{ ...ok, tempoSeg: 0 }}, {{ ...lim, horasJogoMin: 0 }})];
const poc = (e) => r.assinarItem({{ t: "minecraft:potion", q: 1, n: "", enc: [], lore: [], dano: 0, pot: e }});
out.pocao = [poc("minecraft:healing:drink") === poc("minecraft:healing:drink"), poc("minecraft:healing:drink") === poc("minecraft:poison:drink"), poc("minecraft:healing:drink") === poc("minecraft:healing:splash"), r.resumirItem({{ t: "minecraft:potion", q: 1, n: "", enc: [], lore: [], dano: 0, pot: "minecraft:healing:drink" }}).includes("healing")];
const agora = 50 * H;
const lista = [{{ i: "1", t: agora - H, a: "A", b: "B", v: 100, w: "A" }}, {{ i: "2", t: agora - 2 * H, a: "B", b: "A", v: 50, w: "B" }}, {{ i: "3", t: agora - 30 * H, a: "A", b: "B", v: 999, w: "A" }}, {{ i: "4", t: agora - H, a: "A", b: "C", v: 70, w: "" }}];
out.dia = {{
  jogadorA: r.somaJogadorDia(lista, "A", agora), jogadorB: r.somaJogadorDia(lista, "B", agora), dupla: r.somaDuplaDia(lista, "A", "B", agora), contagem: r.contagemDuplaDia(lista, "B", "A", agora),
  fluxoA: r.fluxoLiquidoDia(lista, "A", "B", agora), fluxoB: r.fluxoLiquidoDia(lista, "B", "A", agora), poda: r.podarDia(lista, agora).length, lixo: r.podarDia("x", agora),
}};
const L = (o) => ({{ tetoJogador: 0, tetoDupla: 0, fluxoDupla: 0, maxDiaDupla: 0, ...o }});
out.limites = [
  r.erroLimiteDia(lista, "A", "B", 10, L({{}}), agora),
  r.erroLimiteDia(lista, "A", "B", 10, L({{ maxDiaDupla: 2 }}), agora),
  r.erroLimiteDia(lista, "A", "B", 10, L({{ maxDiaDupla: 3 }}), agora),
  r.erroLimiteDia(lista, "A", "C", 40, L({{ tetoJogador: 200 }}), agora),
  r.erroLimiteDia(lista, "A", "C", 40, L({{ tetoJogador: 260 }}), agora),
  r.erroLimiteDia(lista, "A", "B", 10, L({{ tetoDupla: 155 }}), agora),
  r.erroLimiteDia(lista, "A", "B", 5, L({{ tetoDupla: 155 }}), agora),
  r.erroLimiteDia(lista, "A", "B", 60, L({{ fluxoDupla: 100 }}), agora),
  r.erroLimiteDia(lista, "A", "B", 40, L({{ fluxoDupla: 100 }}), agora),
  r.erroLimiteDia(lista, "A", "B", 0, L({{ tetoJogador: 1, tetoDupla: 1, fluxoDupla: 1 }}), agora),
];
const nova = r.anotarNoDia([], {{ i: "n", t: agora, a: "X", b: "Y", v: 5, w: "" }}, agora);
out.anotar = [nova.length, r.marcarVencedorDia(nova, "n", "Y")[0].w, r.marcarVencedorDia(nova, "zz", "Y")[0].w];
const q = {{ quem: "A", ate: 1000, vencedor: "b" }};
out.queda = [r.resolverQueda(q, 500, false, true), r.resolverQueda(q, 500, true, true), r.resolverQueda(q, 500, true, false), r.resolverQueda(q, 1001, false, true), r.resolverQueda(q, 1001, true, true), r.resolverQueda(q, 1000, true, true)];
out.usadas = [r.quedasUsadas([agora - H, agora - 2 * H, agora - 30 * H], agora), r.quedasUsadas(undefined, agora), r.QUEDAS_POR_DIA];
const ap = (e) => ({{ estado: e, queda: undefined, duelo: 3, criada: 0 }});
out.vigia = [r.travadaSemDuelo(ap("travada"), 119_000, false), r.travadaSemDuelo(ap("travada"), 121_000, false), r.travadaSemDuelo(ap("travada"), 999_000, true), r.travadaSemDuelo(ap("decidida"), 999_000, false), r.travadaSemDuelo({{ ...ap("travada"), queda: {{ quem: "A" }} }}, 999_000, false), r.travadaSemDuelo({{ ...ap("travada"), duelo: 0 }}, 999_000, true)];
out.marca = [r.itemMarcavel(1), r.itemMarcavel(16), r.itemMarcavel(64), r.marcaDe("5_ab", "a")];
const perna = (st) => ({{ id: "A", nome: "Ana", g: {{}}, st, dest: "b", valor: 0, nota: "" }});
const liq = (f) => r.reconciliarPerna(perna("liquidando"), "item", f);
out.liquidando = [liq({{ estruturaExiste: false }}), liq({{ estruturaExiste: true }}), liq({{ estruturaExiste: true, marcaNoDestino: true }}), liq({{ estruturaExiste: true, marcaNoDestino: false }}), liq({{ estruturaExiste: true, adiar: true }}), liq({{ estruturaExiste: false, adiar: true }})];
console.log(JSON.stringify(out));
"""


def test_regras_puras_da_seguranca():
    saida = subprocess.run([_node(), "--input-type=module", "-e", SCRIPT_REGRAS], capture_output=True, text=True, encoding="utf-8", timeout=60, check=True)
    o = json.loads(saida.stdout)
    assert o["recipientes"] == [True, True, True, True, True, False, False, False]
    assert o["loreServidor"] == [True, True, False, False]
    assert o["itens"] == [None, "servidor", "conteudo", "conteudo", "proprio", "servidor", "travado", "modo"]
    assert o["elegivel"] == [None, "jogo", "jogo", None, None]
    assert o["pocao"] == [True, False, False, True]  # efeito e tipo de entrega mudam a assinatura
    assert o["dia"] == {"jogadorA": 220, "jogadorB": 150, "dupla": 150, "contagem": 2, "fluxoA": 50, "fluxoB": -50, "poda": 3, "lixo": []}  # o que passou de 24 h sai da conta
    assert o["limites"] == [None, "quantidade", None, "jogador", None, "dupla", None, "fluxo", None, None]
    assert o["anotar"] == [1, "Y", ""]
    assert o["queda"] == ["esperar", "devolver", "pagar", "pagar", "pagar", "devolver"]
    assert o["usadas"] == [2, 0, 2]
    assert o["vigia"] == [False, True, False, False, False, True]  # sem duelo ligado (0), o vigia age mesmo se alguém disser que há duelo vivo
    assert o["marca"] == [True, False, False, "5_ab:a"]
    # estrutura ainda de pé e sem prova: NUNCA "retida" (era o caminho que duplicava o item)
    assert o["liquidando"] == ["liquidada", "ambigua", "liquidada", "retida", "liquidando", "liquidada"]


# ---------------------------------------------------------------- motor
def test_desligado_nao_prende_ninguem_e_devolver_todas_e_seguro_e_idempotente(d):
    x = d["desligado"]
    assert x["travadas"] == ["string"] * 4
    assert x["novaProposta"] is None and x["novoAceite"] is None and x["avisoDesligado"] is True  # nada novo com o interruptor desligado
    assert x["pagaComDesligado"] == [600, 200]  # o que já estava aberto continua e paga
    v = x["devolver1"]
    assert (v["devolvidas"], v["emUso"], v["emDuvida"], v["jaDecididas"]) == (2, 1, 1, 0)  # item e pet voltam; duelo ao vivo e dúvida não são mexidos
    assert v["cris"] == ["minecraft:diamond_swordx1"] and v["dani"] == ["minecraft:stickx1"] and v["edu"] == ["raposa"] and v["fia"] == ["gato"] and (v["gus"], v["hal"]) == (450, 450)
    assert x["aposDevolver"] == sorted([x["id4"], "z9"]) and x["estruturas"] == 0
    assert x["devolver2"] == {"devolvidas": 0, "emUso": 1, "emDuvida": 1, "jaDecididas": 0}  # rodar de novo não muda nada
    assert x["depoisDoDuelo"] == [500, 500, ["z9"]]  # a aposta do duelo ao vivo segue o curso normal e devolve no fim


def test_ids_tem_separador_e_nunca_colidem(d):
    i = d["ids"]
    assert i["unicos"] and i["comSeparador"] and i["n"] == 12
    assert i["colisao"] == {"novo": "5_0", "diferente": True, "antigoIntacto": True}  # o índice já tinha "6_0": o novo pulou para o próximo


def test_duas_pessoas_da_staff_nao_creditam_duas_vezes(d):
    c = d["corridaStaff"]
    assert c["biaSaldo"] == 540 and c["aberta"] == [] and c["hist"] == ["paga"] and c["s1Avisado"] is True and c["log"] == 1


def test_reentregar_item_confere_marca_e_estrutura_antes(d):
    r = d["reentregar"]
    assert r["jaEntregue"] == {"bia": ["minecraft:diamond_swordx1"], "perna": "ambigua", "estruturas": 1, "aviso": True}  # a marca está com ela: não duplica
    assert r["semEstrutura"] == {"bia": [], "perna": "ambigua", "aviso": True}
    assert r["reentrega"] == {"bia": ["minecraft:diamond_swordx1"], "estruturas": 0, "fechou": True, "hist": [["paga", "b"]]}


def test_vigia_devolve_aposta_travada_sem_duelo_vivo_depois_de_2_minutos(d):
    v = d["vigia"]
    assert v["aos60s"] == {"abertas": 3, "saldos": [400, 400]}  # ainda dentro dos 2 minutos
    assert v["aos130s"]["saldos1"] == [500, 500] and v["aos130s"]["saldos3"] == [500, 500] and v["aos130s"]["saldos2"] == [400, 400]
    assert v["aos130s"]["abertas"] == [v["aos130s"]["i2"]] and v["aos130s"]["hist"] == ["devolvida", "devolvida"] and v["aos130s"]["log"] >= 2
    assert v["duelo6Vivo"]["aberta"] == [v["aos130s"]["i2"]]  # duelo vivo: o vigia não mexe, nem depois de 1 h


def test_premio_que_nao_cabe_no_saldo_espera_em_vez_de_ser_perdido(d):
    t = d["tetoSaldo"]
    assert t["depoisDePagar"] == [400, 999_999_950] and t["pernas"] == ["liquidada", "retida"] and t["aberta"] == 1 and t["aviso"] is True
    assert t["final"] == {"saldos": [400, 999_999_850], "aberta": 0, "hist": [["paga", "b"]]}  # gastou 200 e o prêmio chegou inteiro


def test_identidade_do_item_inclui_pocao_variante_e_recusa_recipientes(d):
    i = d["identidade"]
    assert i["pocaoTrocada"] == {"id": None, "estruturas": 0, "anaTem": "minecraft:poison"}  # trocou a poção entre a proposta e o aceite: nada foi tirado
    assert i["opcoes"] == 1 and "Cajado" in i["escolhida"]  # shulker, trouxa, recipiente, item de minigame e item que volta depois da morte ficam de fora
    assert i["variante"] == {"id": None, "estruturas": 0, "anaTem": ["minecraft:bannerx1"]}  # pilha incompatível (isStackableWith) mesmo com a mesma assinatura


def test_item_em_liquidando_depois_de_queda_nunca_entrega_duas_vezes(d):
    x = d["liquidando"]
    assert x["marcaNaEstrutura"] is True
    m = x["marcado"]  # REPRODUÇÃO: a regra antiga (estrutura de pé => "retida") entregaria a 2ª espada; agora há uma só
    assert m["antigoFaria"] == "retida" and m["espadasDiamante"] == 1 and m["estruturas"] == 0 and m["fechou"] is True and m["hist"] == [["paga", "b"]]
    assert x["semMarca"] == {"mk": ""} and x["empilhavel"] == {"faixas": 1, "perna": "ambigua", "aberta": 1, "log": True}  # sem marca: a staff confere, sem entregar de novo
    assert x["destinoOffline"] == {"offline": {"perna": "liquidando", "estruturas": 2}, "depois": {"espadas": 1, "estruturas": 0, "fechou": True}}
    assert x["marcaPerdida"]["marcaGravada"] == "false" and x["marcaPerdida"]["log"] is True and x["marcaPerdida"]["espadas"] == 2 and x["marcaPerdida"]["proximaMk"] == ""


def test_falha_de_gravacao_para_tudo_e_a_staff_retoma_ou_devolve(d):
    g = d["gravar"]
    assert g["intencao"] == {"id": None, "saldos": [500, 300], "aberta": []}  # nem a intenção gravou: nada saiu e nada ficou aberto
    c = g["travarCongela"]["congelada"]
    assert c["id"] is None and c["saldos"] == [400, 300] and len(c["aberta"]) == 1 and c["aviso"] and c["logCongelou"]  # a garantia saiu e o registro não gravou: congela, não devolve "de cabeça"
    assert g["travarCongela"]["depoisDeDevolver"] == {"saldos": [500, 300], "aberta": [], "hist": ["devolvida"]}
    p = g["pagamentoCongela"]
    assert p["congelada"] == {"saldos": [400, 200], "aberta": p["congelada"]["aberta"], "pagou": False} and len(p["congelada"]["aberta"]) == 1  # não pagou
    assert p["aindaNaoGrava"] == {"saldos": [400, 200], "aberta": 1}  # retomar sem o mundo gravar não muda nada
    assert p["depoisDeRetomar"] == {"saldos": [600, 200], "aberta": [], "hist": [["paga", "a"]]}  # pagou uma vez só


def test_limites_do_dia_tempo_de_jogo_e_staff(d):
    a = d["abuso"]
    assert a["horasJogo"] == {"id": None, "aviso": True}
    assert a["staff"] == {"bloqueada": None, "aviso": True, "liberada": "string"}
    assert a["tetoJogador"] == {"primeira": "string", "segunda": None, "aviso": True, "depoisDe25h": "string"}  # passadas 24 h, o limite zera
    assert a["tetoDupla"]["segunda"] is None and a["tetoDupla"]["aviso"] is True
    assert a["fluxo"] == {"primeira": "string", "segunda": None, "aviso": True, "outraDupla": "string"}
    assert a["quantidade"] == {"feitas": 2, "terceiraBarrada": True, "aviso": True}


def test_janela_de_reconexao_devolve_se_volta_a_tempo_e_paga_se_nao(d):
    q = d["queda"]
    assert q["voltaATempo"]["espera"] == {"estado": "travada", "queda": True, "saldos": [400, 400], "aviso": True}  # a decisão espera
    assert q["voltaATempo"]["saldos"] == [500, 500] and q["voltaATempo"]["hist"] == [["devolvida", ""]] and q["voltaATempo"]["usos"] == 1
    assert q["naoVolta"] == {"antes": [400, 400], "depois": [400, 600], "hist": [["paga", "b"]]}
    assert q["voltaTarde"] == {"saldos": [400, 600], "hist": [["paga", "b"]]}
    assert q["cota"] == [{"esperou": True, "fechou": True}, {"esperou": True, "fechou": True}, {"esperou": False, "fechou": True}]  # só 2 por dia
    assert q["semJanela"] == {"saldos": [400, 600], "hist": [["paga", "b"]]}


def test_formulario_esquecido_aberto_solta_a_trava_e_o_fluxo_velho_se_cancela(d):
    f = d["formulario"]
    assert f["preso"] is True and f["bloqueado"] is None and f["livreDepoisDe60s"] is True
    assert f["nova"] == "100 Caudas" and f["velha"] is None and f["avisoExpirou"] is True and f["saldo"] == 500


# ---------------------------------------------------------------- textos e ganchos
def test_textos_honestos_e_comentario_do_armazem_atualizado():
    t = (SCRIPTS / "textos" / "apostas.js").read_text(encoding="utf-8")
    assert "nada se perde" not in t.lower()
    assert "NÃO deixam rastro" in t  # a staff lê a verdade sobre as Caudas
    a = (SCRIPTS / "sistemas" / "apostas.js").read_text(encoding="utf-8")
    assert "não volta atrás" not in a and "NÃO foi provado" in a
    armazem = (SCRIPTS / "sistemas" / "leilao_armazem.js").read_text(encoding="utf-8")
    assert "Só leilao.js importa" not in armazem and "apostas.js" in armazem[:700]


def test_duelo_passa_quem_saiu_para_a_janela_de_reconexao():
    fonte = (SCRIPTS / "sistemas" / "duelos.js").read_text(encoding="utf-8")
    assert re.search(r'decidirAposta\(d\.aposta,.*eraLuta && motivo === "saiu" \? abandonouId : undefined\)', fonte)


def test_chaves_novas_tem_rotulo_faixa_e_grupo():
    cfg = (SCRIPTS / "config.js").read_text(encoding="utf-8")
    novas = ["duelosApostaHorasJogoMin", "duelosApostaMaxDiaDupla", "duelosApostaTetoDiaJogador", "duelosApostaTetoDiaDupla", "duelosApostaFluxoDiaDupla", "duelosApostaStaffPode", "duelosApostaGraceSeg"]
    for k in novas:
        assert re.search(rf"^\s*{k}:", cfg, re.M), k
    assert re.search(r"^\s*duelosApostasLigado:\s*false", cfg, re.M) and re.search(r"^\s*duelosApostaItensLigado:\s*false", cfg, re.M)
