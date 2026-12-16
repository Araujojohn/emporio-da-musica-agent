"""Tests never spend by accident: replay is the default and only scripts/evals.py turns on `record`."""
import os
import tempfile
import pytest

os.environ.setdefault("LLM_MODE", "replay")
os.environ.setdefault("LLM_API_KEY", "unused-in-replay")
os.environ.setdefault("FIXED_NOW", "2026-03-25T10:30:00")  # a Wednesday, store open
os.environ["STATE_DIR"] = tempfile.mkdtemp(prefix="emporio-tests-")

# ---------- fila de testes do PC (15/12): uma suíte por vez em todos os projetos; duas juntas derrubavam workers ----------

def pytest_sessionstart(session):
    """Espera na fila se a suíte de outro projeto (ou deste) já roda neste PC. A trava é um arquivo travado pelo sistema:
    se a suíte morre, o sistema solta. Quem a suíte chama (pytest dentro de teste) herda FILA_DE_TESTES e não espera."""
    import os
    import sys
    import time
    from pathlib import Path
    if hasattr(session.config, "workerinput") or os.environ.get("FILA_DE_TESTES"):   # filho do xdist ou pytest aninhado
        return
    arquivo = open(Path.home() / ".fila-de-testes.lock", "a+")
    if sys.platform == "win32":
        import msvcrt
        avisou = False
        while True:
            try:
                arquivo.seek(0)
                msvcrt.locking(arquivo.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if not avisou:
                    print("\noutra suíte de testes está rodando neste PC: esperando na fila (~/.fila-de-testes.lock)", flush=True)
                    avisou = True
                time.sleep(5)
    else:
        import fcntl
        fcntl.flock(arquivo, fcntl.LOCK_EX)
    os.environ["FILA_DE_TESTES"] = "1"
    session.config._fila_de_testes = arquivo   # aberto até o processo acabar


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
