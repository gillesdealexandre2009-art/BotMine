"""Testes unitários do cartão de perfil da Kiza."""
from io import BytesIO

from PIL import Image

from utils.cartao_perfil import renderizar_cartao_perfil


def _renderizar(**extras):
    dados = {
        "nome": "[KNT] Shebutler",
        "titulo": "Raposa Lunar",
        "saldo": 205,
        "nivel": 17,
        "xp_total": 16700,
        "sequencia": 1,
    }
    dados.update(extras)
    return renderizar_cartao_perfil(**dados)


def test_cartao_e_png_com_dimensoes_do_template():
    resultado = _renderizar()
    imagem = Image.open(BytesIO(resultado))
    assert imagem.format == "PNG"
    assert imagem.size == (1672, 941)
    assert imagem.mode == "RGB"


def test_cartao_aceita_duelos_dupla_e_pvp():
    resultado = _renderizar(
        duelo={"divisao": "Filhote", "elo": 905, "v": 5, "d": 12},
        dupla="Kope",
        pvp={"kills": 24, "mortes": 8},
    )
    assert resultado.startswith(b"\x89PNG\r\n\x1a\n")


def test_cartao_renderiza_sem_avatar_e_sem_historico():
    resultado = _renderizar(nome="Um nome muito comprido que precisa caber", avatar_bytes=None, duelo=None, dupla=None, pvp=None)
    assert len(resultado) > 100_000
