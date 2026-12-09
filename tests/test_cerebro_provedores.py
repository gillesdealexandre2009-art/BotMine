"""Camada de provedores do Cérebro v2: sem rede e sem chave (postar falso)."""
import asyncio

from cerebro import provedores as P

ENV = {"GOOGLE_API_KEY": "AIzaFAKE", "NVIDIA_API_KEY": "nvapi-FAKE", "OPENROUTER_API_KEY": "sk-or-FAKE"}


def ok(texto="oi"):
    return 200, {}, {"choices": [{"message": {"content": texto}}], "usage": {"prompt_tokens": 5, "completion_tokens": 2}}


def rodar(roteador, **kw):
    return asyncio.run(roteador.completar([{"role": "user", "content": "oi"}], **kw))


def test_detecta_provedor_pelo_prefixo():
    assert P.detectar_provedor("AIzaXXX") == "google" and P.detectar_provedor("AQ.Ab8X") == "google"
    assert P.detectar_provedor("nvapi-X") == "nvidia" and P.detectar_provedor("gsk_X") == "groq"
    assert P.detectar_provedor("sk-or-v1-X") == "openrouter" and P.detectar_provedor("vck_X") == "vercel"
    assert P.detectar_provedor("sk-ant-X") is None and P.detectar_provedor("") is None


def test_cadeia_so_com_chave_gratis_primeiro_e_principal_manda():
    c = P.montar_cadeia(ENV)
    assert [p.provedor for p in c] == ["google", "nvidia", "openrouter"]
    c = P.montar_cadeia({**ENV, "CEREBRO_PROVEDOR": "nvidia", "CEREBRO_MODELO": "outro-modelo"})
    assert c[0].provedor == "nvidia" and c[0].modelo == "outro-modelo" and [p.provedor for p in c].count("nvidia") == 1
    c = P.montar_cadeia({**ENV, "GROQ_API_KEY": "gsk_FAKE", "CEREBRO_FALLBACKS": "groq:llama-x"})
    assert ("groq", "llama-x") in [(p.provedor, p.modelo) for p in c]
    # Vercel sem modelo definido não entra (não há padrão); Groq entra com o padrão
    assert "vercel" not in [p.provedor for p in P.montar_cadeia({**ENV, "VERCEL_AI_GATEWAY_KEY": "vck_FAKE"})]
    assert P.montar_cadeia({}) == []


def test_resposta_boa_vem_do_primeiro_e_registra_uso():
    vistos = []

    async def postar(url, cab, corpo):
        vistos.append((url, corpo["model"]))
        return ok("tudo certo")

    r = P.Roteador(P.montar_cadeia(ENV), ENV, postar=postar)
    resp = rodar(r)
    assert resp.texto == "tudo certo" and resp.provedor == "google" and resp.entrada == 5 and resp.saida == 2
    assert vistos == [("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "gemini-3.1-flash-lite")]
    assert r.contagem["google"]["ok"] == 1


def test_limite_429_passa_para_o_proximo_e_deixa_o_primeiro_de_molho():
    chamadas = []

    async def postar(url, cab, corpo):
        chamadas.append(url)
        if "googleapis" in url:
            return 429, {"retry-after": "60"}, None
        return ok("do nvidia")

    r = P.Roteador(P.montar_cadeia(ENV), ENV, postar=postar)
    assert rodar(r).provedor == "nvidia"
    n = len(chamadas)
    assert rodar(r).provedor == "nvidia" and len(chamadas) == n + 1  # o Google nem foi tentado de novo (de molho)
    assert r.contagem["google"]["limite"] == 1 and "de molho" in r.resumo()


def test_chave_recusada_para_de_tentar_e_nao_vaza_a_chave():
    async def postar(url, cab, corpo):
        return (401, {}, None) if "googleapis" in url else ok()

    r = P.Roteador(P.montar_cadeia(ENV), ENV, postar=postar)
    rodar(r)
    assert "google" in r.chave_morta and "AIzaFAKE" not in r.resumo()


def test_tudo_falhando_devolve_none_para_o_cog_usar_frase_fixa():
    async def postar(url, cab, corpo):
        if "nvidia" in url:
            raise P.ErroProvedor("rede", "TimeoutError")
        return {"google": (500, {}, None)}.get("google") if "googleapis" in url else (200, {}, {"choices": [{"message": {"content": "  "}}]})

    r = P.Roteador(P.montar_cadeia(ENV), ENV, postar=postar)
    assert rodar(r) is None
    assert r.contagem["google"]["servidor"] == 1 and r.contagem["nvidia"]["rede"] == 1 and r.contagem["openrouter"]["vazio"] == 1


def test_corpo_estranho_e_tratado():
    async def postar(url, cab, corpo):
        return 200, {}, {"nada": 1}

    r = P.Roteador(P.montar_cadeia({"GOOGLE_API_KEY": "AIzaFAKE"}), {"GOOGLE_API_KEY": "AIzaFAKE"}, postar=postar)
    assert rodar(r) is None and r.contagem["google"]["resposta"] == 1


def test_balde_limita_por_minuto_e_devolve_fichas():
    t = [0.0]
    b = P.Balde(2, relogio=lambda: t[0])
    assert b.tentar() and b.tentar() and not b.tentar()
    t[0] = 30.0  # meio minuto = 1 ficha de volta
    assert b.tentar() and not b.tentar()


def test_disjuntor_abre_depois_de_falhas_seguidas_e_fecha_com_o_tempo():
    t = [0.0]
    d = P.Disjuntor(limite=3, pausa=100, relogio=lambda: t[0])
    d.falhou(); d.falhou()
    assert not d.aberto
    d.falhou()
    assert d.aberto
    t[0] = 101.0
    assert not d.aberto


def test_pensamento_que_vaza_no_texto_e_removido():
    async def postar(url, cab, corpo):
        return ok("<thought>o usuário disse oi, vou responder</thought>\noi! tudo bem?")

    env = {"GOOGLE_API_KEY": "AIzaFAKE"}
    assert rodar(P.Roteador(P.montar_cadeia(env), env, postar=postar)).texto == "oi! tudo bem?"

    async def so_pensou(url, cab, corpo):
        return ok("<thought>ainda pensando e o limite de tokens acabou")

    r = P.Roteador(P.montar_cadeia(env), env, postar=so_pensou)
    assert rodar(r) is None and r.contagem["google"]["vazio"] == 1  # nada de pensamento cru para o chat


def test_timeout_por_provedor_e_painel_booster_formata():
    from cerebro import provedores as P

    assert P.timeout_para("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions") == 10.0
    assert P.timeout_para("https://integrate.api.nvidia.com/v1/chat/completions") == 25.0
    assert P.timeout_para("https://outro.exemplo/x") == P.TIMEOUT_S
    # o painel do booster mostra {user} literal (o texto explica o marcador) e não pode quebrar o .format do painel
    import textos

    for nome, valor in textos.BOOSTER_PAINEL_CAMPOS:
        nome.format(), valor.format()
    assert "{user}" in "".join(v.format() for _n, v in textos.BOOSTER_PAINEL_CAMPOS)
