"""Painéis de imagem (utils/painel.py): saem PNG, aguentam nomes estranhos e dados vazios."""
from io import BytesIO

from PIL import Image

from utils import painel
from utils.icones import ICONES, desenhar


def _abrir(b: bytes) -> Image.Image:
    im = Image.open(BytesIO(b))
    assert im.format == "PNG"
    return im


def test_icones_todos_desenham_com_transparencia():
    for f in ICONES:
        im = desenhar(f.__name__, 64)
        assert im.size == (64, 64)
        assert im.getchannel("A").getextrema()[1] > 0, f.__name__  # algo foi desenhado


def test_limpar_tira_emoji_e_marcacao():
    assert painel.limpar("**Helper** ✅ 🦊 ok") == "Helper ok"
    assert painel.limpar(None) == ""
    assert len(painel.limpar("a" * 500, 20)) == 20


def test_info_com_e_sem_jogo():
    com = painel.info(nome="Ana", nick="AnaMC", total="1h", maior="40min", agora="5min", visto=None, call="2h", posicoes=[("Tempo de jogo", 3, 50, "no TOP 10")], placar="ok")
    assert _abrir(com).size == (1672, 941)
    sem = painel.info(nome="Ana 🦊", nick=None, total=None, maior=None, agora=None, visto=None, call=None, posicoes=[], placar="x", sem_jogo="Você ainda não vinculou o Minecraft.")
    assert _abrir(sem).size == (1672, 941)


def test_fidelidade_cresce_com_a_quantidade_de_itens():
    itens = [(f"Item {i}", str(i), "10", i / 10, i >= 10) for i in range(11)]
    im = _abrir(painel.fidelidade(nome="Ana", itens=itens, situacao="Falta: **tudo** ✅", pronto=False))
    assert im.size[0] == 1672 and im.size[1] > 941


def test_ranking_e_rank():
    linhas = [(str(i + 1), f"Jogador {i} 🦊", f"nível {i}") for i in range(10)]
    assert _abrir(painel.ranking(titulo="Ranking de XP", linhas=linhas)).size[0] == 1672
    r = painel.rank(nome="Ana", rank_nome="Raposa Lunar", nivel=3, xp_total=120, xp_nivel=(20, 100), posicao=None, proximo="Raposa no nível 5", bonus="1,5x")
    assert _abrir(r).size == (1672, 800)
    vazio = painel.rank(nome="Ana", rank_nome="", nivel=0, xp_total=0, xp_nivel=(0, 0), posicao=None)
    assert _abrir(vazio).size == (1672, 800)
