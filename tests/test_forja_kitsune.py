"""Forja Kitsune: contratos do código (sem rodar o jogo): os 10 itens, a segurança da troca, o bloco, o leilão e a ausência de vantagem.

O addon roda dentro do Minecraft, então aqui conferimos o CÓDIGO: a ordem das operações, as travas, o que é preservado e o que fica
documentado como limitação. A comparação de valores dentro do jogo é o comando /vulpus:kitsuneauditoria.
"""
import json
import re
from pathlib import Path

ADDON = Path(__file__).resolve().parent.parent / "addon"
BP = ADDON / "vulpus_bp"
SISTEMA = (BP / "scripts" / "sistemas" / "forja_kitsune.js").read_text(encoding="utf-8")
TEXTOS = (BP / "scripts" / "textos" / "forja_kitsune.js").read_text(encoding="utf-8")
PECAS = ["helmet", "chestplate", "leggings", "boots", "sword", "axe", "pickaxe", "shovel", "hoe", "spear", "trident"]


def _funcao(nome: str) -> str:
    """Corpo de uma função do sistema (até a próxima declaração no começo da linha)."""
    m = re.search(rf"^(?:async )?function {nome}\(.*?^}}", SISTEMA, re.S | re.M)
    assert m, f"não achei a função {nome}"
    return m.group(0)


def test_os_onze_itens_para_kitsune():
    achadas = re.search(r"export const PECAS = Object\.freeze\(\{(.*?)\}\);", TEXTOS, re.S)
    assert achadas
    assert re.findall(r"(\w+):", achadas.group(1)) == PECAS
    # o mapa é gerado a partir das peças: netherite_<peca> -> vulpus:kitsune_<peca>, e só nessa direção
    assert "origemNetherite(peca)" in SISTEMA and "destino: `vulpus:kitsune_${peca}`" in SISTEMA  # netherite_<peca> (e o tridente do jogo para o tridente)
    assert "RECEITAS[item.typeId]" in SISTEMA and "vulpus:kitsune_" not in re.sub(r"destino: `vulpus:kitsune_\$\{peca\}`|`vulpus:kitsune_\$\{peca\}`", "", SISTEMA)


def test_sem_vantagem_e_sem_custo():
    """A forja não cobra Caudas, não dá efeito e os textos não prometem poder."""
    assert "adicionarCaudas" not in SISTEMA and "caudas.js" not in SISTEMA
    assert "addEffect" not in SISTEMA
    texto = TEXTOS.lower()
    for proibido in ("mais forte", "mais dano", "bônus", "melhor que", "superior"):
        assert proibido not in texto, proibido
    assert "mesmas propriedades" in TEXTOS and "só a aparência muda" in TEXTOS.lower()
    assert "A troca não tem volta" in TEXTOS


def test_troca_e_atomica_e_sem_await():
    corpo = _funcao("trocar")
    assert "await" not in corpo, "entre conferir o slot e trocar não pode haver await"
    # ordem: ficha -> forja -> slot conferido -> item novo montado e conferido -> setItem
    ordem = [corpo.index(x) for x in ("sessao.token !== token", "forjaValida(", "assinaturaDe(atual) !== entrada.assinatura", "montarKitsune(", "container.setItem(entrada.slot, novo)")]
    assert ordem == sorted(ordem)
    assert "player.isValid" in corpo  # desconectado: nada acontece
    assert corpo.count("container.setItem(") == 2  # a troca e a devolução do original, nada mais


def test_trava_por_jogador_e_confirmacao_de_uso_unico():
    corpo = _funcao("trocar")
    assert "ocupados.has(player.id)" in corpo and "ocupados.add(player.id)" in corpo and "ocupados.delete(player.id)" in corpo
    assert "finally" in corpo  # a trava sempre cai
    # a ficha é consumida ANTES de qualquer outra coisa: confirmação reaproveitada não passa
    assert corpo.index("sessoes.delete(player.id)") < corpo.index("forjaValida(")
    abrir = _funcao("abrirForja")
    assert "sessoes.set(player.id, sessao)" in abrir and "proximoToken++" in abrir and "ocupados.has(player.id)" in abrir
    assert "playerLeave" in SISTEMA and "sessoes.delete(playerId)" in SISTEMA
    escolher = _funcao("escolher")
    assert "sessoes.get(player.id)?.token !== token" in escolher and "assinaturaDe(item) !== entrada.assinatura" in escolher


def test_falha_devolve_o_original_e_nunca_consome_sem_conferir():
    corpo = _funcao("trocar")
    assert "container.setItem(entrada.slot, atual)" in corpo  # restaura o original
    assert "FALHOU_RESTAURADO" in corpo and "FALHOU_COPIA" in corpo
    # a cópia é conferida antes: se não bater, retorna sem mexer no inventário
    copia = _funcao("montarKitsune")
    assert "igualEncantos" in copia and "igualDano" in copia and "igualProp" in copia and "igualMeta" in copia
    assert "return igualEncantos && igualProp && igualDano && igualMeta && novo.amount === 1 ? novo : undefined" in copia
    assert "setItem" not in copia  # montar não toca no inventário


def test_propriedades_preservadas():
    copia = _funcao("montarKitsune")
    for trecho in ("nameTag", "setLore", "lockMode", "keepOnDeath", "setCanPlaceOn", "setCanDestroy", "setDynamicProperty", "addEnchantments", "dNovo.damage"):
        assert trecho in copia, trecho
    assert "maxDurability" in copia  # dano escalado se os máximos diferirem


def test_so_inventario_e_elegibilidade():
    e = _funcao("elegiveis")
    assert "item.amount === 1" in e and "RECEITAS[item.typeId]" in e
    assert "LIMITAÇÕES CONHECIDAS" in SISTEMA
    for limite in ("vestida", "tenacidade", "caminho inverso", "dano de ataque"):
        assert limite in SISTEMA.lower() or limite in SISTEMA, limite


def test_forja_so_equipe_quebra_e_nao_vai_ao_leilao():
    assert "playerBreakBlock" in SISTEMA and "ehStaff(ev.player)" in SISTEMA
    assert "explosion" in SISTEMA and "setImpactedBlocks" in SISTEMA
    leilao = (BP / "scripts" / "sistemas" / "leilao.js").read_text(encoding="utf-8")
    assert 'item.typeId !== "vulpus:forja_kitsune"' in leilao
    assert "forja_kitsune" not in (BP / "scripts" / "textos" / "loja_decor_catalogo.js").read_text(encoding="utf-8")  # não se compra


def test_integrada_e_com_comandos_de_equipe():
    main = (BP / "scripts" / "main.js").read_text(encoding="utf-8")
    assert 'import "./sistemas/forja_kitsune.js"' in main
    assert re.search(r'nome: "forjakitsune".*?staff: true', SISTEMA, re.S)
    assert re.search(r'nome: "kitsuneauditoria".*?staff: true', SISTEMA, re.S)
    auditoria = _funcao("compararPar")
    for atributo in ("maxDurability", "getDamageChance", "canAddEnchantment", "slots", "maxAmount", "getTags", "cooldown"):
        assert atributo in auditoria, atributo


def test_bloco_da_forja_valido():
    arq = BP / "blocks" / "forja_kitsune.json"
    assert arq.exists(), "rode: python tools/gerar_forja_kitsune.py --escrever"
    bloco = json.loads(arq.read_text(encoding="utf-8-sig"))["minecraft:block"]
    assert bloco["description"]["identifier"] == "vulpus:forja_kitsune"
    assert "menu_category" not in bloco["description"]  # fora do criativo: só a equipe entrega
    for chave in ("minecraft:selection_box", "minecraft:collision_box"):
        o, s = bloco["components"][chave]["origin"], bloco["components"][chave]["size"]
        assert -8 <= o[0] and o[0] + s[0] <= 8 and 0 <= o[1] and o[1] + s[1] <= 16 and -8 <= o[2] and o[2] + s[2] <= 8, chave  # o Bedrock recusa fora disto
    assert (ADDON / "vulpus_rp" / "models" / "blocks" / "forja_kitsune.geo.json").exists()
    assert (ADDON / "vulpus_rp" / "textures" / "blocks" / "forja_kitsune.png").exists()
    terreno = (ADDON / "vulpus_rp" / "textures" / "terrain_texture.json").read_text(encoding="utf-8")
    assert '"vulpus_forja_kitsune"' in terreno
    assert "tile.vulpus:forja_kitsune.name=" in (ADDON / "vulpus_rp" / "texts" / "pt_BR.lang").read_text(encoding="utf-8")


def test_modelo_da_forja_sem_z_fighting():
    """Roda o diagnóstico do motor de blocos no modelo (pula se faltar numpy/pillow)."""
    import importlib
    import sys

    try:
        importlib.import_module("numpy")
        importlib.import_module("PIL")
    except ImportError:
        import pytest

        pytest.skip("numpy/pillow indisponíveis")
    sys.path.insert(0, str(ADDON / "tools"))
    import decor_motor as M
    from forja_modelo import FORJA

    M.resolver(FORJA)
    assert M.diagnosticar(FORJA) == []
