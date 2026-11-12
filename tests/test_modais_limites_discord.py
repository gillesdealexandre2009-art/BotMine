"""Limites do Discord para campos de modal: rótulo até 45 caracteres e placeholder até 100. Passar disso faz o Discord recusar abrir o modal
(o botão parece "não funcionar"). Confere todos os TextInput escritos nos cogs, sem precisar instanciar nada."""
import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _textos(no: ast.Call, nome: str):
    for kw in no.keywords:
        if kw.arg == nome and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
            return kw.value.value
    return None


def test_todo_text_input_respeita_os_limites():
    erros = []
    for arq in sorted((RAIZ / "cogs").glob("*.py")) + sorted((RAIZ / "cogs_minecraft").glob("*.py")):
        for no in ast.walk(ast.parse(arq.read_text(encoding="utf-8"))):
            if isinstance(no, ast.Call) and getattr(no.func, "attr", "") == "TextInput":
                rotulo, dica = _textos(no, "label"), _textos(no, "placeholder")
                if rotulo is not None and len(rotulo) > 45:
                    erros.append(f"{arq.name}:{no.lineno} rótulo com {len(rotulo)} caracteres: {rotulo}")
                if dica is not None and len(dica) > 100:
                    erros.append(f"{arq.name}:{no.lineno} placeholder com {len(dica)} caracteres")
    assert not erros, "\n".join(erros)
