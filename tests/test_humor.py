from datetime import datetime

from utils import humor


def test_humor_sem_vida_de_gente_e_chateada_calma():
    h = humor.humor_atual(datetime(2026, 10, 10, 3, 0))  # sábado, 3h da manhã
    for fingimento in ("sono", "fome", "madrugada", "acordando", "preguiçosa", "implicante"):
        assert fingimento not in h.replace("sono, fome", "")  # só a ordem de NÃO inventar sono e fome
    assert "não invente vida" in h
    bravo = humor.humor_atual(datetime(2026, 10, 7, 15, 0), chateada=True)
    assert "emburrada" in bravo and "sem rebater" in bravo and "sem dar sermão" in bravo and "nunca fria nem seca" in bravo
    assert "acolhedora" in humor.humor_atual(datetime(2026, 10, 7, 15, 0))  # fora da briga, o tom é simpático
    assert "emburrada" not in humor.humor_atual(datetime(2026, 10, 7, 15, 0))


def test_humor_do_dia_e_estavel():
    d = datetime(2026, 10, 7, 15, 0)
    assert humor.humor_atual(d) == humor.humor_atual(d)


def test_foi_grosso():
    assert humor.foi_grosso("Você é uma IDIOTA")
    assert not humor.foi_grosso("você é legal")


def test_emoji_reacao():
    assert humor.emoji_reacao("parabéns pelo niver!") in ("🎉", "👏", "🥳")
    assert humor.emoji_reacao("kkkkk") in ("😂", "💀", "😭")
    assert humor.emoji_reacao("bom dia gente") is None


def test_cache_so_para_faq():
    assert humor.precisa_cache("Kiza, como ganho caudas?")
    assert not humor.precisa_cache("kiza, como foi seu dia?")
    assert not humor.precisa_cache("como ganho caudas")  # sem pergunta
    assert humor.chave_cache("<@1> Como ganho CAUDAS?") == humor.chave_cache("kiza como ganho caudas?")
