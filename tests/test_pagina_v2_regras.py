"""Regras puras do bloco v2 das páginas (nada de HTML/CSS/JS livre, mídia só da própria pessoa, links só https e no domínio da rede)."""
import json

from utils import pagina_v2 as V

A, B, C, D, E, F = ("a" * 24, "b" * 24, "c" * 24, "d" * 24, "e" * 24, "f" * 24)
M = {A: "imagem", B: "video", C: "audio", D: "fonte", E: "cursor", F: "gif"}


def val(entrada, midias=M):
    return V.validar(entrada, midias)


def test_padrao_completo_e_estavel():
    v, er = val({})
    assert er == {} and v["versao"] == 2 and v["layout"] == "classico" and v["links"] == [] and v["widgets"] == []
    assert val(v)[0] == v  # idempotente: validar o que já foi validado não muda nada
    assert V.padrao() == v


def test_lista_fechada_numeros_e_cores_com_limite():
    v, _ = val({"layout": "<script>", "visual": {"cartao": {"raio": 9999, "opacidade": -5, "borda_estilo": "x"}, "cores": {"texto": "red;background:url(x)", "destaque": "#ABCDEF"},
                                              "fonte": {"tamanho": "NaN", "espaco": 99}, "efeitos": {"fundo": "fogo-real"}}})
    assert v["layout"] == "classico" and v["visual"]["cartao"]["raio"] == 40 and v["visual"]["cartao"]["opacidade"] == 0 and v["visual"]["cartao"]["borda_estilo"] == "solida"
    assert v["visual"]["cores"]["texto"] == "#f7ecdc" and v["visual"]["cores"]["destaque"] == "#abcdef"
    assert v["visual"]["fonte"]["tamanho"] == 16 and v["visual"]["fonte"]["espaco"] == 6 and v["visual"]["efeitos"]["fundo"] == "nenhum"


def test_midia_so_da_pessoa_e_do_tipo_certo():
    v, _ = val({"visual": {"fundo": {"tipo": "video", "midia": B}, "avatar": {"midia": A}, "banner": {"midia": B}, "fonte": {"familia": "personalizada", "midia": D},
                           "efeitos": {"cursor": "personalizado", "cursor_midia": E}}})
    vis = v["visual"]
    assert vis["fundo"]["tipo"] == "video" and vis["fundo"]["midia"] == B and vis["avatar"]["midia"] == A
    assert vis["banner"]["midia"] is None  # vídeo não serve de banner
    assert vis["fonte"]["familia"] == "personalizada" and vis["efeitos"]["cursor"] == "personalizado"
    # mídia de OUTRA pessoa (fora do dicionário) ou tipo errado: cai no padrão, sem quebrar
    v, _ = val({"visual": {"fundo": {"tipo": "imagem", "midia": "9" * 24}, "fonte": {"familia": "personalizada", "midia": A}, "efeitos": {"cursor": "personalizado", "cursor_midia": A}}})
    assert v["visual"]["fundo"]["tipo"] == "galeria" and v["visual"]["fonte"]["familia"] == "alegreya" and v["visual"]["efeitos"]["cursor"] == "padrao"


def test_links_so_https_no_dominio_da_rede():
    v, er = val({"links": [
        {"rede": "github", "url": "https://github.com/ana", "titulo": "Meu GitHub"},
        {"rede": "youtube", "url": "https://github.com/ana"},  # rede errada
        {"rede": "discord", "copiar": "ana#0001"},  # sem url, só copiar
        {"url": "http://youtube.com/x"},  # http
        {"url": "javascript:alert(1)"},
        {"url": "https://bit.ly/x"},  # encurtador bloqueado
        {"rede": "site"},  # nada
        {"url": "https://tiktok.com/@ana"},  # rede detectada pelo domínio
    ]})
    assert [l["rede"] for l in v["links"]] == ["github", "discord", "tiktok"]
    assert v["links"][1]["copiar"] == "ana#0001" and v["links"][1]["url"] == ""
    assert set(er) == {"links.1.url", "links.3.url", "links.4.url", "links.5.url", "links.6.url"}


def test_links_ids_unicos_e_limite():
    v, _ = val({"links": [{"id": "x", "url": "https://github.com/a"}, {"id": "x", "url": "https://github.com/b"}] + [{"url": "https://github.com/n%d" % i} for i in range(60)]})
    ids = [l["id"] for l in v["links"]]
    assert len(ids) == V.MAX_LINKS and len(set(ids)) == len(ids)


def test_texto_bloqueado_vira_erro_e_nao_passa():
    v, er = val({"links": [{"url": "https://github.com/a", "titulo": "nitro gratis aqui"}], "digitacao": {"ativo": True, "textos": ["oi", "robux grátis"]}})
    assert "links.0.titulo" in er and "digitacao.1" in er and v["digitacao"]["textos"] == ["oi"]


def test_digitacao_limites():
    v, _ = val({"digitacao": {"ativo": True, "textos": ["a"] * 30, "velocidade": 1, "pausa": 10 ** 9}})
    d = v["digitacao"]
    assert len(d["textos"]) == V.MAX_TEXTOS_DIGITACAO and d["velocidade"] == 20 and d["pausa"] == 6000
    assert val({"digitacao": {"ativo": True, "textos": []}})[0]["digitacao"]["ativo"] is False  # sem texto não liga


def test_musica_direitos_externo_e_limite():
    v, er = val({"musica": {"faixas": [
        {"titulo": "Minha", "midia": C, "direitos": True},
        {"titulo": "Sem confirmar", "midia": C},
        {"titulo": "Externa", "externo": "https://open.spotify.com/track/1"},
        {"titulo": "Golpe", "externo": "https://evil.example.com/x.mp3"},
        {"titulo": "Vazia"},
    ], "volume": 500}})
    m = v["musica"]
    assert [f["titulo"] for f in m["faixas"]] == ["Minha", "Sem confirmar", "Externa"] and m["volume"] == 100
    assert set(er) == {"musica.1.direitos", "musica.3.externo"}
    assert val({"musica": {"faixas": [{"titulo": "x", "midia": "0" * 24, "direitos": True}]}})[0]["musica"]["faixas"] == []  # áudio de outra pessoa


def test_widgets_validam_configuracao_real():
    v, er = val({"widgets": [
        {"tipo": "relogio", "config": {"fuso": "America/Recife", "formato": 12}},
        {"tipo": "relogio", "config": {"fuso": "../../etc"}},
        {"tipo": "clima", "config": {"cidade": "Recife"}}, {"tipo": "clima", "config": {"cidade": "<img>"}},
        {"tipo": "github", "config": {"usuario": "ana-dev"}}, {"tipo": "github", "config": {"usuario": "a b"}},
        {"tipo": "roblox", "config": {"usuario": "Ana_123"}},
        {"tipo": "youtube", "config": {"canal_id": "UC" + "a" * 22}}, {"tipo": "youtube", "config": {"canal_id": "abc"}},
        {"tipo": "discord_servidor", "config": {"convite": "https://discord.gg/vulpus"}},
        {"tipo": "projetos", "config": {"itens": [{"titulo": "A", "url": "https://github.com/a/b"}, {"titulo": "B", "url": "http://x.com"}]}},
        {"tipo": "habilidades", "config": {"itens": [{"nome": "Python", "nivel": 900}]}},
        {"tipo": "discord_presenca", "config": {"discord_id": "123"}},  # id é ignorado: só a própria pessoa
        {"tipo": "script", "config": {}}, {"tipo": "minecraft"}, {"tipo": "visitas", "aba": "segunda"},
    ]})
    tipos = [w["tipo"] for w in v["widgets"]]
    assert tipos == ["relogio", "relogio", "clima", "github", "roblox", "youtube", "discord_servidor", "projetos", "habilidades", "discord_presenca", "minecraft", "visitas"]
    assert v["widgets"][1]["config"]["fuso"] == "America/Sao_Paulo" and v["widgets"][0]["config"]["fuso"] == "America/Recife" and v["widgets"][0]["config"]["formato"] == 12
    assert v["widgets"][6]["config"] == {"convite": "vulpus"} and v["widgets"][9]["config"] == {} and v["widgets"][11]["aba"] == "segunda"
    assert [p["titulo"] for p in v["widgets"][7]["config"]["itens"]] == ["A"]  # o item com http foi descartado
    assert v["widgets"][8]["config"]["itens"][0]["nivel"] == 100
    assert {"widgets.3", "widgets.5", "widgets.8", "widgets.10.1"} <= set(er)


def test_fuso_valido():
    assert V.fuso_valido("America/Sao_Paulo") and V.fuso_valido("UTC") and not V.fuso_valido("Nao/Existe") and not V.fuso_valido("../x") and not V.fuso_valido(5)


def test_seo_abas_e_badges():
    v, _ = val({"seo": {"titulo": "Ana", "imagem": A, "favicon": D, "indexavel": True, "cor_tema": "#112233"}, "abas": {"ativo": True, "segunda": "Sobre"}, "badges": {"ocultos": ["evento", "<x>"]}})
    assert v["seo"]["imagem"] == A and v["seo"]["favicon"] is None and v["seo"]["indexavel"] is True and v["abas"] == {"ativo": True, "principal": "Perfil", "segunda": "Sobre"}
    assert v["badges"]["ocultos"] == ["evento"]


def test_midias_usadas_e_sem_midias():
    v, _ = val({"visual": {"avatar": {"midia": A}, "fundo": {"tipo": "video", "midia": B}}, "musica": {"faixas": [{"midia": C, "direitos": True}, {"externo": "https://youtu.be/x"}]}})
    assert V.midias_usadas(v) == {A, B, C}
    limpo, _ = val(V.sem_midias(v, V.midias_usadas(v)))
    assert V.midias_usadas(limpo) == set() and limpo["visual"]["fundo"]["tipo"] == "galeria" and len(limpo["musica"]["faixas"]) == 1


def test_resultado_serializa_em_json_puro():
    v, _ = val({"links": [{"url": "https://github.com/a"}], "widgets": [{"tipo": "visitas"}]})
    assert json.loads(json.dumps(v)) == v


def test_moldura_do_avatar():
    for m in ("aurora", "perolas", "coquette", "orbita"):
        v, e = val({"visual": {"avatar": {"midia": A, "moldura": m}}})
        assert not e and v["visual"]["avatar"]["moldura"] == m
    v, _ = val({"visual": {"avatar": {"moldura": "<script>"}}})
    assert v["visual"]["avatar"]["moldura"] == "nenhuma"
