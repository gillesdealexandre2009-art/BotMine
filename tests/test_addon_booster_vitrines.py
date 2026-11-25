"""Extras do Booster no jogo (temas, bandeira, frase de chegada), plataformas e vitrines do spawn: arquivos e regras coerentes."""
import json
import re
from pathlib import Path

ADDON = Path(__file__).resolve().parent.parent / "addon"
BP, RP, CHAT = ADDON / "vulpus_bp", ADDON / "vulpus_rp", ADDON / "vulpus_chat_bp"


def test_temas_booster_iguais_no_jogo_e_no_chat():
    cores = (BP / "scripts/cores.js").read_text(encoding="utf-8")
    chat = (CHAT / "scripts/formato.js").read_text(encoding="utf-8")
    for tema in ("brilhoametista", "brilhorose", "claametista", "clarose", "brilhomiku", "brilhobocchi", "clamiku", "clabocchi", "msgmiku", "msgbocchi"):
        assert re.fullmatch(r"[a-z]{1,16}", tema)  # a tag do chat só aceita letras minúsculas (até 16)
        ca = re.search(tema + r': \{ nome: "[^"]+", cores: (\[[^\]]+\]), modo: "onda", grupo: "booster"', cores)
        cb = re.search(tema + r': \{ cores: (\[[^\]]+\]), modo: "onda" \}', chat)
        assert ca and cb and ca.group(1) == cb.group(1), tema


def test_bandeira_booster_registrada_em_tudo():
    dados = (BP / "scripts/sistemas/cla_dados.js").read_text(encoding="utf-8")
    assert '"nevasca", "booster", "mikudayo", "bocchi", "knt"]' in dados and 'ESTILOS_SO_BOOSTER = Object.freeze(["booster", "mikudayo", "bocchi", "knt"])' in dados
    assert (RP / "textures/vulpus/entidades/bandeira_k_booster.png").exists() and (RP / "textures/vulpus/ui/bandeira_booster.png").exists()
    assert "bandeira_k_booster" in (RP / "entity/bandeira.entity.json").read_text(encoding="utf-8")
    assert "Texture.k14" in (RP / "render_controllers/bandeira.render_controllers.json").read_text(encoding="utf-8")
    assert (RP / "textures/vulpus/entidades/bandeira_k_mikudayo.png").exists() and (RP / "textures/vulpus/ui/bandeira_mikudayo.png").exists()
    assert "bandeira_k_mikudayo" in (RP / "entity/bandeira.entity.json").read_text(encoding="utf-8")
    ent = json.loads((BP / "entities/bandeira.json").read_text(encoding="utf-8"))["minecraft:entity"]["description"]["properties"]
    assert ent["vulpus:estilo"]["range"] == [0, 16]
    ctf = (BP / "scripts/sistemas/ctf.js").read_text(encoding="utf-8")
    assert "booster:" in ctf and "mikudayo:" in ctf and "bocchi:" in ctf  # aura de cada bandeira
    assert (RP / "textures/vulpus/entidades/bandeira_k_bocchi.png").exists() and (RP / "textures/vulpus/ui/bandeira_bocchi.png").exists()
    assert "bandeira_k_bocchi" in (RP / "entity/bandeira.entity.json").read_text(encoding="utf-8")
    assert "Texture.k15" in (RP / "render_controllers/bandeira.render_controllers.json").read_text(encoding="utf-8")


def test_plataformas_e_kits():
    for e in ("kitsune", "booster"):
        b = json.loads((BP / f"blocks/plataforma_{e}.json").read_text(encoding="utf-8"))["minecraft:block"]
        assert b["description"]["identifier"] == f"vulpus:plataforma_{e}"
        assert (RP / f"textures/blocks/plataforma_{e}.png").exists()
    kit = (BP / "scripts/sistemas/kit_apresentacao.js").read_text(encoding="utf-8")
    ids = set(re.findall(r'\["(vulpus:[a-z_]+)", \d+\]', kit))
    blocos = {p.stem for p in (BP / "blocks").glob("*.json")}
    assert ids and all(i.split(":")[1] in blocos for i in ids), ids - {f"vulpus:{b}" for b in blocos}  # todo item do kit existe


def test_vitrines_e_bypass_do_dono():
    vit = (BP / "scripts/sistemas/vitrines.js").read_text(encoding="utf-8")
    assert "bandeira_kitsune" in vit and "nomes_booster" in vit and "ehDono(player)" in vit
    assert 'e.hasTag("vulpus:vitrine")' in (BP / "scripts/sistemas/ctf.js").read_text(encoding="utf-8")  # a bandeira de enfeite não é apagada
    assert "donoPelaConfig(player.name)" in (BP / "scripts/core/permissoes.js").read_text(encoding="utf-8")
    assert 'Object.freeze(["C0brs"])' in (BP / "scripts/config.js").read_text(encoding="utf-8")


def test_botao_do_painel_lateral_e_o_proprio_toggle():
    hud = json.loads((RP / "ui/vulpus/vulpus_hud.json").read_text(encoding="utf-8"))
    controles = hud["sidebar"]["controls"]
    assert "vulpus_painel_estado@vulpus_hud.botao_painel" in controles[0]  # o nome do controle é o que o binding lê
    botao = hud["botao_painel"]  # toggle com todos os estados (sem os de hover a alavanca sumia depois do toque); funciona com duplo toque
    assert botao["type"] == "toggle" and botao["toggle_default_state"] is True and botao["focus_enabled"] is False and botao["default_focus_precedence"] == 10
    for estado in ("checked", "unchecked", "checked_hover", "unchecked_hover", "checked_locked", "unchecked_locked"):
        assert botao[f"{estado}_control"] in {list(c)[0] for c in botao["controls"]}
    b = hud["conteudo_painel"]["bindings"][0]  # um salto só: o conteúdo liga no #toggle_state do próprio interruptor
    assert b["source_control_name"] == "vulpus_painel_estado" and b["source_property_name"] == "#toggle_state" and b["target_property_name"] == "#visible"
    assert not any(k.startswith(("tb_", "van_", "grade_", "diag_", "ideia_")) for k in hud)  # nenhum botão de teste esquecido


def test_cor_de_mensagem_em_gradiente_do_booster_miku_e_bocchi():
    """Os códigos x (MikuDayo) e y (Bocchi) valem só para o Booster, no jogo e no chat, e o chat os troca por um tema (nunca manda § cru)."""
    chat = (CHAT / "scripts/canal.js").read_text(encoding="utf-8")
    fmt = (CHAT / "scripts/formato.js").read_text(encoding="utf-8")
    assert "[0-9a-hxy]" in chat and 'cor[1] === "x"' in chat and 'cor[1] === "y"' in chat
    assert 'GRADIENTE_MSG = Object.freeze({ x: "msgmiku", y: "msgbocchi" })' in fmt and "pintarTexto(" in fmt
    extras = (BP / "scripts/sistemas/kitsune_extras.js").read_text(encoding="utf-8")
    assert 'cor === "x" || cor === "y"' in extras and "rotuloCor" in extras
    vit = (BP / "scripts/sistemas/vitrines.js").read_text(encoding="utf-8")
    assert '"brilhomiku", "clamiku", "msgmiku"' in vit and '"brilhobocchi", "clabocchi", "msgbocchi"' in vit
    assert "/^[0-9a-hxy]$/" in (BP / "scripts/core/db.js").read_text(encoding="utf-8")
