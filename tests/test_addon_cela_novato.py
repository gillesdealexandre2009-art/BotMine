"""Cela do novato (tutorial trancado) e atalhos novos do Painel de Administração: fiação e textos do addon (sem rodar o jogo)."""
import re
from pathlib import Path

BP = Path(__file__).resolve().parents[1] / "addon" / "vulpus_bp" / "scripts"


def ler(rel: str) -> str:
    return (BP / rel).read_text(encoding="utf-8").replace("\r\n", "\n")


def test_missoes_antigas_mantem_o_bit_e_as_novas_entram_no_fim():
    t = ler("textos/novato.js")
    ids = re.findall(r'\{ id: "(\w+)", o: (\d+), obrig: (true|false)', t)
    assert [i for i, _, _ in ids] == ["menu", "diaria", "casa", "cla", "masmorra", "guardiao", "esq", "feira"]  # os 6 primeiros não mudam de bit
    ordens = [int(o) for _, o, _ in ids]
    assert sorted(ordens) == list(range(1, 9))  # ordem na tela sem repetição
    assert dict((i, ob) for i, _, ob in ids)["guardiao"] == "false"  # a Raposa Mãe é bônus: não segura a cela


def test_menu_vira_a_cela_so_para_quem_esta_trancado():
    m = ler("sistemas/menu.js")
    assert "emTutorial(player)" in m and "abrirCela(player)" in m
    assert m.index("emTutorial(player)") < m.index("new Hub()")  # decide antes de montar o menu inteiro
    n = ler("sistemas/novato.js")
    assert "if (!config().tutorialTrancado || ((ehStaff(player) || ehDono(player)) && !player.hasTag(TAG_TESTE_NOVATO))) return false;" in n  # equipe nunca fica presa (só com a tag de teste)
    assert "dadosJogador(player).primeira >= desde()" in n  # quem já jogava não passa pelo tutorial
    assert "registrarTrancaTutorial(emTutorial)" in n


def test_pular_nao_paga_caudas_e_libera():
    n = ler("sistemas/novato.js")
    corpo = n[n.index("export function pularTutorial"):n.index("/**\n * Confere as missões")]
    assert "e.p = true" in corpo and "e.l = true" in corpo and "e.fim = true" in corpo
    assert "adicionarCaudas" not in corpo and "novatoBonus" not in corpo  # pular = sem moedas
    c = ler("sistemas/tutorial_cela.js")
    assert "CELA_BOTAO_PULAR" in c and "confirmar(" in c and "pularTutorial(p)" in c


def test_saida_do_lobby_fecha_no_portal_e_no_rtp():
    r = ler("sistemas/rtp.js")
    assert r.count("trancadaNoTutorial(player)") == 2  # /rtp e o portal de saída
    assert "CELA_SAIDA_BLOQUEADA" in r


def test_missoes_novas_sao_detectadas_e_pagam_100():
    cfg = ler("config.js")
    assert "novatoCaudas: 100" in cfg and "tutorialTrancado: true" in cfg
    assert 'marcarFeito(p, "esq")' in ler("sistemas/mao_esquerda.js")
    n = ler("sistemas/novato.js")
    assert 'case "esq":' in n and 'case "feira":' in n and "emMinigame(p)" in n
    assert "textos.MISSOES.every((m, i) => !m.obrig || e.m & (1 << i))" in n  # a cela abre quando as obrigatórias estão feitas
    assert "tutorialTrancado" in ler("sistemas/staff.js") and "tutorialTrancado:" in ler("textos/staff.js")


def test_atalhos_da_equipe_no_painel_de_administracao():
    a = ler("sistemas/menu_admin.js")
    for trecho in ("menuSilenciar", "menuVerInventario", "menuEnd(p, v)"):
        assert trecho in a, trecho


def test_dono_reinicia_o_progresso_de_novato_de_uma_pessoa():
    c = ler("sistemas/tutorial_cela.js")
    assert 'nome: "novatoreset"' in c and "ehDono(p)" in c and 'tipo: "jogador"' in c
    assert "reiniciarNovato(alvo)" in c and "reiniciarIntroDe(alvo)" in c
    i = ler("sistemas/intro_dimensao.js")
    corpo = i[i.index("export function reiniciarIntroDe"):i.index("/** Fim da introdução: marca como feita")]
    assert "TAG_INTRO_FEITA" in corpo and "TAG_CHEGADA_PENDENTE" in corpo and "j.primeira = Date.now()" in corpo and "iniciarIntro(player)" in corpo
    assert "adicionarCaudas" not in corpo and "setBalance" not in corpo  # não mexe em dinheiro nem itens
    n = ler("sistemas/novato.js")
    assert "export function reiniciarNovato" in n and "{ m: 0, fim: false, a: false, l: false, p: false }" in n


def test_novato_que_ja_tinha_entrado_antes_tambem_e_levado_e_o_motivo_vai_para_o_log():
    b = ler("sistemas/boas_vindas.js")
    assert "if (iniciarIntro(player)) return;" in b and "introDevida(player)" in b
    # uma recusa do teletransporte NÃO faz o novato pular a introdução: tenta de novo a cada 4 s (só cai no fluxo antigo se a intro não vale para ele)
    corpo = b[b.index("function levarParaIntro"):b.index("function receber")]
    assert "levarParaIntro(player, tentativa + 1)" in corpo and "aguardarVinculo(player, concluirChegada)" in corpo
    assert corpo.index("introDevida(player)") < corpo.index("iniciarIntro(player)") < corpo.index("tentativa + 1")
    assert "p.hasTag(TAG_CHEGADA_PENDENTE)" in ler("sistemas/intro_dimensao.js")  # enquanto espera, o vínculo não o trava
    i = ler("sistemas/intro_dimensao.js")
    assert "não foi levado: o fluxo não está valendo" in i and "o teletransporte foi recusado" in i


def test_blocos_temporarios_da_masmorra_tem_nome_valido_no_bedrock():
    """Erro real do log do servidor (153 vezes em um golpe do andar 2): 'Block type minecraft:red_nether_bricks not found'. No Bedrock o nome é no singular."""
    t = ler("sistemas/masm_terreno.js")
    ids = re.findall(r'"(minecraft:[a-z_]+)"', t[t.index("export const BLOCO_DO_ANDAR"):t.index("/** @type {Map<string, Bloco>} */")])
    assert len(ids) == 5 and "minecraft:red_nether_brick" in ids and "minecraft:red_nether_bricks" not in ids
    validos = {"minecraft:packed_mud", "minecraft:red_nether_brick", "minecraft:deepslate_bricks", "minecraft:calcite", "minecraft:crimson_planks"}
    assert set(ids) == validos


def test_reset_total_de_um_jogador_com_backup_confirmacao_e_sem_apagar_cargos():
    r = ler("sistemas/reset_jogador.js")
    assert 'nome: "resetjogador"' in r and "ehDono(p)" in r and "confirmar" in r
    assert r.index("guardarBackup(") < r.index("apagarDadosDoJogador(")  # o backup vem antes de apagar
    assert "id.length < 8" in r  # id curto demais não arrisca apagar o que não é da pessoa
    assert "chave.includes(id)" in r and "chave !== CHAVE_BACKUP" in r
    # só as tags da chegada voltam ao começo: nada de cargo, dono ou equipe
    tags = re.search(r"TAGS_DA_CHEGADA = \[(.*?)\]", r).group(1)
    assert set(re.findall(r'"([^"]+)"', tags)) == {"vulpus:intro_feita", "vulpus:intro_aventura", "vulpus:chegada_pendente"}
    assert "TAG_TESTE_NOVATO" in r and "sistemas/reset_jogador.js" in ler("main.js").replace('"./', '"')
    d = ler("core/db.js")
    assert "export function apagarDadosDoJogador" in d and "sujos.delete(id)" in d and "cache.delete(id)" in d  # não regrava o que acabou de apagar
    i = ler("sistemas/intro_dimensao.js")
    assert "(ehDono(p) || ehStaff(p)) && !p.hasTag(TAG_TESTE_NOVATO)" in i  # com a tag, o Dono/equipe é levado à introdução como jogador comum


def test_limparitem_so_do_dono_conta_antes_e_cobre_armadura_e_mao_esquerda():
    t = ler("sistemas/limpar_item.js")
    assert 'nome: "limparitem"' in t and "ehDono(p)" in t and "confirmar" in t
    assert "EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet, EquipmentSlot.Offhand" in t
    assert "const n = itemDe(j, id, confirmou)" in t  # sem confirmar: só conta
    assert "sistemas/limpar_item.js" in ler("main.js").replace('"./', '"')


def test_primeira_fala_e_musica_esperam_o_primeiro_passo_da_pessoa():
    i = ler("sistemas/intro_dimensao.js")
    assert "function deuPasso(p)" in i and "PASSO_MINIMO" in i and "ESPERA_MAXIMA" in i  # sem andar, começa sozinho depois de 30 s
    assert 'if (gatilho === "chegada" && !deuPasso(player)) return 0;' in i  # a fala da chegada não é marcada como tocada antes do passo
    assert "if (deuPasso(p)) iniciarMusica(p);" in i  # a música também se perdia com o jogo carregando
    assert "esquecerPasso(id)" in i and "esquecerPasso(playerId)" in i  # a próxima visita espera de novo


def test_staff_da_lista_passa_pela_introducao_como_jogador_novo_e_recebe_o_recado():
    i = ler("sistemas/intro_dimensao.js")
    assert 'SIMULAR_AO_ENTRAR = Object.freeze(["baibai2337"])' in i
    corpo = i[i.index("export function simularNovatoSeListado"):i.index("/** Encerra o teste definitivo antes do fim.")]
    assert "comecarDefinitivo(p, dim, textos.SIMULACAO_COMECOU)" in corpo and "emMinigame(p)" in corpo
    assert "setBalance" not in corpo and "adicionarCaudas" not in corpo  # nada é entregue nem gravado
    assert "simulando.has(p.id) ? GameMode.Survival" in i  # no fim, sobrevivência como um novato de verdade
    assert "textos.RECADO_KOPE" in i and "KOPE> eu te amo meu amor ksks, espero q tenha curtido OwO" in ler("textos/intro.js")
    b = ler("sistemas/boas_vindas.js")
    assert "simularNovatoSeListado(player)" in b and "if (initialSpawn)" in b


def test_foguinho_refaz_a_introducao_uma_vez_ao_entrar():
    i = ler("sistemas/intro_dimensao.js")
    assert 'REFAZER_AO_ENTRAR = Object.freeze(["foguinho1974"])' in i
    corpo = i[i.index("export function refazerIntroSeListado"):i.index("/** Encerra o teste definitivo")]
    assert "TAG_INTRO_REFEITA" in corpo and "reiniciarIntroDe(p)" in corpo and corpo.index("addTag(TAG_INTRO_REFEITA)") < corpo.index("reiniciarIntroDe(p)")
    b = ler("sistemas/boas_vindas.js")
    assert "refazerIntroSeListado(player)) reiniciarNovato(player)" in b
