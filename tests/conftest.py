"""Tests never spend by accident: replay is the default and only scripts/evals.py turns on `record`."""
import os
import tempfile
import pytest

os.environ.setdefault("LLM_MODE", "replay")
os.environ.setdefault("LLM_API_KEY", "unused-in-replay")
os.environ.setdefault("FIXED_NOW", "2026-03-25T10:30:00")  # a Wednesday, store open
os.environ["STATE_DIR"] = tempfile.mkdtemp(prefix="emporio-tests-")

# ---------- fila de testes do PC (15/12): a 2ª suíte só roda junto se houver RAM livre ----------

def pytest_sessionstart(session):
    """Fila de testes do PC: a regra é uma só pra todos os projetos e mora no arquivo abaixo. Onde ele não existe (CI, VPS), não há fila."""
    import runpy
    from pathlib import Path
    fila = Path.home() / ".claude" / "skills" / "melhorar-performance-do-pc" / "fila_de_testes.py"
    if fila.exists():
        runpy.run_path(str(fila))["entrar"](session)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item):
    """Teste travado (ex.: conexão que caiu) segurava a fila de testes do PC por horas (16/12): passou do limite,
    imprime onde parou e encerra a suíte, que solta a fila."""
    import faulthandler
    import os
    saida = os.dup(2)  # antes de o pytest capturar o teste: a pilha aparece na tela
    faulthandler.dump_traceback_later(1800 if "evals" in item.nodeid else 600, exit=True, file=saida)
    yield
    faulthandler.cancel_dump_traceback_later()
    os.close(saida)
