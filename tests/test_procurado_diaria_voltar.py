"""Contratos do addon: bônus de Procurado na diária, custo de 1.000 Caudas no /voltar e a regra do Kitsune nas regras do jogo."""
import re
from pathlib import Path

JS = Path(__file__).resolve().parent.parent / "addon" / "vulpus_bp" / "scripts"


def ler(rel):
    return (JS / rel).read_text(encoding="utf-8")


def test_configs_padrao_e_limites_da_staff():
    cfg = ler("config.js")
    assert re.search(r"procuradoDiariaPct:\s*10\b", cfg)
    assert re.search(r"voltarCusto:\s*1000\b", cfg)
    staff = ler("sistemas/staff.js")
    assert re.search(r"procuradoDiariaPct:\s*\[0,\s*50\]", staff)
    assert re.search(r"voltarCusto:\s*\[0,\s*100000\]", staff)
    assert '"procuradoDiariaPct"]' in staff and '"voltarCusto"' in staff  # aparecem num grupo do painel da staff
    rotulos = ler("textos/staff.js")
    assert "procuradoDiariaPct:" in rotulos and "voltarCusto:" in rotulos


def test_diaria_soma_bonus_de_procurado_sem_ciclo_de_import():
    caudas = ler("sistemas/caudas.js")
    assert "export function bonusDiariaProcurado" in caudas
    assert "Math.floor((premio * faixa * pct) / 100)" in caudas  # arredonda para baixo; faixa 1/2/3 = 1x/2x/3x
    assert "const premio = base + extra;" in caudas and "textos.DIARIA_OK(premio, info.proxima, novo, extra)" in caudas
    assert "cacada.js" not in caudas  # o provedor vem de core/procurado.js (sem importar a Caçada)
    proc = ler("core/procurado.js")
    assert "export function registrarFaixaProcurado" in proc and "export function faixaDoJogador" in proc
    assert "registrarFaixaProcurado(faixaProcurado);" in ler("sistemas/cacada.js")
    txt = ler("textos/caudas.js")
    assert "por estar Procurado" in txt and txt.count("por estar Procurado") >= 2  # menu e mensagem de resgate


def test_bonus_de_procurado_e_pequeno_perto_do_premio_maximo():
    cfg = ler("config.js")
    base, dia, maximo = (int(re.search(rf"{k}:\s*(\d+)", cfg).group(1)) for k in ("diariaBase", "diariaBonusDia", "diariaBonusMax"))
    pct = int(re.search(r"procuradoDiariaPct:\s*(\d+)", cfg).group(1))
    premio_maximo = base + dia * maximo
    assert premio_maximo * 3 * pct // 100 <= 20  # faixa 3 no melhor dia: no máximo ~+18 Caudas
    assert base * 1 * pct // 100 <= 2  # faixa 1 no dia 1: +2 Caudas


def test_voltar_cobra_so_quando_o_teleporte_acontece():
    tp = ler("core/teleporte.js")
    assert "cobrar" in tp and "estornar" in tp
    antes = tp.index("if (opcoes.cobrar) {")
    # a cobrança vem depois das checagens de combate e bloqueio e antes do player.teleport
    assert tp.rindex("const motivo = bloqueado(player);", 0, tp.index("player.teleport(")) < antes < tp.index("player.teleport(")
    assert "return false;" in tp[antes:antes + 120]  # cobrar() = false cancela sem teleportar
    assert "caudas.js" not in tp  # core não importa sistemas: a função vem de voltar.js

    v = ler("sistemas/voltar.js")
    assert "cobrar: cobrarVoltar" in v and "estornar: estornarVoltar" in v
    assert "saldo(player) < custo" in v and "SEM_SALDO" in v  # confere ao pedir e de novo na hora de cobrar
    assert v.count("adicionarCaudas(player, -custo)") == 1  # um único ponto de cobrança
    assert "ehStaff(player)" in v  # staff não paga
    assert "voltarCusto" in v


def test_custo_aparece_nos_botoes_e_mensagens():
    assert "rotuloCustoVoltar(player)" in ler("sistemas/menu.js")
    assert "custoVoltar(player)" in ler("sistemas/menu_teleportes.js")
    t = ler("textos/voltar.js")
    assert "DICA_MORTE = (custo)" in t and "SEM_SALDO" in t and "COBRADO" in t
    assert "DICA_MORTE(custoVoltar(deadEntity))" in ler("sistemas/voltar.js")


def test_regra_do_kitsune_nas_regras_e_nos_avisos():
    frase = "Banimento com provas por quebrar as regras"
    regras = ler("textos/regras.js")
    assert frase in regras and "sem direito a revogação nem devolução" in regras
    assert "7. Kitsune" in regras  # virou a sétima regra da lista
    for rel in ("textos/ajustes.js", "textos/kitsune.js"):
        assert frase in ler(rel), rel
    assert "textos.KITSUNE_PERDE_NO_BAN" in ler("sistemas/kitsune.js")
