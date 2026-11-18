"""(As imagens trocadas à mão depois de revisar estão em retratos.py; rodar definir_banners.py de novo as desfaz.)
Monta banners.json e a lista de imagens (USO) de retratos.py: 5 variações por situação, cada uma com uma imagem diferente.
   python tools/banners/definir_banners.py   (depois: python tools/banners/retratos.py && node tools/banners/gerar_banners.mjs)"""
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
# situação: (título, longo?, [subtítulos x5], [imagens preferidas]); o=official_NNN, f=fanart_NNN
S = {
    "boas_vindas": ("Bem-<br>vindo(a)!", False, ["a toca está acesa", "a noite é longa por aqui", "pegue um lugar perto do fogo", "a casa é sua", "tem sempre um cantinho pra você"], ["o001", "o122", "f115", "o125", "f127", "o008", "f130"]),
    "bump": ("Hora de<br>bumpar!", False, ["ajude a toca a aparecer", "um bump por vez", "ela agradece", "mais gente na toca", "é rapidinho"], ["f012", "o141", "f056", "o118", "f009", "f002"]),
    "bump_chamada": ("Hora de<br>bumpar!", False, ["use /bump no canal", "o /bump é rapidinho", "chegou a hora", "bumpa aí?", "vai lá, a toca agradece"], ["f107", "o121", "f006", "o119", "o120", "f021"]),
    "bump_ok": ("Bump<br>feito!", False, ["obrigada, toca mais visível", "valeu pela ajuda", "até o próximo bump", "a toca agradece", "missão cumprida"], ["f074", "o133", "f102", "o135", "f148", "f121"]),
    "changelog": ("Novidades", False, ["o que mudou na toca", "coisa nova na casa", "confira o que chegou", "atualização na toca", "dá uma olhada"], ["f042", "o139", "f046", "f121", "o145", "f137"]),
    "comandos": ("Comandos", False, ["o que você pode pedir à Kiza", "tudo à mão", "a lista completa", "use sem medo", "digite / e escolha"], ["f067", "f028", "f064", "f038", "o103", "f014"]),
    "cores": ("Cores", False, ["escolha a sua", "dê cor ao seu nome", "a toca é colorida", "qual combina com você?", "uma cor pra chamar de sua"], ["f098", "o124", "f033", "o115", "o137", "f034"]),
    "dm": ("Mensagens<br>diretas", True, ["como a Kiza fala com você", "o recado chega até você", "confira suas mensagens", "a Kiza avisa por aqui", "um aviso só pra você"], ["f014", "o113", "f060", "f131", "f117", "f036"]),
    "duvidas": ("Dúvidas", False, ["pergunte sem medo", "a Kiza ajuda", "não existe pergunta boba", "tire sua dúvida", "pode chegar"], ["o026", "f058", "f092", "f096", "f065", "o012"]),
    "genero": ("Como você<br>se identifica", True, ["escolha o seu cargo", "cada um do seu jeito", "fique à vontade", "a toca é de todo mundo", "seu jeito, seu cargo"], ["f130", "f140", "f087", "o104", "f041", "f110"]),
    "idade": ("Faixa<br>etária", False, ["pra cuidarmos de todo mundo", "escolha a sua faixa", "cada idade, um cuidado", "a toca cuida de todos", "é só pra organizar"], ["o142", "f111", "o114", "f108", "o119"]),
    "infos": ("Sobre a<br>Vulpus", True, ["o servidor, a Kiza e a comunidade", "conheça a toca", "tudo sobre a Vulpus", "quem somos", "bem-vindo à casa"], ["f081", "o127", "o105", "o101", "f083", "f024"]),
    "kitsune": ("Seja um<br>Kitsune", True, ["apoie a toca", "ajude a toca a crescer", "quem apoia paga o servidor, não a vitória", "benefícios pra quem apoia", "vire Kitsune"], ["f147", "o102", "f125", "f126", "o123", "o137"]),
    "lore": ("A lenda<br>de Kiza", True, ["da cauda única ao corpo novo", "toda lenda tem um começo", "a história da toca", "uma kitsune, uma toca", "o corpo novo"], ["f097", "o144", "f139", "o147", "f087", "o146"]),
    "regras": ("Regras", False, ["o combinado da casa", "leia antes de entrar", "pra todo mundo se divertir", "o básico da convivência", "respeito em primeiro lugar"], ["f028", "o135", "f038", "o103", "f042", "f034"]),
    "tickets": ("Precisa de<br>ajuda?", True, ["abra um ticket", "a equipe te responde", "conte o que aconteceu", "estamos aqui", "é só pedir"], ["f048", "o012", "f009", "o013", "f131", "o037"]),
    "verificacao": ("Verificação", True, ["um passo e você entra", "só uma conferida", "quase lá", "falta pouco", "confirme e entre"], ["f039", "o021", "o016", "f052", "o003", "f090"]),
    "ip": ("Como<br>entrar", False, [""] * 5, ["o008", "f009", "f127", "o001", "o104", "f060"]),
}
SOBRA = ["o099", "o141", "o142", "f002", "f006", "f012", "f015", "f020", "f021", "f024", "f028", "f088", "f073", "f129", "f132", "f016", "f043"]
CENAS = ["toca", "ponte", "mercado", "lago", "heroi"]
FUNDOS = ["madeira", "noite", "azul", "carvao"]
DETALHES = ["lampiao", "fogueira", "mascara", "estrela", "bussola", "pergaminho", "presente", "cauda", "raposa", "pinheiro"]
IP_HTML = '<div class="ip"><div class="linha"><span class="rotulo">IP</span><span class="valor">plus-01.bedhosting.com.br</span></div><div class="linha"><span class="rotulo">PORTA</span><span class="valor">27151</span></div><div class="linha"><span class="rotulo">ALT</span><span class="valor pequeno">vulpus.bedrock.net.br</span></div></div>'
usadas, B, USO, n = set(), {}, {}, 0
for nome, (titulo, longo, subs, pref) in S.items():
    escolhidas = []
    for r in pref + SOBRA:
        if r not in usadas and len(escolhidas) < 5:
            escolhidas.append(r)
            usadas.add(r)
    for i, ref in enumerate(escolhidas):
        k = f"{nome}_{i + 1}"
        n += 1
        cena = CENAS[(n * 2 + i) % 5]
        cfg = {"titulo": titulo, "retrato": k, "cena": cena, "lado": "dir" if (n + i) % 2 else "esq", "fundo": FUNDOS[(n + i // 2) % 4],
               "tipo": "polaroid" if (n // 2 + i) % 2 else "madeira", "rot": [-2.5, 2, -1.5, 3, -3][(n + i) % 5], "detalhe": DETALHES[(n + i) % len(DETALHES)]}
        if subs[i]:
            cfg["sub"] = subs[i]
        if longo:
            cfg["longo"] = True
        if cena == "heroi":
            cfg["pos"] = "88% 50%"
        if nome == "ip":
            cfg.update(alto=True, longo=True, html=IP_HTML)
        B[k] = cfg
        USO[k] = ("official_" if ref[0] == "o" else "fanart_") + ref[1:]
(AQUI / "banners.json").write_text(json.dumps(B, ensure_ascii=False, indent=1), encoding="utf-8")
src = (AQUI / "retratos.py").read_text(encoding="utf-8")
ini, fim = src.index("USO = {"), src.index("SAIDA.mkdir")
novo = "USO = " + json.dumps(USO, indent=4) + "\n"
(AQUI / "retratos.py").write_text(src[:ini] + novo + src[fim:], encoding="utf-8")
print(len(B), "banners;", len(usadas), "imagens")
