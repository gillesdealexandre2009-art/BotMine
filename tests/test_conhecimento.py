"""Base de conhecimento da Kiza (kiza/conhecimento): montagem, trechos-chave, teto de tamanho e estabilidade do cache."""
import re

import config
from cogs import cerebro
from utils import conhecimento as k

TETO_NUCLEO_TOKENS = 15_000  # núcleo sempre presente (estimativa)
TETO_PERSONA_TOKENS = 17_000
TETO_MODULOS_TOKENS = 45_000  # todos os módulos juntos (pior caso)

# (pergunta, módulo que deve ser escolhido (ou None = núcleo), trecho que a base precisa conter)
PERGUNTAS = [
    ("qual o limite de casas?", "minecraft_geral", "limite 3 (Booster +2 = 5)"),
    ("quanto custa criar clã?", "clas", "Custo padrão: 500 Caudas"),
    ("qual canal pra reportar bug?", None, "ticket"),
    ("posso usar hack client?", "minecraft_geral", "sem hack, x-ray"),
    ("como vejo meus talentos?", "site", "habilidades"),
    ("quanto ganho no daily?", "economia_caudas", "100 Caudas no 1º dia, +10 por dia seguido"),
    ("quanto custa o kitsune?", "xp_kitsune_eventos", "R$ 15 por mês"),
    ("de quanto em quanto tempo limpa os itens do chão?", "minecraft_geral", "A cada 30 min"),
    ("qual o ip e a porta do servidor?", None, f"{config.MC_SERVIDORES[0][1]}, porta {config.MC_SERVIDORES[0][2]}"),
    ("quantas denúncias posso fazer por hora no jogo?", "minecraft_geral", "5 por hora"),
]


def _tudo() -> str:
    return k.nucleo() + "\n" + "\n".join(k.ler(m) for m in k.MODULOS)


def test_arquivos_existem_e_nucleo_montado():
    for nome in (*k.NUCLEO, *k.MODULOS):
        assert len(k.ler(nome)) > 2000, f"{nome}.md vazio ou ausente"
    nucleo = k.nucleo()
    assert "REGRAS" in nucleo and "CANAIS_E_CARGOS" in nucleo and "COMANDOS_DISCORD" in nucleo
    assert "/minecraft vincular" in nucleo and "/daily" in nucleo


def test_endereco_vem_do_config():
    for _, ip, porta in config.MC_SERVIDORES:
        assert ip in k.nucleo() and str(porta) in k.nucleo()
    assert config.MC_SITE_URL in k.nucleo()


def test_prompt_final_contem_a_base_e_nao_tem_placeholder():
    p = cerebro.PERSONA
    assert k.nucleo() in p
    assert "{SERVIDOR}" not in p and "{FAQ}" not in p and "{APARENCIA}" not in p
    assert "tiver certeza" in p and "ticket" in p


def test_tamanho_dentro_do_teto():
    assert k.estimar_tokens(k.nucleo()) <= TETO_NUCLEO_TOKENS
    assert k.estimar_tokens(cerebro.PERSONA) <= TETO_PERSONA_TOKENS
    assert k.estimar_tokens("\n".join(k.ler(m) for m in k.MODULOS)) <= TETO_MODULOS_TOKENS


def test_sem_thinking_nem_pensar_em_voz_alta():
    base = _tudo() + cerebro.PERSONA
    assert not re.search(r"</?(thinking|think|reasoning)>", base, re.IGNORECASE)
    assert "voz alta" not in base.lower()


def test_sem_dado_variavel_que_quebra_o_cache():
    """Bloco estável: sem datas, horas de 'agora', IDs de usuário ou marcas de tempo."""
    bloco = k.nucleo() + k.bloco_modulos(list(k.MODULOS))
    assert not re.search(r"\b20\d\d-\d\d-\d\d\b", bloco)  # datas ISO
    assert not re.search(r"<!--|Fonte:", bloco)  # comentários de fonte saem do prompt
    assert k.nucleo() == k.nucleo()
    assert k.bloco_modulos(["site", "clas"]) == k.bloco_modulos(["clas", "site"])  # ordem fixa


def test_perguntas_reais_escolhem_modulo_e_base_responde():
    for pergunta, modulo, trecho in PERGUNTAS:
        achados = k.modulos_para(pergunta)
        if modulo:
            assert modulo in achados, f"{pergunta!r}: esperava {modulo}, veio {achados}"
        alvo = k.nucleo() + "".join(k.ler(m) for m in achados)
        assert trecho.lower() in alvo.lower(), f"{pergunta!r}: a base não contém {trecho!r}"


def test_papo_sem_pergunta_nao_carrega_modulos_e_pergunta_vaga_leva_o_basico():
    assert k.modulos_para("kkkk boa noite gente") == []
    assert k.modulos_para("o que acha disso?") == list(k.PADRAO)
    assert k.bloco_modulos([]) == ""


def test_chamar_api_manda_modulos_em_segundo_bloco_em_cache():
    import asyncio
    from types import SimpleNamespace

    c = cerebro.Cerebro.__new__(cerebro.Cerebro)
    c._cliente = None
    c._vaga = asyncio.Semaphore(1)
    c._pausas = {}
    c._chave_morta = False
    c.metricas = cerebro.Counter()
    visto = {}

    class Msgs:
        async def create(self, **pedido):
            visto.update(pedido)
            return SimpleNamespace(usage=SimpleNamespace(), stop_reason="end_turn", content=[SimpleNamespace(type="text", text="ok")])

    api = SimpleNamespace(messages=Msgs(), beta=SimpleNamespace(messages=Msgs()))
    api.with_options = lambda **kw: api
    c._api = lambda: api  # type: ignore[method-assign]
    c._chave = staticmethod(lambda: "x")  # type: ignore[method-assign]
    c._guild_padrao = lambda: 0  # type: ignore[method-assign]
    old = cerebro.config.CEREBRO_MODELO
    cerebro.config.CEREBRO_MODELO = "modelo-qualquer"
    try:
        out = asyncio.run(c._chamar_api("SIS", "oi", extra="EXTRA"))
    finally:
        cerebro.config.CEREBRO_MODELO = old
    assert out == "ok"
    blocos = visto["system"]
    assert [b["text"] for b in blocos] == ["SIS", "EXTRA"] and all("cache_control" in b for b in blocos)
