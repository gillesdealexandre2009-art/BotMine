"""Painel da Kiza (base): módulos desligados por padrão, permissão ao vivo, auditoria, validação e endpoint de saúde com token."""
from parcerias_fakes import ADMIN_PARC, PARC1, FakeMembro
from test_portal_api import rodar, sessao
from utils import painel_modulos as PM
from site_api.painel_kiza import limpar_segredos


def test_catalogo_nasce_desligado_e_valida_limites():
    assert set(PM.MODULOS) >= {"conversa", "aprende", "antivacuo", "boas_vindas", "perguntas", "ia_propria", "limpeza_inativos"}
    cfg, erros = PM.validar_config("antivacuo", {"espera_s": 10, "teto_hora": 6, "lixo": 1})
    assert erros == {"espera_s": "use um valor entre 45 e 90"} and cfg["espera_s"] == 60 and "lixo" not in cfg
    cfg, erros = PM.validar_config("antivacuo", {"canal_id": "123", "espera_s": 75})
    assert not erros and cfg["canal_id"] == 123 and cfg["espera_s"] == 75
    assert PM.validar_config("boas_vindas", {"mensagem": "x" * 1501})[1] == {"mensagem": "texto de até 1500 caracteres"}
    assert "limpeza_inativos" not in PM.catalogo("servidor") and "limpeza_inativos" in PM.catalogo("equipe")


def test_limpar_segredos_tira_chaves_de_linhas_de_log():
    # chaves de EXEMPLO inventadas (nunca colocar chave real em teste)
    t = limpar_segredos("falhou com ptlc_EXEMPLOEXEMPLOEXEMPLO12345 e sk-ant-exemplo123456 e Bearer abc.def.ghi")
    assert "ptlc_" not in t and "sk-ant" not in t and "Bearer abc" not in t and t.count("[segredo]") == 3


def test_api_lista_tudo_desligado_exige_permissao_e_audita():
    async def corpo(cen, c):
        cen.p1.membros = {ADMIN_PARC: FakeMembro(ADMIN_PARC, cen.p1, manage_guild=True)}
        h = await sessao(cen)  # ADMIN_PARC gerencia a Toca do Lobo (a Kiza está lá)
        r = await c.get(f"/painel/api/kiza/modulos?guild_id={PARC1}", headers=h)
        d = await r.json()
        assert r.status == 200 and d["padrao"] == "tudo desligado" and all(not m["ligada"] for m in d["modulos"])
        assert "limpeza_inativos" not in {m["chave"] for m in d["modulos"]}  # só para a equipe da casa
        h2 = await sessao(cen, uid=555, guilds=())  # sem a permissão: 403
        assert (await c.get(f"/painel/api/kiza/modulos?guild_id={PARC1}", headers=h2)).status == 403
        # a lista do login ainda diz que ele gerencia, mas AO VIVO ele perdeu a permissão: 403
        cen.p1.membros[ADMIN_PARC] = FakeMembro(ADMIN_PARC, cen.p1, manage_guild=False)
        assert (await c.get(f"/painel/api/kiza/modulos?guild_id={PARC1}", headers=h)).status == 403
        cen.p1.membros[ADMIN_PARC] = FakeMembro(ADMIN_PARC, cen.p1, manage_guild=True)
        r = await c.put("/painel/api/kiza/modulos", json={"guild_id": str(PARC1), "chave": "aprende", "ligada": True}, headers=h)
        assert r.status == 409 and (await r.json())["erro"] == "em_breve"  # módulo sem código por trás não liga
        r = await c.put("/painel/api/kiza/modulos", json={"guild_id": str(PARC1), "chave": "antivacuo", "ligada": True, "config": {"espera_s": 5}}, headers=h)
        assert r.status == 400
        r = await c.put("/painel/api/kiza/modulos", json={"guild_id": str(PARC1), "chave": "antivacuo", "ligada": True, "config": {"canal_id": 21, "espera_s": 50}}, headers=h)
        assert r.status == 200 and (await r.json())["config"]["espera_s"] == 50
        assert await cen.banco.kiza_modulo_ligado(PARC1, "antivacuo") is True
        aud = await (await c.get(f"/painel/api/kiza/auditoria?guild_id={PARC1}", headers=h)).json()
        assert len(aud["registros"]) == 1 and aud["registros"][0]["chave"] == "antivacuo" and '"ligada": true' in aud["registros"][0]["depois"]
        r = await c.put("/painel/api/kiza/modulos", json={"guild_id": str(PARC1), "chave": "limpeza_inativos", "ligada": True}, headers=h)
        assert r.status == 403  # módulo da equipe: o admin de servidor parceiro não liga
        await cen.banco.kiza_apagar_servidor(PARC1)  # a Kiza saiu do servidor: o painel dele é apagado
        assert await cen.banco.kiza_modulos(PARC1) == {} and await cen.banco.kiza_auditoria(PARC1) == []

    rodar(corpo)


def test_saude_so_existe_com_token_e_nao_vaza_segredos(monkeypatch):
    async def corpo(cen, c):
        monkeypatch.delenv("KIZA_SAUDE_TOKEN", raising=False)
        assert (await c.get("/painel/api/saude")).status == 404  # sem a variável, o endpoint nem existe
        monkeypatch.setenv("KIZA_SAUDE_TOKEN", "token-de-teste-123")
        assert (await c.get("/painel/api/saude")).status == 401
        assert (await c.get("/painel/api/saude", headers={"X-Saude-Token": "errado"})).status == 401
        r = await c.get("/painel/api/saude", headers={"X-Saude-Token": "token-de-teste-123"})
        texto = await r.text()
        d = await r.json()
        assert r.status == 200 and d["versao"] and "parcerias" in d and "erros_recentes" in d and "migracao" in d
        assert "token-de-teste-123" not in texto

    rodar(corpo)


def test_navegador_do_site_consegue_fazer_a_checagem_previa_cors_do_painel():
    async def corpo(cen, c):
        for caminho in ("/painel/api/kiza/servidores", "/painel/api/kiza/modulos", "/painel/api/kiza/ia/chave", "/painel/api/kiza/boas_vindas/teste"):
            r = await c.options(caminho, headers={"Origin": "https://site-production-f47b.up.railway.app", "Access-Control-Request-Method": "PUT", "Access-Control-Request-Headers": "authorization,content-type"})
            assert r.status == 204, caminho
            assert "PUT" in r.headers["Access-Control-Allow-Methods"] and "DELETE" in r.headers["Access-Control-Allow-Methods"] and "Authorization" in r.headers["Access-Control-Allow-Headers"]

    rodar(corpo)
