"""Arcade e Skybound: estruturas, máquinas, pontos de referência e ligação nos painéis estão coerentes."""
import json
import re
from pathlib import Path

ADDON = Path(__file__).resolve().parent.parent / "addon"
BP, RP = ADDON / "vulpus_bp", ADDON / "vulpus_rp"


def test_estruturas_e_geo():
    geo = (BP / "scripts/sistemas/arcade_geo.js").read_text(encoding="utf-8")
    for nome in ("portal_arcade", "arcade_hub", "skybound_hub", "ilha_pessoal"):
        arq = BP / "structures/vulpus" / f"{nome}.mcstructure"
        assert arq.exists() and arq.stat().st_size > 1000, nome
        assert f'"{nome}"' in geo
    dados = json.loads(re.search(r"Object\.freeze\((\{.*\})\);", geo, re.S).group(1))
    for nome, g in dados.items():
        assert all(0 < n <= 64 or nome == "skybound_hub" for n in g["tamanho"][::2]), nome  # 64x256x64 por estrutura (o hub aéreo é alto)
        assert all(n <= 256 for n in g["tamanho"])
    assert {"chegada", "saida", "maquina_skybound"} <= set(dados["arcade_hub"]["ancoras"])
    assert {"arco_ilha", "arco_arcade", "chegada"} <= set(dados["skybound_hub"]["ancoras"])


def test_maquinas_tres_temas_duas_partes():
    for tema in ("skybound", "backrooms", "hunter"):
        for parte in ("baixo", "topo"):
            b = json.loads((BP / f"blocks/maquina_{tema}_{parte}.json").read_text(encoding="utf-8"))["minecraft:block"]
            assert b["description"]["identifier"] == f"vulpus:maquina_{tema}_{parte}"
            assert "minecraft:placement_direction" in b["description"]["traits"]
            assert (RP / f"textures/blocks/maquina_{tema}_{parte}.png").exists()


def test_sistema_ligado_nos_paineis_e_neblinas():
    main = (BP / "scripts/main.js").read_text(encoding="utf-8")
    assert 'import "./sistemas/arcade.js";' in main
    dono = (BP / "scripts/sistemas/dono.js").read_text(encoding="utf-8")
    assert "menuArcadeDono" in dono and "menuKits" in dono  # as novidades também estão no Painel de Dono, não só em comando
    arc = (BP / "scripts/sistemas/arcade.js").read_text(encoding="utf-8")
    assert 'DIM_ARCADE = "vulpus:arcade"' in arc and 'DIM_SKY = "vulpus:skybound"' in arc and "registerCustomDimension" in arc
    for f in ("arcade", "skybound"):
        d = json.loads((RP / f"fogs/{f}.json").read_text(encoding="utf-8"))
        assert d["minecraft:fog_settings"]["description"]["identifier"] == f"vulpus:nevoa_{f}"


def test_progressao_painel_e_sem_monstros():
    arc = (BP / "scripts/sistemas/arcade.js").read_text(encoding="utf-8")
    for trecho in ("menuPainelIlha", "darEssencia", "LOJA", "podeVoarAqui", "hasTypeFamily(\"mob\")", "manterTexto", "ancoras.pier"):
        assert trecho in arc, trecho
    geo = (BP / "scripts/sistemas/arcade_geo.js").read_text(encoding="utf-8")
    assert '"pier"' in geo  # o píer da ilha devolve à Praça
