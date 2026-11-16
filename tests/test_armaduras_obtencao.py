"""Como se chega às armaduras novas (Forja) e onde elas aparecem (vitrine do spawn)."""
import re
from pathlib import Path

ADDON = Path(__file__).resolve().parent.parent / "addon"
SC = ADDON / "vulpus_bp" / "scripts"
FORJA = (SC / "sistemas" / "forja_kitsune.js").read_text(encoding="utf-8")
TEMAS = (SC / "textos" / "forja_temas.js").read_text(encoding="utf-8")
VITRINES = (SC / "sistemas" / "vitrines.js").read_text(encoding="utf-8")


def test_forja_tem_o_upgrade_e_as_duas_de_booster():
    assert 'origem: "vulpus:kitsune_", destino: "vulpus:caudas_", booster: false' in TEMAS  # upgrade: de uma peça Kitsune, sem exigir Booster
    for tema in ("cristal", "mikudayo", "bocchi"):
        assert f'origem: "minecraft:netherite_", destino: "vulpus:{tema}_", booster: true' in TEMAS
    assert re.search(r'ARMADURAS = Object\.freeze\(\["helmet", "chestplate", "leggings", "boots"\]\)', TEMAS)  # só armadura


def test_booster_e_conferido_de_novo_na_confirmacao():
    assert "extra.booster && !player.hasTag(TAG_BOOSTER)" in FORJA  # nem aparece na lista
    assert "entrada.booster && !player.hasTag(TAG_BOOSTER)" in FORJA  # e vale de novo no mesmo tick da troca
    trocar = FORJA[FORJA.index("function trocar("):]
    assert trocar.index("entrada.booster && !player.hasTag(TAG_BOOSTER)") < trocar.index("container.setItem(entrada.slot, novo)")


def test_vitrine_de_armaduras_mostra_os_quatro_conjuntos():
    assert 'armaduras_kitsune: "Boneco' in VITRINES and 'armaduras_booster: "Boneco' in VITRINES
    for prefixo in ("vulpus:kitsune_", "vulpus:caudas_", "vulpus:cristal_", "vulpus:mikudayo_", "vulpus:bocchi_"):
        assert f'"{prefixo}"' in VITRINES
    assert 'tipo === "armaduras_kitsune" || tipo === "armaduras_booster"' in VITRINES and "vestirConjunto" in VITRINES
    # ninguém tira armadura nem bate nos bonecos das vitrines, em qualquer lugar
    assert "playerInteractWithEntity" in VITRINES and "entityHurt" in VITRINES and "ev.target.hasTag(TAG_VITRINE)" in VITRINES
    # o suporte de armadura não expõe "minecraft:equippable" ao script (medido): a roupa vai por replaceitem, rodado como o boneco
    assert "replaceitem entity @s slot.armor." in VITRINES and 'getComponent("minecraft:equippable")' not in VITRINES
