import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType

import pytest

from prometheus_platform.data_platform.gold import TABLES

REPO = Path(__file__).parents[3]
SCRIPTS = REPO / "scripts"
COMMITTED = REPO / "reports" / "powerbi" / "pbip"
MEDIDAS = REPO / "reports" / "powerbi" / "medidas.dax"


@pytest.fixture(scope="module")
def pbip() -> ModuleType:
    sys.path.insert(0, str(SCRIPTS))  # powerbi_pbip importa m_query de scripts/powerbi.py
    spec = importlib.util.spec_from_file_location("powerbi_pbip", SCRIPTS / "powerbi_pbip.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_committed_project_matches_the_generator(pbip: ModuleType, tmp_path: Path) -> None:
    out = tmp_path / "pbip"
    pbip.escribir(out, MEDIDAS)
    generados = {p.relative_to(out) for p in out.rglob("*") if p.is_file()}
    committed = {p.relative_to(COMMITTED) for p in COMMITTED.rglob("*") if p.is_file()}
    assert generados == committed
    for rel in generados:
        assert (out / rel).read_text(encoding="utf-8") == (COMMITTED / rel).read_text(
            encoding="utf-8"
        ), f"{rel} cambió: regenera con uv run python scripts/powerbi_pbip.py"


def test_every_measure_in_the_dax_file_is_parsed(pbip: ModuleType) -> None:
    nombres = re.findall(r"^(\S.*?) =\s*$", MEDIDAS.read_text(encoding="utf-8"), re.MULTILINE)
    medidas = pbip.leer_medidas(MEDIDAS)
    assert [m.nombre for m in medidas] == nombres
    assert all(m.carpeta and m.expresion for m in medidas)


def test_relationships_follow_the_gold_foreign_keys(pbip: ModuleType) -> None:
    texto = pbip.relaciones_tmdl()
    esperadas = [(t.name, fk.column, fk.table) for t in TABLES for fk in t.foreign_keys]
    assert texto.count("relationship ") == len(esperadas) == 8
    for tabla, columna, destino in esperadas:
        assert f"fromColumn: {tabla}.{columna}\n\ttoColumn: {destino}.{columna}" in texto


def test_visuals_only_reference_existing_fields(pbip: ModuleType) -> None:
    columnas = {(t.name, c.name) for t in TABLES for c in t.columns}
    medidas = {m.nombre for m in pbip.leer_medidas(MEDIDAS)}
    paginas = pbip.paginas()
    assert len(paginas) == 5
    total = 0
    for pagina in paginas:
        for visual in pagina.visuales:
            single = json.loads(visual["config"])["singleVisual"]
            consulta = single.get("prototypeQuery")
            if consulta is None:  # cuadros de texto
                continue
            alias = {f["Name"]: f["Entity"] for f in consulta["From"]}
            for sel in consulta["Select"]:
                if "Measure" in sel:
                    assert sel["Measure"]["Property"] in medidas
                    continue
                col = (
                    sel["Column"] if "Column" in sel else sel["Aggregation"]["Expression"]["Column"]
                )
                tabla = alias[col["Expression"]["SourceRef"]["Source"]]
                assert (tabla, col["Property"]) in columnas
                total += 1
    assert total > 0
