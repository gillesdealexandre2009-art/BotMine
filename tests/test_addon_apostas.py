"""Regras puras das apostas em duelos (validação, limites, pote e a máquina de estados do cofre), rodando o JS de verdade em Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ARQUIVO = (Path(__file__).resolve().parent.parent / "addon/vulpus_bp/scripts/core/apostas_regras.js").as_uri()

SCRIPT = rf"""
import * as r from "{ARQUIVO}";
const lim = {{ min: 10, max: 5000 }};
const g = (c) => ({{ caudas: c }});
const nova = (tipo = "caudas", ga = g(100), gb = g(100), taxa = 0) => r.novaAposta({{ id: "x1", tipo, agoraMs: 1000, taxaPct: taxa, a: {{ id: "A", nome: "Ana", g: ga }}, b: {{ id: "B", nome: "Bia", g: gb }} }});
const trava = (a) => {{ r.comecarTravamento(a); for (const l of ["a", "b"]) {{ r.moverPerna(a, l, "retirando"); r.moverPerna(a, l, "retida"); }} return r.concluirTravamento(a, 7); }};
const out = {{}};

// ---- validações
out.caudas = [r.erroCaudas(100, lim), r.erroCaudas(5, lim), r.erroCaudas(9999, lim), r.erroCaudas(1.5, lim), r.erroCaudas(-3, lim), r.erroCaudas("10", lim), r.erroCaudas(NaN, lim), r.erroCaudas(10, lim), r.erroCaudas(5000, lim), r.erroCaudas(r.CAUDAS_TETO + 1, {{ min: 1, max: 1e12 }})];
const ag = 10 * 3600000;
out.elegivel = [r.erroElegibilidade({{ primeiraMs: 0, agoraMs: ag, nivel: 99 }}, {{ idadeHoras: 24, nivelMin: 5 }}), r.erroElegibilidade({{ primeiraMs: 1, agoraMs: ag, nivel: 99 }}, {{ idadeHoras: 24, nivelMin: 5 }}), r.erroElegibilidade({{ primeiraMs: 1, agoraMs: 30 * 3600000, nivel: 2 }}, {{ idadeHoras: 24, nivelMin: 5 }}), r.erroElegibilidade({{ primeiraMs: 1, agoraMs: 30 * 3600000, nivel: 5 }}, {{ idadeHoras: 24, nivelMin: 5 }}), r.erroElegibilidade({{ primeiraMs: 0, agoraMs: 5, nivel: 1 }}, {{ idadeHoras: 0, nivelMin: 0 }})];
out.itens = [r.erroItem({{ typeId: "minecraft:diamond_sword", travado: false, modo: "Survival" }}), r.erroItem({{ typeId: "vulpus:kitsune_sword", travado: false, modo: "Survival" }}), r.erroItem({{ typeId: "vulpus:menu", travado: false, modo: "Survival" }}), r.erroItem({{ typeId: "minecraft:stick", travado: true, modo: "Survival" }}), r.erroItem({{ typeId: "minecraft:stick", travado: false, modo: "Creative" }}), r.erroItem({{ typeId: "minecraft:stick", travado: false, modo: "Spectator" }})];
const dono = {{ own: {{ raposa: [2, 3], coruja: [1, 0], gato: [1, 0], rato: [1, 0] }}, ativos: ["coruja"], vitrine: "gato" }};
out.pets = [r.erroPet(dono, "raposa", {{}}), r.erroPet(dono, "naotem", {{}}), r.erroPet(dono, "coruja", {{}}), r.erroPet(dono, "gato", {{}}), r.erroPet(dono, "rato", {{ rato: [1, 0] }})];

// ---- limite por dupla
const mapa = {{}};
const t0 = 1_000_000;
r.anotarDupla(mapa, "A", "B", t0); r.anotarDupla(mapa, "B", "A", t0 + 60000); r.anotarDupla(mapa, "A", "B", t0 + 120000);
const lista = mapa[r.chaveDupla("A", "B")];
out.dupla = {{ chave: r.chaveDupla("B", "A") === r.chaveDupla("A", "B"), n: r.contarNaJanela(lista, t0 + 130000), no: r.duplaNoLimite(lista, t0 + 130000, 3), sem: r.duplaNoLimite(lista, t0 + 130000, 0), depois: r.duplaNoLimite(lista, t0 + 130000 + 3600000, 3), outra: r.duplaNoLimite(mapa["A|C"] ?? [], t0, 1) }};
r.anotarDupla(mapa, "X", "Y", t0 + 4 * 3600000);
out.poda = Object.keys(mapa);

// ---- pote e taxa
out.pote = [r.calcularPote(100, 0), r.calcularPote(100, 5), r.calcularPote(33, 10), r.calcularPote(1, 20), r.calcularPote(100, 99), r.calcularPote(100, -5), r.calcularPote(-4, 5)];

// ---- fluxo feliz (vencedor A, Caudas, taxa 10%)
{{
  const a = nova("caudas", g(100), g(100), 10);
  const f = {{}};
  f.e0 = a.estado;
  f.travarSemIntencao = r.moverPerna(a, "a", "retida");
  f.decidirAntes = r.decidirVencedor(a, "a");
  f.t = trava(a); f.e1 = a.estado; f.duelo = a.duelo;
  f.decidir = r.decidirVencedor(a, "a", "luta"); f.decidir2 = r.decidirVencedor(a, "a", "luta"); f.trocar = r.decidirVencedor(a, "b");
  f.reembolsoDepoisDecidida = r.decidirReembolso(a);
  f.dest = [a.p.a.dest, a.p.b.dest]; f.valor = [a.p.a.valor, a.p.b.valor]; f.soma = a.p.a.valor + a.p.b.valor;
  f.entregar = r.pernasAEntregar(a);
  f.fecharCedo = r.fecharSeConcluida(a);
  for (const l of ["a", "b"]) {{ r.moverPerna(a, l, "liquidando"); r.moverPerna(a, l, "liquidada"); }}
  f.entregarDepois = r.pernasAEntregar(a);
  f.fechou = r.fecharSeConcluida(a); f.fim = a.estado; f.aberta = r.emAberto(a); f.fecharDeNovo = r.fecharSeConcluida(a);
  out.feliz = f;
}}

// ---- reembolso em todo ponto (empate, erro, cancelamento do duelo, queda)
{{
  const f = {{}};
  const a = nova();
  f.acordada = r.decidirReembolso(a, "cancelou"); f.pernasAcordada = [a.p.a.st, a.p.b.st]; f.de = [a.p.a.dest, a.p.b.dest]; f.v = [a.p.a.valor, a.p.b.valor]; f.vencedor = a.vencedor;
  f.nada = r.pernasAEntregar(a); f.fecha = r.fecharSeConcluida(a); f.estado = a.estado;
  const b = nova("caudas", g(50), g(70)); r.comecarTravamento(b); r.moverPerna(b, "a", "retirando"); r.moverPerna(b, "a", "retida");
  f.meio = r.decidirReembolso(b, "falhou no meio"); f.meioPernas = [b.p.a.st, b.p.b.st]; f.meioEntregar = r.pernasAEntregar(b);
  const c = nova(); trava(c); f.travada = r.decidirReembolso(c, "empate"); f.travadaEntregar = r.pernasAEntregar(c); f.travadaVal = [c.p.a.valor, c.p.b.valor];
  for (const l of ["a", "b"]) {{ r.moverPerna(c, l, "liquidando"); r.moverPerna(c, l, "liquidada"); }}
  f.travadaFecha = r.fecharSeConcluida(c); f.travadaEstado = c.estado;
  const d = nova(); trava(d); r.decidirVencedor(d, "b"); f.depoisDeDecidir = r.decidirReembolso(d);
  out.reembolso = f;
}}

// ---- cancelar só antes de travar
{{
  const a = nova(); const f = {{}};
  f.cancela = r.cancelarAntesDeTravar(a); f.estado = a.estado; f.de_novo = r.cancelarAntesDeTravar(a);
  const b = nova(); r.comecarTravamento(b); f.depoisIntencao = r.cancelarAntesDeTravar(b);
  const c = nova(); trava(c); f.travada = r.cancelarAntesDeTravar(c);
  out.cancelar = f;
}}

// ---- transições ilegais e idempotência das pernas
{{
  const a = nova(); const f = {{}};
  f.liq = r.moverPerna(a, "a", "liquidando"); f.ret = r.moverPerna(a, "a", "retirando"); f.ret2 = r.moverPerna(a, "a", "retirando");
  f.volta = r.moverPerna(a, "a", "pendente"); f.fim = a.p.a.st;
  f.concluirSemTudo = r.concluirTravamento(a); f.comecar = r.comecarTravamento(a); f.comecar2 = r.comecarTravamento(a);
  f.liquidada = (() => {{ const x = nova(); trava(x); r.decidirVencedor(x, "a"); r.moverPerna(x, "a", "liquidando"); r.moverPerna(x, "a", "liquidada"); return [r.moverPerna(x, "a", "retida"), r.moverPerna(x, "a", "liquidando"), x.p.a.st]; }})();
  out.pernas = f;
}}

// ---- reconciliação depois de queda
{{
  const mk = (st) => ({{ st }});
  out.recon = {{
    itemRetirandoCom: r.reconciliarPerna(mk("retirando"), "item", {{ estruturaExiste: true }}),
    itemRetirandoSem: r.reconciliarPerna(mk("retirando"), "item", {{ estruturaExiste: false }}),
    petRetirandoSaiu: r.reconciliarPerna(mk("retirando"), "pet", {{ petComDono: false }}),
    petRetirandoFicou: r.reconciliarPerna(mk("retirando"), "pet", {{ petComDono: true }}),
    caudasRetirando: r.reconciliarPerna(mk("retirando"), "caudas", {{}}),
    itemLiqEstrutura: r.reconciliarPerna(mk("liquidando"), "item", {{ estruturaExiste: true }}),
    itemLiqSem: r.reconciliarPerna(mk("liquidando"), "item", {{ estruturaExiste: false }}),
    itemLiqMarcaChegou: r.reconciliarPerna(mk("liquidando"), "item", {{ estruturaExiste: true, marcaNoDestino: true }}),
    itemLiqMarcaNao: r.reconciliarPerna(mk("liquidando"), "item", {{ estruturaExiste: true, marcaNoDestino: false }}),
    itemLiqAdiar: r.reconciliarPerna(mk("liquidando"), "item", {{ estruturaExiste: true, adiar: true }}),
    petLiqChegou: r.reconciliarPerna(mk("liquidando"), "pet", {{ petComDestino: true }}),
    petLiqNao: r.reconciliarPerna(mk("liquidando"), "pet", {{ petComDestino: false }}),
    caudasLiq: r.reconciliarPerna(mk("liquidando"), "caudas", {{}}),
    retida: r.reconciliarPerna(mk("retida"), "item", {{ estruturaExiste: false }}),
    pendente: r.reconciliarPerna(mk("pendente"), "pet", {{}}),
  }};
  const orf = nova("item", {{ item: {{ t: "minecraft:diamond", q: 1, n: "", r: "diamante", sig: "s", est: "e" }} }}, {{ item: {{ t: "minecraft:iron_ingot", q: 3, n: "", r: "ferro", sig: "s2", est: "e2" }} }});
  trava(orf); out.orfa = {{ recuperou: r.recuperarOrfa(orf), estado: orf.estado, vencedor: orf.vencedor, entregar: r.pernasAEntregar(orf), de_novo: r.recuperarOrfa(orf) }};
  const decidida = nova(); trava(decidida); r.decidirVencedor(decidida, "a"); out.orfaDecidida = r.recuperarOrfa(decidida);
  const amb = nova(); trava(amb); r.decidirReembolso(amb); amb.p.a.st = "ambigua"; r.moverPerna(amb, "b", "liquidando"); r.moverPerna(amb, "b", "liquidada");
  out.ambigua = {{ fecha: r.fecharSeConcluida(amb), estado: amb.estado, aberta: r.emAberto(amb), entregar: r.pernasAEntregar(amb) }};
}}

// ---- itens: resumo e assinatura
{{
  const i = {{ t: "minecraft:diamond_sword", q: 1, n: "", enc: [{{ id: "minecraft:sharpness", nivel: 5 }}, {{ id: "minecraft:unbreaking", nivel: 3 }}], lore: ["x"], dano: 12 }};
  const j = {{ ...i, enc: [...i.enc].reverse() }};
  out.item = {{ resumo: r.resumirItem(i), mesmaSig: r.assinarItem(i) === r.assinarItem(j), outraSig: r.assinarItem(i) === r.assinarItem({{ ...i, q: 2 }}), nome: r.resumirItem({{ t: "minecraft:stick", q: 1, n: "Cajado", enc: [], lore: [], dano: 0 }}), est: r.idEstrutura("x1", "a") }};
  const a = nova("item", {{ item: {{ t: "minecraft:diamond", q: 2, n: "", r: "diamond", sig: "s", est: "e" }} }}, {{ item: {{ t: "minecraft:stick", q: 1, n: "", r: "stick", sig: "s", est: "e" }} }});
  const p = nova("pet", {{ pet: {{ id: "raposa", nome: "Raposa", nivel: 2, frags: 1 }} }}, {{ pet: {{ id: "gato", nome: "Gato", nivel: 1, frags: 0 }} }});
  out.descr = [r.descreverGarantia("caudas", g(50)), r.descreverGarantia("item", a.p.a.g), r.descreverGarantia("pet", p.p.a.g), r.resumoParaHistorico(a).a];
  trava(p); r.decidirVencedor(p, "b"); out.pet = {{ dest: [p.p.a.dest, p.p.b.dest], valor: [p.p.a.valor, p.p.b.valor], taxa: p.taxaPct }};
  const x = nova("item", {{}}, {{}}, 15); out.taxaSoCaudas = x.taxaPct;
  out.taxaTeto = nova("caudas", g(10), g(10), 80).taxaPct;
}}
console.log(JSON.stringify(out));
"""


def rodar() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    saida = subprocess.run([node, "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_validacoes():
    d = rodar()
    assert d["caudas"] == [None, "minimo", "maximo", "invalido", "invalido", "invalido", "invalido", None, None, "maximo"]
    assert d["elegivel"] == ["idade", "idade", "nivel", None, None]  # conta sem data de entrada nunca passa quando há exigência de idade
    assert d["itens"] == [None, "proprio", "proprio", "travado", "modo", "modo"]
    assert d["pets"] == [None, "nao_tem", "equipado", "vitrine", "adversario_tem"]


def test_limite_por_dupla_e_pote():
    d = rodar()
    dup = d["dupla"]
    assert dup["chave"] and dup["n"] == 3 and dup["no"] is True and dup["sem"] is False
    assert dup["depois"] is False and dup["outra"] is False  # passada a hora, libera; outra dupla não é afetada
    assert d["poda"] == ["X|Y"]  # o que saiu da janela é descartado
    assert d["pote"] == [
        {"pote": 200, "taxa": 0, "premio": 200},
        {"pote": 200, "taxa": 10, "premio": 190},
        {"pote": 66, "taxa": 6, "premio": 60},  # 6,6 arredonda para baixo (a favor dos jogadores)
        {"pote": 2, "taxa": 0, "premio": 2},  # 0,4 -> 0
        {"pote": 200, "taxa": 40, "premio": 160},  # taxa limitada a 20%
        {"pote": 200, "taxa": 0, "premio": 200},
        {"pote": 0, "taxa": 0, "premio": 0},
    ]


def test_fluxo_feliz_conserva_as_caudas():
    f = rodar()["feliz"]
    assert f["e0"] == "acordada" and f["travarSemIntencao"] is False and f["decidirAntes"] is False
    assert f["t"] is True and f["e1"] == "travada" and f["duelo"] == 7
    assert f["decidir"] is True and f["decidir2"] is True  # idempotente
    assert f["trocar"] is False and f["reembolsoDepoisDecidida"] is False  # decidida não muda de ideia
    assert f["dest"] == ["a", "a"]
    # pote 200 e taxa de 10% (20) sai do que o perdedor paga: o vencedor recebe 100 (o dele) + 80 = 180
    assert f["valor"] == [100, 80] and f["soma"] == 180


def test_fluxo_feliz_fecha_so_depois_de_entregar():
    f = rodar()["feliz"]
    assert f["entregar"] == ["a", "b"] and f["fecharCedo"] is False
    assert f["entregarDepois"] == [] and f["fechou"] is True and f["fim"] == "paga" and f["aberta"] is False and f["fecharDeNovo"] is True


def test_reembolso_em_todos_os_pontos():
    f = rodar()["reembolso"]
    assert f["acordada"] is True and f["pernasAcordada"] == ["anulada", "anulada"]  # nada saiu: nada a devolver
    assert f["de"] == ["a", "b"] and f["v"] == [100, 100] and f["vencedor"] == "" and f["nada"] == []
    assert f["fecha"] is True and f["estado"] == "devolvida"
    assert f["meio"] is True and f["meioPernas"] == ["retida", "anulada"] and f["meioEntregar"] == ["a"]  # só a perna que saiu volta
    assert f["travada"] is True and f["travadaEntregar"] == ["a", "b"] and f["travadaVal"] == [100, 100]
    assert f["travadaFecha"] is True and f["travadaEstado"] == "devolvida"
    assert f["depoisDeDecidir"] is False


def test_cancelar_so_antes_de_tirar_algo():
    f = rodar()["cancelar"]
    assert f["cancela"] is True and f["estado"] == "cancelada" and f["de_novo"] is True
    assert f["depoisIntencao"] is False  # a aposta já entrou em "travando": o fim certo é o reembolso, não o cancelamento
    assert f["travada"] is False


def test_transicoes_ilegais_e_idempotencia():
    f = rodar()["pernas"]
    assert f["liq"] is False and f["ret"] is True and f["ret2"] is True and f["volta"] is True and f["fim"] == "pendente"
    assert f["concluirSemTudo"] is False and f["comecar"] is True and f["comecar2"] is True
    assert f["liquidada"] == [False, False, "liquidada"]  # liquidada é definitiva


def test_reconciliacao_depois_de_queda():
    d = rodar()
    r = d["recon"]
    assert r["itemRetirandoCom"] == "retida" and r["itemRetirandoSem"] == "pendente"
    assert r["petRetirandoSaiu"] == "retida" and r["petRetirandoFicou"] == "pendente"
    assert r["caudasRetirando"] == "ambigua" and r["caudasLiq"] == "ambigua"  # sem rastro: a staff confere
    # estrutura ainda de pé e nenhuma prova de onde o item está: NUNCA volta para "retida" (era o caminho que duplicava o item); a staff confere
    assert r["itemLiqEstrutura"] == "ambigua" and r["itemLiqSem"] == "liquidada"
    assert r["itemLiqMarcaChegou"] == "liquidada" and r["itemLiqMarcaNao"] == "retida" and r["itemLiqAdiar"] == "liquidando"
    assert r["petLiqChegou"] == "liquidada" and r["petLiqNao"] == "retida"
    assert r["retida"] == "retida" and r["pendente"] == "pendente"
    o = d["orfa"]
    assert o["recuperou"] is True and o["estado"] == "decidida" and o["vencedor"] == "" and o["entregar"] == ["a", "b"] and o["de_novo"] is False
    assert d["orfaDecidida"] is False  # já decidida: continua a liquidação, não vira reembolso
    amb = d["ambigua"]
    assert amb["fecha"] is False and amb["estado"] == "decidida" and amb["aberta"] is True and amb["entregar"] == []


def test_itens_pets_e_taxa():
    d = rodar()
    assert d["item"]["resumo"] == "diamond sword [sharpness 5, unbreaking 3] (desgaste 12) (com descrição)"
    assert d["item"]["mesmaSig"] is True and d["item"]["outraSig"] is False
    assert d["item"]["nome"] == "Cajado" and d["item"]["est"] == "ap_x1_a"
    assert d["descr"] == ["50 Caudas", "2× diamond", "Raposa (nível 2)", "Ana: 2× diamond"]
    assert d["pet"] == {"dest": ["b", "b"], "valor": [0, 0], "taxa": 0}  # pet não paga taxa e vai inteiro para o vencedor
    assert d["taxaSoCaudas"] == 0 and d["taxaTeto"] == 20
