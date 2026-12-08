"""La demo del asistente (video técnico de IA) recorre el bucle real sin llamar a la API."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "demo_asistente.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("demo_asistente", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["demo_asistente"] = module
    spec.loader.exec_module(module)
    return module


def test_demo_runs_the_real_loop_without_api_or_cost_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("PQ_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("PQ_ENVIRONMENT", "paper")
    (tmp_path / "paper").mkdir()

    assert _load().main(["¿Hay posición?"]) == 0

    out = capsys.readouterr().out
    assert "Vuelta 1" in out
    assert "Vuelta 2" in out
    assert "resultado de estado_paper (ok)" in out
    assert "resultado de decisiones_recientes (ok)" in out
    assert "[Respuesta simulada" in out
    assert "run_tool('cerrar_posicion') → error=True" in out
    assert not (tmp_path / "paper" / "asistente_costes.json").exists()
