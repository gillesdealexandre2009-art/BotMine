"""Sistema de Observadores contra um mundo FALSO em Node (blocos, raios, entidades, agendador): prova a lógica (estados, fuga, regra de nunca sumir à
vista de NINGUÉM, limpeza, frequência, vários jogadores, órfãs, orçamento de raios), não a aparência nem a física do Minecraft de verdade.

O `faceLocation` do raio é testado nos DOIS modos: relativo ao bloco (como o d.ts 2.10 documenta) e em coordenadas do mundo. O sistema não pode depender de nenhum."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent
CENARIOS = RAIZ / "observadores_harness" / "cenarios.mjs"


def rodar(seed: int, face: str = "relativo") -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    saida = subprocess.run([node, str(CENARIOS)], capture_output=True, text=True, encoding="utf-8", timeout=900, env={**os.environ, "SEED": str(seed), "FACE": face})
    assert saida.returncode == 0, saida.stderr[-3000:]
    return json.loads(saida.stdout.strip().splitlines()[-1])


@pytest.fixture(scope="module")
def d() -> dict:
    return rodar(7)


def todas(r: dict) -> list[dict]:
    return r["arvores"] + [r["aberto"], r["aproxima"], r["erroCerebro"], r["desligado"]] + r["doisEncaram"] + r["alvoSome"]


def confere_cena(r: dict, seed, face) -> None:
    for c in todas(r):
        if not c["criou"]["ok"]:
            continue
        erros = [e for e in c["erros"] if "falha de teste" not in e]  # a única exceção permitida é a injetada no cenário do erro do cérebro
        assert erros == [] and c["atravessou"] == 0, (seed, face, c["nome"], erros[:1])
        assert not c["vivoNoFim"], (seed, face, c["nome"], c["timeline"])  # saiu de cena (nada preso até o timer da entidade)
        assert all(x["visivelNoMomento"] is False for x in c["remocoes"]), (seed, face, c["nome"], c["remocoes"])  # NINGUÉM a via ao sumir
    assert r["frequencia"]["removidasVisiveis"] == 0 and r["frequencia"]["erros"] == 0
    assert r["limites"]["removidaAVista"] == 0 and r["limites"]["depois"] == 0
    assert r["spawnOutros"]["vistosPorOutro"] == 0, (seed, face, r["spawnOutros"])  # nunca nasce à vista de outro jogador
    assert "removidaAVista" not in r["varredura"] and r["varredura"]["restantes"] == 0


@pytest.mark.parametrize("seed", range(1, 13))
def test_varias_sementes_ninguem_ve_a_figura_sumir(seed):
    """Os sorteios do sistema mudam a cada semente (lugar, personalidade, rota): em todas, a regra dura vale para TODOS os jogadores."""
    confere_cena(rodar(seed), seed, "relativo")


@pytest.mark.parametrize("seed", [2, 5, 9])
def test_faceLocation_em_coordenadas_do_mundo_tambem_funciona(seed):
    """Se o faceLocation vier em coordenadas do mundo (a outra leitura possível da API), o sistema se comporta igual."""
    confere_cena(rodar(seed, "mundo"), seed, "mundo")


def estados(r):
    return [e for _, e in r["timeline"]]


def test_fuga_com_arvores_so_some_fora_da_vista(d):
    criadas = [r for r in d["arvores"] if r["criou"]["ok"]]
    assert len(criadas) >= 3, [r["criou"] for r in d["arvores"]]  # em floresta densa quase sempre acha onde aparecer
    for r in criadas:
        assert r["erros"] == [], r["erros"][:2]
        assert not r["vivoNoFim"], r  # a figura saiu de cena
        assert len(r["remocoes"]) == 1 and r["remocoes"][0]["visivelNoMomento"] is False, r["remocoes"]  # regra dura: nunca removida à vista
        assert r["atravessou"] == 0  # nunca atravessou bloco ao se mover
    fugiram = [r for r in criadas if {"procurando_cobertura", "recuando"} & set(estados(r))]
    assert len(fugiram) >= 2  # encarada, ela percebe e procura cobertura (ou recua)
    # a cobertura é DETECTADA (o faceLocation relativo não pode fazer tudo parecer "livre"): quase sempre acha rota e some em poucos segundos, sem ficar agachada
    rapidas = [r for r in criadas if r["ticks"] < 600 and "agachado" not in estados(r)]
    assert len(rapidas) >= 3, [(r["nome"], r["ticks"], estados(r)) for r in criadas]


def test_campo_aberto_agacha_e_nunca_some_a_vista(d):
    r = d["aberto"]
    assert r["criou"]["ok"], r["criou"]
    assert "agachado" in estados(r), estados(r)  # sem rota de fuga: agacha, não some à vista
    assert not r["vivoNoFim"] and len(r["remocoes"]) == 1
    assert r["remocoes"][0]["visivelNoMomento"] is False and r["erros"] == []
    assert r["ticks"] >= r["desviouEm"]  # ficou até o jogador desviar o olhar (ou o prazo de vida estourar)


def test_aproximacao_faz_fugir_sem_remocao_a_vista(d):
    r = d["aproxima"]
    assert r["criou"]["ok"], r["criou"]
    assert not r["vivoNoFim"] and len(r["remocoes"]) == 1 and r["remocoes"][0]["visivelNoMomento"] is False
    assert r["atravessou"] == 0 and r["erros"] == []


def test_dois_jogadores_encarando_nao_travam_a_figura(d):
    """O caso reproduzido na revisão: o alvo e OUTRO jogador encaram a figura parados. Ela não pode ficar presa até o timer da entidade (900 s = 18000 ticks)
    nem sumir na cara de nenhum dos dois."""
    validos = [r for r in d["doisEncaram"] if r["criou"]["ok"]]
    assert len(validos) >= 3, [r["criou"] for r in d["doisEncaram"]]  # em floresta densa quase sempre acha onde aparecer, com o outro jogador vendo
    for r in validos:
        assert r["bVe"] is True  # o segundo jogador realmente via a figura (verificador independente)
        assert not r["vivoNoFim"] and r["ticks"] < 12000, (r["nome"], r["ticks"], estados(r))
        assert len(r["remocoes"]) == 1 and r["remocoes"][0]["visivelNoMomento"] is False and r["remocoes"][0]["quemVe"] == []


def test_alvo_some_com_outro_vendo_vira_orfa_e_so_sai_oculta(d):
    """Sair, trocar de dimensão ou morrer: se alguém ainda vê a figura, ela vira órfã (continua em cena, fugindo) e só some quando ninguém a vê."""
    assert [r["nome"] for r in d["alvoSome"]] == ["alvo-sai", "alvo-dimensao", "alvo-morre"]
    for r in d["alvoSome"]:
        assert r["criou"]["ok"] and r["bVe"] is True, r
        logo = r["orfaLogo"]
        assert logo == {"ativos": 1, "orfas": 1, "aindaExiste": True}, (r["nome"], logo)  # não sumiu na hora: vira órfã
        assert r["orfaMax"] == 1 and not r["vivoNoFim"]
        assert len(r["remocoes"]) == 1 and r["remocoes"][0]["visivelNoMomento"] is False


def test_erro_no_cerebro_sai_pelo_mesmo_caminho_seguro(d):
    r = d["erroCerebro"]
    assert r["criou"]["ok"] and r["bVe"] is True
    assert any("falha de teste" in e for e in r["erros"])  # a exceção injetada foi registrada
    assert r["orfaLogo"]["orfas"] == 1 and r["orfaLogo"]["aindaExiste"] is True  # vira órfã em vez de sumir à vista
    assert not r["vivoNoFim"] and r["remocoes"][0]["visivelNoMomento"] is False


def test_sistema_desligado_leva_todos_os_estados_a_desaparecendo(d):
    r = d["desligado"]
    assert r["criou"]["ok"] and r["bVe"] is True
    assert "desaparecendo" in estados(r)
    assert not r["vivoNoFim"] and r["remocoes"][0]["visivelNoMomento"] is False


def test_figuras_sem_dono_sao_adotadas_uma_vez_e_removidas_so_fora_da_vista(d):
    v = d["varredura"]
    assert v["adotadas"] == 1 and v["orfas"] == 1  # entityLoad + entitySpawn + playerSpawn: uma só adoção
    assert v["zumbiIgnorado"] is True  # outras entidades não são tocadas
    assert v["restantes"] == 0 and v["ativosNoFim"] == 0 and "removidaAVista" not in v


def test_nunca_nasce_a_vista_de_outro_jogador(d):
    s = d["spawnOutros"]
    assert s["criados"] >= 10, s  # houve aparições suficientes para o teste valer
    assert s["vistosPorOutro"] == 0, s


def test_busca_de_rota_respeita_o_orcamento_de_raios(d):
    r = d["raios"]
    assert r["criados"] == 3 and r["erros"] == 0
    # antes: até ~900 raios numa única volta por figura. Agora: 60 para medir a vista + 180 para as rotas, somados entre figuras (mais o que a
    # última célula/jogador avaliado ainda gasta). Folga generosa, mas muito abaixo do que era.
    assert r["maxPorTick"] < 450, r


def test_jogador_sai_figura_some_e_lacos_desligam(d):
    s = d["saiu"]
    assert s["antes"]["criou"] and s["antes"]["entidades"] == 1
    assert s["depois"]["entidades"] == 0  # ninguém mais por perto: some na hora
    assert s["depois"]["tarefas"] <= s["depois"]["basal"]  # sobra só o intervalo de oportunidades


def test_limites_global_um_por_jogador_e_encerrar_todos(d):
    L = d["limites"]
    assert sum(L["oks"]) == 3 and L["ativos"] == 3  # teto global de 3 observadores
    assert any("Limite" in t for t in L["textos"])
    assert L["encerrados"] >= 3 and L["depois"] == 0  # "encerrar todos" manda sair; o que alguém via sai escondido depois, nunca à vista
    assert L["removidaAVista"] == 0


def test_frequencia_integrada_rara_e_sem_sumir_a_vista(d):
    f = d["frequencia"]
    assert f["erros"] == 0 and f["restantes"] == 0
    assert f["removidasVisiveis"] == 0
    assert f["ativosMax"] <= 1  # um único jogador: nunca mais de um observador para ele
    ap = f["aparicoesMin"]
    assert 2 <= len(ap) <= 12  # 6 h de jogo: raro (não a cada 5 minutos), mas acontece
    assert all(b - a >= 20 for a, b in zip(ap, ap[1:]))  # nunca coladas


def test_nome_da_figura_nunca_e_o_de_um_jogador_registrado_mesmo_offline(d):
    n = d["nomes"]
    assert n["livre"], n  # com 100% de chance de nome, a figura recebeu um nome fictício
    assert n["diferente"] is True and n["bloqueado"] != n["livre"], n  # o nome sorteado estava registrado: foi trocado
