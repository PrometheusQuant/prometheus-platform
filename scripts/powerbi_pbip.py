"""Genera el proyecto de Power BI (PBIP, modelo en TMDL) del dashboard PQ-47.

El proyecto sale de las mismas fuentes que la guía manual, así que no hay nada que copiar a mano:

- tablas, columnas, tipos y relaciones: las declaraciones de ``gold.py``;
- consultas de Power Query: ``m_query`` de ``scripts/powerbi.py``;
- medidas DAX, con su descripción y carpeta: ``reports/powerbi/medidas.dax``.

Uso:

    uv run python scripts/powerbi_pbip.py --out reports/powerbi/pbip

Después, en Windows, se abre ``PrometheusQuant.pbip`` con Power BI Desktop y se pulsa
**Actualizar**: el modelo, las medidas y las 5 páginas con sus visuales ya están armados. Falta
aplicar el tema (Vista > Temas > Examinar temas > ``tema-prometheusquant.json``).

Los identificadores (``lineageTag``) se derivan del nombre de cada objeto con UUID v5: regenerar
el proyecto no cambia los que ya existían y los diffs quedan limpios.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path

import polars as pl
from powerbi import m_query  # scripts/powerbi.py, mismo directorio

from prometheus_platform.data_platform.gold import TABLES, GoldTable

NOMBRE = "PrometheusQuant"
CARPETA_DATOS = "C:\\PrometheusQuant\\gold\\export\\"
NS = uuid.UUID("5d2f3c1e-47a0-4c4b-9b1d-7a0c2e6f9a47")  # fijo: lineageTags estables
TAB = "\t"

TMDL_TYPES = {
    pl.String: "string",
    pl.Float64: "double",
    pl.Int64: "int64",
    pl.Boolean: "boolean",
    pl.Date: "dateTime",
}

# Formato de cada medida. Las que no figuran quedan sin formato (texto) o con el general.
PORCENTAJE = "0.00%"
FORMATOS = {
    "Retorno acumulado": PORCENTAJE,
    "CAGR": PORCENTAJE,
    "Volatilidad anual": PORCENTAJE,
    "Máximo drawdown": PORCENTAJE,
    "% días con exposición": PORCENTAJE,
    "CAGR (research)": PORCENTAJE,
    "Máximo drawdown (research)": PORCENTAJE,
    "CAGR B1": PORCENTAJE,
    "Funding anualizado medio": PORCENTAJE,
    "Funding total acumulado": PORCENTAJE,
    "Base media": "0.000%",
    "Retorno anual medio simulado": PORCENTAJE,
    "P(pérdida)": PORCENTAJE,
    "P(rendir menos que el 4 %)": PORCENTAJE,
    "CVaR 95 %": PORCENTAJE,
    "Peso máximo que cumple": PORCENTAJE,
    "Sharpe anualizado": "0.00",
    "Sharpe (research)": "0.00",
    "Sharpe B1": "0.00",
    "Calmar": "0.00",
    "Capital acumulado": "0.0000",
    "Mejor AUC": "0.0000",
    "Mejor R2": "0.0000",
    "Días evaluados": "#,0",
    "Gates aprobados": "#,0",
    "Gates totales": "#,0",
    "Días incompletos": "#,0",
    "Filas en silver": "#,0",
    "Huecos detectados": "#,0",
    "Outliers marcados": "#,0",
    "Volumen perpetuo (USD)": "#,0",
}


@dataclass(frozen=True)
class Medida:
    nombre: str
    expresion: list[str]
    descripcion: list[str]
    carpeta: str


def tag(*partes: str) -> str:
    return str(uuid.uuid5(NS, "/".join(partes)))


def nombre_tmdl(nombre: str) -> str:
    """Cita un nombre si hace falta (espacios, signos, acentos)."""
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", nombre):
        return nombre
    return "'" + nombre.replace("'", "''") + "'"


def leer_medidas(path: Path) -> list[Medida]:
    """Separa medidas.dax en medidas: comentarios previos = descripción, sección = carpeta."""
    lineas = path.read_text(encoding="utf-8").splitlines()
    medidas: list[Medida] = []
    carpeta = ""
    comentarios: list[str] = []
    i = 0
    while i < len(lineas):
        linea = lineas[i]
        es_seccion = i + 2 < len(lineas) and lineas[i + 2].startswith("// --")
        if linea.startswith("// ----") and es_seccion:
            # «Estrategia (fact_...; periodo...)» → «Estrategia»
            carpeta = re.sub(r"\s*\(.*\)\s*$", "", lineas[i + 1].removeprefix("//").strip())
            comentarios = []
            i += 3
            continue
        if not carpeta:  # cabecera del archivo, antes de la primera sección
            i += 1
            continue
        if linea.startswith("//"):
            comentarios.append(linea.removeprefix("//").strip())
        elif not linea.strip():
            comentarios = []
        elif m := re.fullmatch(r"(\S.*?) =\s*", linea):
            cuerpo: list[str] = []
            i += 1
            while i < len(lineas) and lineas[i].strip() and not lineas[i].startswith("//"):
                cuerpo.append(lineas[i])
                i += 1
            medidas.append(Medida(m.group(1), cuerpo, comentarios, carpeta))
            comentarios = []
            continue
        i += 1
    return medidas


def columna_tmdl(tabla: GoldTable, nombre: str, dtype: pl.DataType, descripcion: str) -> list[str]:
    tipo = TMDL_TYPES[type(dtype)]
    numerico = tipo in ("double", "int64")
    resumir = "sum" if numerico and tabla.kind == "hecho" and nombre not in tabla.key else "none"
    out = [f"{TAB}/// {descripcion}", f"{TAB}column {nombre_tmdl(nombre)}"]
    out.append(f"{TAB * 2}dataType: {tipo}")
    if tabla.name == "dim_fecha" and nombre == "fecha":
        out.append(f"{TAB * 2}isKey")
    if fmt := FORMATOS_COLUMNAS.get((tabla.name, nombre)):
        out.append(f"{TAB * 2}formatString: {fmt}")
    elif tipo == "dateTime":
        out.append(f"{TAB * 2}formatString: yyyy-mm-dd")
    elif tipo == "int64":
        out.append(f"{TAB * 2}formatString: #,0")
    out += [
        f"{TAB * 2}lineageTag: {tag(tabla.name, nombre)}",
        f"{TAB * 2}summarizeBy: {resumir}",
        f"{TAB * 2}sourceColumn: {nombre}",
        "",
        f"{TAB * 2}annotation SummarizationSetBy = Automatic",
        "",
    ]
    return out


def tabla_tmdl(tabla: GoldTable) -> str:
    out = [f"/// {tabla.description}", f"table {nombre_tmdl(tabla.name)}"]
    out.append(f"{TAB}lineageTag: {tag(tabla.name)}")
    if tabla.name == "dim_fecha":
        out.append(f"{TAB}dataCategory: Time")  # «Marcar como tabla de fechas»
    out.append("")
    for c in tabla.columns:
        out += columna_tmdl(tabla, c.name, c.dtype, c.description)
    # Cuerpo de la consulta M: de «let» a «Tipado», sin los comentarios de cabecera.
    m = m_query(tabla).splitlines()
    inicio = m.index("let")
    cuerpo = [linea for linea in m[inicio:] if linea.strip()]
    out += [f"{TAB}partition {nombre_tmdl(tabla.name)} = m", f"{TAB * 2}mode: import"]
    out.append(f"{TAB * 2}source =")
    out += [f"{TAB * 4}{linea}" for linea in cuerpo]
    out += ["", f"{TAB}annotation PBI_ResultType = Table", ""]
    return "\n".join(out)


def tabla_medidas(medidas: list[Medida]) -> str:
    out = [
        "/// Tabla vacía que agrupa todas las medidas (guía, sección 4).",
        "table Medidas",
        f"{TAB}lineageTag: {tag('Medidas')}",
        "",
    ]
    for med in medidas:
        out += [f"{TAB}/// {d}" for d in med.descripcion if d]
        out.append(f"{TAB}measure {nombre_tmdl(med.nombre)} =")
        sangria = min(len(x) - len(x.lstrip()) for x in med.expresion)
        out += [f"{TAB * 3}{x[sangria:]}" for x in med.expresion]
        if fmt := FORMATOS.get(med.nombre):
            out.append(f"{TAB * 2}formatString: {fmt}")
        out += [
            f"{TAB * 2}displayFolder: {med.carpeta}",
            f"{TAB * 2}lineageTag: {tag('Medidas', med.nombre)}",
            "",
        ]
    out += [
        f"{TAB}column Columna",
        f"{TAB * 2}dataType: string",
        f"{TAB * 2}isHidden",
        f"{TAB * 2}lineageTag: {tag('Medidas', '__columna')}",
        f"{TAB * 2}summarizeBy: none",
        f"{TAB * 2}isNameInferred",
        f"{TAB * 2}sourceColumn: [Columna]",
        "",
        f"{TAB * 2}annotation SummarizationSetBy = Automatic",
        "",
        f"{TAB}partition Medidas = calculated",
        f"{TAB * 2}mode: import",
        f'{TAB * 2}source = ROW ( "Columna", "" )',
        "",
        f"{TAB}annotation PBI_Id = {tag('Medidas', '__id').replace('-', '')}",
        "",
    ]
    return "\n".join(out)


def relaciones_tmdl() -> str:
    out = []
    for t in TABLES:
        for fk in t.foreign_keys:
            out += [
                f"relationship {tag('rel', t.name, fk.column, fk.table)}",
                f"{TAB}fromColumn: {t.name}.{fk.column}",
                f"{TAB}toColumn: {fk.table}.{fk.column}",
                "",
            ]
    return "\n".join(out)


def modelo_tmdl() -> str:
    refs = [f"ref table {nombre_tmdl(t.name)}" for t in TABLES] + ["ref table Medidas"]
    return "\n".join(
        [
            "model Model",
            f"{TAB}culture: es-ES",
            f"{TAB}defaultPowerBIDataSourceVersion: powerBI_V3",
            f"{TAB}sourceQueryCulture: es-ES",
            f"{TAB}dataAccessOptions",
            f"{TAB * 2}legacyRedirects",
            f"{TAB * 2}returnErrorValuesAsNull",
            "",
            # Sin «Fecha y hora automáticas»: ya hay dim_fecha (guía, sección 1.4).
            "annotation __PBI_TimeIntelligenceEnabled = 0",
            "",
            *refs,
            "",
        ]
    )


def expresiones_tmdl() -> str:
    return "\n".join(
        [
            "/// Carpeta con los CSV de gold, con la barra final. Cámbiela en «Transformar datos >",
            "/// Administrar parámetros» si copió los datos a otro lugar.",
            f'expression Carpeta = "{CARPETA_DATOS}" meta [IsParameterQuery=true, Type="Text", '
            "IsParameterQueryRequired=true]",
            f"{TAB}lineageTag: {tag('Carpeta')}",
            "",
            f"{TAB}annotation PBI_ResultType = Text",
            "",
        ]
    )


# --- Informe: visuales de las 5 páginas (guía, sección 6) --------------------------------------
#
# Formato de informe «legacy» (report.json), el que Power BI Desktop lee en un PBIP sin activar
# funciones en vista previa. Cada visual declara sus campos con una consulta mínima
# (prototypeQuery) y su posición en un lienzo de 1280 por 720.

ANCHO, ALTO, M = 1280, 720, 10  # lienzo y margen
PAGINA_INICIAL = 0  # --pagina la cambia para revisar cada página al abrir

# Columnas guardadas como fracción que se muestran como porcentaje.
FORMATOS_COLUMNAS = {
    ("fact_retorno_estrategia", "retorno"): "0.000%",
    ("fact_desempeno", "cagr"): PORCENTAJE,
    ("fact_desempeno", "max_drawdown"): PORCENTAJE,
    ("fact_funding_diario", "funding_anualizado_medio"): PORCENTAJE,
    ("fact_mercado_diario", "base"): "0.000%",
    ("fact_escenarios", "media"): PORCENTAJE,
    ("fact_escenarios", "mediana"): PORCENTAJE,
    ("fact_escenarios", "p5"): PORCENTAJE,
    ("fact_escenarios", "p95"): PORCENTAJE,
    ("fact_escenarios", "var95"): PORCENTAJE,
    ("fact_escenarios", "cvar95"): PORCENTAJE,
    ("fact_escenarios", "prob_bajo_hurdle"): PORCENTAJE,
    ("fact_escenarios", "prob_perdida"): PORCENTAJE,
    ("fact_escenarios", "tiempo_invertido"): PORCENTAJE,
    ("fact_frontera", "peso_carry"): "0%",
    ("fact_frontera", "retorno_esperado"): PORCENTAJE,
    ("fact_frontera", "cvar95"): PORCENTAJE,
    ("dim_configuracion", "umbral_theta"): "0%",
}


@dataclass(frozen=True)
class Campo:
    """Una medida (``Medidas[x]``), una columna o una columna agregada (suma)."""

    tabla: str
    nombre: str
    medida: bool = False
    suma: bool = False

    @property
    def ref(self) -> str:
        return f"Sum({self.tabla}.{self.nombre})" if self.suma else f"{self.tabla}.{self.nombre}"


def med(nombre: str) -> Campo:
    return Campo("Medidas", nombre, medida=True)


def col(tabla: str, nombre: str, suma: bool = False) -> Campo:
    return Campo(tabla, nombre, suma=suma)


def _lit(valor: str | bool | int) -> dict:
    if isinstance(valor, bool):
        return {"expr": {"Literal": {"Value": "true" if valor else "false"}}}
    if isinstance(valor, int):
        return {"expr": {"Literal": {"Value": f"{valor}D"}}}
    return {"expr": {"Literal": {"Value": "'" + valor.replace("'", "''") + "'"}}}


def _consulta(roles: dict[str, list[Campo]]) -> tuple[dict, dict]:
    alias: dict[str, str] = {}
    select = []
    vistos: set[str] = set()
    for campos in roles.values():
        for c in campos:
            alias.setdefault(c.tabla, f"t{len(alias)}")
            if c.ref in vistos:
                continue
            vistos.add(c.ref)
            fuente = {"SourceRef": {"Source": alias[c.tabla]}}
            if c.medida:
                expr = {"Measure": {"Expression": fuente, "Property": c.nombre}}
            elif c.suma:
                columna = {"Column": {"Expression": fuente, "Property": c.nombre}}
                expr = {"Aggregation": {"Expression": columna, "Function": 0}}
            else:
                expr = {"Column": {"Expression": fuente, "Property": c.nombre}}
            select.append({**expr, "Name": c.ref, "NativeReferenceName": c.nombre})
    consulta = {
        "Version": 2,
        "From": [{"Name": a, "Entity": t, "Type": 0} for t, a in alias.items()],
        "Select": select,
    }
    proyecciones = {
        rol: [
            {"queryRef": c.ref, **({"active": True} if rol == "Category" else {})} for c in campos
        ]
        for rol, campos in roles.items()
    }
    return consulta, proyecciones


def _filtro(tabla: str, columna: str, valor: str) -> dict:
    """Filtro de nivel de visual: ``tabla[columna] = valor`` (panel Filtros)."""
    return {
        "name": tag("filtro", tabla, columna, valor).replace("-", "")[:20],
        "expression": {
            "Column": {"Expression": {"SourceRef": {"Entity": tabla}}, "Property": columna}
        },
        "filter": {
            "Version": 2,
            "From": [{"Name": "f", "Entity": tabla, "Type": 0}],
            "Where": [
                {
                    "Condition": {
                        "In": {
                            "Expressions": [
                                {
                                    "Column": {
                                        "Expression": {"SourceRef": {"Source": "f"}},
                                        "Property": columna,
                                    }
                                }
                            ],
                            "Values": [[{"Literal": {"Value": f"'{valor}'"}}]],
                        }
                    }
                }
            ],
        },
        "type": "Categorical",
        "howCreated": 1,
    }


class Pagina:
    def __init__(self, nombre: str) -> None:
        self.nombre = nombre
        self.visuales: list[dict] = []

    def _agregar(  # noqa: PLR0913 - un visual se describe con estas 6 piezas
        self,
        tipo: str,
        caja: tuple[float, float, float, float],
        roles: dict[str, list[Campo]] | None = None,
        *,
        titulo: str | None = None,
        objetos: dict | None = None,
        filtros: list[dict] | None = None,
    ) -> None:
        x, y, w, h = caja
        nombre = tag("visual", self.nombre, str(len(self.visuales))).replace("-", "")[:20]
        visual: dict = {"visualType": tipo, "drillFilterOtherVisuals": True}
        if roles:
            consulta, proyecciones = _consulta(roles)
            visual |= {"projections": proyecciones, "prototypeQuery": consulta}
        if objetos:
            visual["objects"] = objetos
        if titulo:
            visual["vcObjects"] = {
                "title": [{"properties": {"show": _lit(True), "text": _lit(titulo)}}]
            }
        z = len(self.visuales) * 1000
        config = {
            "name": nombre,
            "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": z, "width": w, "height": h}}],
            "singleVisual": visual,
        }
        self.visuales.append(
            {
                "x": x,
                "y": y,
                "z": z,
                "width": w,
                "height": h,
                "config": json.dumps(config, ensure_ascii=False),
                "filters": json.dumps(filtros or [], ensure_ascii=False),
            }
        )

    def tarjeta(self, caja, campo: Campo, titulo: str | None = None, filtros=None) -> None:
        # Texto largo (p. ej. el id del mejor modelo): letra más chica para que no se corte.
        tamano = 13 if campo.nombre == "Mejor clasificador" else 22
        objetos = {
            # labelDisplayUnits = 1: número completo (5.656.057, no «6M»).
            "labels": [{"properties": {"fontSize": _lit(tamano), "labelDisplayUnits": _lit(1)}}],
            "categoryLabels": [{"properties": {"show": _lit(False)}}],  # ya lo dice el título
        }
        self._agregar(
            "card", caja, {"Values": [campo]}, titulo=titulo, objetos=objetos, filtros=filtros
        )

    def tarjetas(self, y: float, h: float, items: list[tuple[Campo, str | None, list | None]]):
        w = (ANCHO - M * (len(items) + 1)) / len(items)
        for i, (campo, titulo, filtros) in enumerate(items):
            self.tarjeta((M + i * (w + M), y, w, h), campo, titulo, filtros)

    def segmentador(  # noqa: PLR0913
        self,
        caja,
        campo: Campo,
        titulo: str,
        *,
        modo: str = "Dropdown",
        unico: bool = False,
        valor: str | None = None,
    ) -> None:
        objetos: dict = {
            "data": [{"properties": {"mode": _lit(modo)}}],
            # El título del visual ya nombra el campo: sin el encabezado del segmentador.
            "header": [{"properties": {"show": _lit(False)}}],
        }
        if unico:
            objetos["selection"] = [{"properties": {"singleSelect": _lit(True)}}]
        if valor is not None:  # selección inicial
            filtro = _filtro(campo.tabla, campo.nombre, valor)["filter"]
            objetos["general"] = [{"properties": {"filter": {"filter": filtro}}}]
        self._agregar("slicer", caja, {"Values": [campo]}, titulo=titulo, objetos=objetos)

    def grafico(self, tipo: str, caja, titulo: str, filtros=None, **roles: list[Campo]) -> None:
        self._agregar(tipo, caja, roles, titulo=titulo, filtros=filtros)

    def tabla(self, caja, campos: list[Campo], titulo: str, filtros=None) -> None:
        self._agregar("tableEx", caja, {"Values": campos}, titulo=titulo, filtros=filtros)

    def texto(self, caja, parrafos: list[str]) -> None:
        objetos = {
            "general": [
                {
                    "properties": {
                        "paragraphs": [
                            {"textRuns": [{"value": p, "textStyle": {"fontSize": "11pt"}}]}
                            for p in parrafos
                        ]
                    }
                }
            ]
        }
        self._agregar("textbox", caja, None, objetos=objetos)


def paginas() -> list[Pagina]:
    hip = col("dim_configuracion", "hipotesis")
    conf = col("dim_configuracion", "configuracion")
    fecha = col("dim_fecha", "fecha")
    simbolo = col("dim_simbolo", "simbolo")
    sin_quiebra = [_filtro("fact_escenarios", "escenario", "sin quiebra del exchange")]
    gates_h2 = [_filtro("fact_gates", "hipotesis", "H2")]
    fila_seg = 70  # alto de la fila de segmentadores

    # 1. Resumen ejecutivo: «¿Vale la pena el carry?»
    p1 = Pagina("1. Resumen ejecutivo")
    p1.segmentador((M, M, 300, fila_seg), hip, "Hipótesis", valor="H2")
    p1.segmentador((320, M, 300, fila_seg), conf, "Configuración", valor="k9-theta20")
    p1.segmentador((630, M, ANCHO - 640, fila_seg), fecha, "Fecha", modo="Between")
    p1.tarjetas(
        90,
        110,
        [
            (med("CAGR"), "CAGR", None),
            (med("Sharpe anualizado"), "Sharpe anualizado", None),
            (med("Máximo drawdown"), "Máximo drawdown", None),
            (med("Gates (texto)"), "Gates aprobados (H2)", gates_h2),
            (med("P(pérdida)"), "P(pérdida) sin quiebra del exchange", sin_quiebra),
        ],
    )
    p1.grafico(
        "lineChart",
        (M, 210, ANCHO - 2 * M, 310),
        "Capital acumulado (1 = capital inicial)",
        Category=[fecha],
        Y=[med("Capital acumulado")],
    )
    p1.texto(
        (M, 530, 760, 180),
        [
            "¿Vale la pena el carry? El carry compra spot y vende el perpetuo para cobrar el "
            "funding sin apostar al precio.",
            "El protocolo pre-registrado descartó H1 (no pasó los 4 gates) y llevó H2 al holdout. "
            "Elija una sola configuración para ver sus métricas: con varias, las tarjetas quedan "
            "vacías para no mezclar estrategias.",
        ],
    )
    p1._agregar(
        "multiRowCard",
        (780, 530, ANCHO - 790, 180),
        {"Values": [med("Configuración elegida"), med("Sharpe B1"), med("CAGR B1")]},
        titulo="Elegida por la CPCV y benchmark B1",
    )

    # 2. Datos y calidad
    p2 = Pagina("2. Datos y calidad")
    p2.segmentador((M, M, 400, fila_seg), simbolo, "Símbolo")
    p2.segmentador((420, M, ANCHO - 430, fila_seg), fecha, "Fecha", modo="Between")
    p2.tarjetas(
        90,
        100,
        [
            (med("Filas en silver"), "Filas en silver", None),
            (med("Huecos detectados"), "Huecos detectados", None),
            (med("Outliers marcados"), "Outliers marcados", None),
            (med("Días incompletos"), "Días incompletos", None),
        ],
    )
    p2.grafico(
        "lineChart",
        (M, 200, 760, 250),
        "Funding anualizado medio por símbolo",
        Category=[fecha],
        Y=[med("Funding anualizado medio")],
        Series=[simbolo],
    )
    p2.grafico(
        "clusteredColumnChart",
        (780, 200, ANCHO - 790, 250),
        "Días incompletos por símbolo",
        Category=[simbolo],
        Y=[med("Días incompletos")],
    )
    p2.tabla(
        (M, 460, ANCHO - 2 * M, 200),
        [
            col("fact_calidad", c)
            for c in (
                "tabla",
                "filas",
                "huecos",
                "periodos_faltantes",
                "hueco_mayor_horas",
                "outliers",
                "desde",
                "hasta",
            )
        ],
        "Calidad de cada tabla silver",
    )
    p2.texto(
        (M, 665, ANCHO - 2 * M, 50),
        [
            "Los huecos se informan, no se rellenan. fact_calidad describe toda la historia de "
            "silver (hasta 2026-09-30): es la única tabla que pasa del inicio del holdout, y solo "
            "contiene disponibilidad de datos, sin precios ni tasas."
        ],
    )

    # 3. Estrategia frente al benchmark
    p3 = Pagina("3. Estrategia frente al benchmark")
    p3.segmentador((M, M, 300, fila_seg), hip, "Hipótesis", valor="H2")
    p3.segmentador((320, M, 300, fila_seg), conf, "Configuración")
    p3.segmentador((630, M, ANCHO - 640, fila_seg), fecha, "Fecha", modo="Between")
    p3.grafico(
        "lineChart",
        (M, 90, ANCHO - 2 * M, 260),
        "Capital acumulado por configuración",
        Category=[fecha],
        Y=[med("Capital acumulado")],
        Series=[conf],
    )
    p3.tabla(
        (M, 360, 760, 200),
        [conf]
        + [
            med(n)
            for n in (
                "CAGR",
                "Sharpe anualizado",
                "Volatilidad anual",
                "Máximo drawdown",
                "Calmar",
                "% días con exposición",
            )
        ],
        "Métricas por configuración (periodo filtrado)",
    )
    p3.grafico(
        "clusteredColumnChart",
        (780, 360, ANCHO - 790, 200),
        "Sharpe (research): elegidas y benchmark B1",
        Category=[col("dim_configuracion", "configuracion_id")],
        Y=[med("Sharpe (research)")],
    )
    p3.tabla(
        (M, 570, 760, 140),
        [col("fact_gates", c) for c in ("hipotesis", "gate", "criterio", "valor", "pasa")],
        "Gates anti-sobreajuste del pre-registro",
    )
    p3.texto(
        (780, 570, ANCHO - 790, 140),
        [
            "B1 (carry siempre activo) no tiene serie diaria en gold, solo sus métricas en "
            "fact_desempeno. Por eso se compara con las medidas «(research)», no con la curva."
        ],
    )

    # 4. Modelo de funding
    p4 = Pagina("4. Modelo de funding")
    p4.segmentador((M, M, 300, fila_seg), col("dim_modelo", "tarea"), "Tarea")
    p4.tarjetas(
        90,
        100,
        [
            (med("Mejor AUC"), "Mejor AUC", None),
            (med("Mejor clasificador"), "Mejor clasificador", None),
            (med("Mejor R2"), "Mejor R²", None),
        ],
    )
    p4.tabla(
        (M, 200, 760, 360),
        [col("dim_modelo", c) for c in ("modelo_id", "tarea", "algoritmo", "ajustado")]
        + [col("fact_metricas_modelo", c) for c in ("rmse", "mae", "r2", "auc", "f1")],
        "Métricas de validación walk-forward",
    )
    p4.grafico(
        "clusteredBarChart",
        (780, 200, ANCHO - 790, 360),
        "AUC por algoritmo (clasificación)",
        filtros=[_filtro("dim_modelo", "tarea", "clasificacion")],
        Category=[col("dim_modelo", "algoritmo")],
        Y=[col("fact_metricas_modelo", "auc", suma=True)],
        Series=[col("dim_modelo", "ajustado")],
    )
    p4.texto(
        (M, 570, ANCHO - 2 * M, 80),
        [
            "El clasificador mejora a la regla simple, pero no se usa para operar sin un "
            "pre-registro nuevo (H3): adoptarlo tras verlo funcionar sería sobreajuste."
        ],
    )

    # 5. Riesgo
    p5 = Pagina("5. Riesgo")
    p5.segmentador(
        (M, M, 400, fila_seg),
        col("fact_escenarios", "escenario"),
        "Escenario",
        unico=True,
        valor="sin quiebra del exchange",
    )
    p5.tarjetas(
        90,
        100,
        [
            (med("Retorno anual medio simulado"), "Retorno anual medio simulado", None),
            (med("P(pérdida)"), "P(pérdida)", None),
            (med("P(rendir menos que el 4 %)"), "P(rendir menos que el 4 %)", None),
            (med("CVaR 95 %"), "CVaR 95 %", None),
            (med("Peso máximo que cumple"), "Peso máximo en el carry que cumple", None),
        ],
    )
    p5.grafico(
        "clusteredColumnChart",
        (M, 200, 620, 360),
        "Retorno anual simulado por escenario",
        Category=[col("fact_escenarios", "escenario")],
        Y=[col("fact_escenarios", c, suma=True) for c in ("media", "mediana", "p5", "p95")],
    )
    p5.grafico(
        "lineChart",
        (640, 200, ANCHO - 650, 360),
        "Frontera: retorno esperado y CVaR según el peso en el carry",
        Category=[col("fact_frontera", "peso_carry")],
        Y=[col("fact_frontera", c, suma=True) for c in ("retorno_esperado", "cvar95")],
    )
    p5.texto(
        (M, 570, ANCHO - 2 * M, 80),
        [
            "Con un 2 % anual de probabilidad de quiebra del exchange, el carry rinde menos que "
            "una stablecoin al 4 %. Por eso el capital por exchange se limita (cap. 6)."
        ],
    )
    return [p1, p2, p3, p4, p5]


def informe_json() -> dict:
    secciones = [
        {
            "config": "{}",
            "displayName": p.nombre,
            "displayOption": 1,
            "filters": "[]",
            "height": float(ALTO),
            "name": f"Seccion{i}",
            "ordinal": i,
            "visualContainers": p.visuales,
            "width": float(ANCHO),
        }
        for i, p in enumerate(paginas())
    ]
    # El tema (tema-prometheusquant.json) se aplica en Desktop con Vista > Temas: incrustarlo
    # como recurso hizo que Power BI Desktop 2.147 no cargara el informe.
    config = {"version": "5.43", "themeCollection": {}, "activeSectionIndex": PAGINA_INICIAL}
    return {
        "config": json.dumps(config),
        "layoutOptimization": 0,
        "resourcePackages": [],
        "sections": secciones,
    }


def escribir(out: Path, medidas_dax: Path) -> list[Path]:
    if out.exists():
        shutil.rmtree(out)
    modelo = out / f"{NOMBRE}.SemanticModel"
    defin = modelo / "definition"
    informe = out / f"{NOMBRE}.Report"
    (defin / "tables").mkdir(parents=True)
    informe.mkdir(parents=True)

    medidas = leer_medidas(medidas_dax)
    archivos: dict[Path, str] = {
        out / f"{NOMBRE}.pbip": json.dumps(
            {
                "version": "1.0",
                "artifacts": [{"report": {"path": f"{NOMBRE}.Report"}}],
                "settings": {"enableAutoRecovery": True},
            },
            indent=2,
        ),
        out / ".gitignore": "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n",
        modelo / "definition.pbism": json.dumps({"version": "4.0", "settings": {}}, indent=2),
        defin / "database.tmdl": "database\n\tcompatibilityLevel: 1567\n",
        defin / "model.tmdl": modelo_tmdl(),
        defin / "expressions.tmdl": expresiones_tmdl(),
        defin / "relationships.tmdl": relaciones_tmdl(),
        defin / "tables" / "Medidas.tmdl": tabla_medidas(medidas),
        informe / "definition.pbir": json.dumps(
            {
                "version": "4.0",
                "datasetReference": {"byPath": {"path": f"../{NOMBRE}.SemanticModel"}},
            },
            indent=2,
        ),
        informe / "report.json": json.dumps(informe_json(), indent=2, ensure_ascii=False),
    }
    for t in TABLES:
        archivos[defin / "tables" / f"{t.name}.tmdl"] = tabla_tmdl(t)
    for path, texto in archivos.items():
        path.write_text(texto if texto.endswith("\n") else texto + "\n", encoding="utf-8")
    return sorted(archivos)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path("reports/powerbi/pbip"))
    parser.add_argument("--medidas", type=Path, default=Path("reports/powerbi/medidas.dax"))
    parser.add_argument("--pagina", type=int, default=0, help="página que se abre primero (0-4)")
    args = parser.parse_args()
    global PAGINA_INICIAL  # noqa: PLW0603 - opción de revisión, solo cambia report.json
    PAGINA_INICIAL = args.pagina
    archivos = escribir(args.out, args.medidas)
    n = len(leer_medidas(args.medidas))
    print(f"{len(archivos)} archivos en {args.out} ({len(TABLES)} tablas, {n} medidas)")


if __name__ == "__main__":
    main()
