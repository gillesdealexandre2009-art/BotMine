"""O addon só manda ao Discord os tipos de evento listados em ponte_chat.js (TIPOS). Se um sistema do addon emite um evento que o bot
entende e ele não está na lista, o evento some em silêncio (foi o que aconteceu com o log do modo Staff). Este teste pega o esquecimento."""
import glob
import re
from pathlib import Path

from cogs_minecraft import embeds

ADDON = Path(__file__).resolve().parent.parent / "addon" / "vulpus_bp" / "scripts"


def _tipos_enviados() -> set[str]:
    codigo = (ADDON / "sistemas" / "ponte_chat.js").read_text(encoding="utf-8")
    bloco = re.search(r"const TIPOS = new Set\(\[(.*?)\]\)", codigo, re.S)
    assert bloco, "não achei a lista TIPOS em ponte_chat.js"
    return set(re.findall(r'"([a-z_]+)"', bloco.group(1)))


def _tipos_emitidos() -> set[str]:
    achados: set[str] = set()
    for arq in glob.glob(str(ADDON / "**" / "*.js"), recursive=True):
        achados |= set(re.findall(r'emitir\(\s*"([a-z_]+)"', Path(arq).read_text(encoding="utf-8")))
    return achados


def test_todo_evento_emitido_que_o_bot_entende_e_enviado():
    esquecidos = (_tipos_emitidos() & set(embeds.TIPOS_EVENTO)) - _tipos_enviados()
    assert not esquecidos, f"o addon emite mas não envia ao Discord: {sorted(esquecidos)} (adicione em ponte_chat.js > TIPOS)"


def test_modo_staff_chega_ao_canal_de_log():
    assert "staff_modo" in _tipos_enviados() and "staff_modo" in embeds.TIPOS_EVENTO
