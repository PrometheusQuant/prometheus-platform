"""Demo del asistente de ``/pregunta`` (PQ-90) sin clave de la API de Claude.

Recorre el **mismo bucle** que usa el bot (``Assistant.answer``) con las **herramientas reales**
sobre los **datos reales** del paper. Lo único que se sustituye es la llamada a la API: en su
lugar, un guion fijo hace de modelo y pide las herramientas que pediría Claude. Cada paso se
imprime, para enseñar el flujo de procesamiento en el video técnico (docs/academico/videos.md).

- No llama a la API ni gasta dinero: el registro de costes va a un directorio temporal.
- La respuesta final está marcada como simulada: con clave, la redactaría Claude a partir de
  los mismos resultados de las herramientas.
- Al final prueba el registro cerrado: una herramienta inventada devuelve un error y no
  ejecuta nada.

Uso::

    PQ_DATA_DIR=~/code/prometheus-platform/data uv run python scripts/demo_asistente.py \
        "¿Por qué no hay posición abierta hoy?"
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
import tempfile
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from prometheus_platform.adapters.clock import SystemClock
from prometheus_platform.adapters.jsonl_journal import JsonlEventJournal
from prometheus_platform.api.paper import assistant as asst
from prometheus_platform.api.paper.compose import PaperPaths
from prometheus_platform.ops.settings import Settings

ANCHO = 100


def _linea(titulo: str) -> None:
    print(f"\n{'─' * 4} {titulo} {'─' * max(0, ANCHO - len(titulo) - 6)}")


def _recorta(texto: str, limite: int = 1500) -> str:
    with contextlib.suppress(ValueError):
        texto = json.dumps(json.loads(texto), ensure_ascii=False, indent=2)
    return texto if len(texto) <= limite else texto[:limite] + "\n  … (recortado)"


class ModeloGuionado:
    """Hace de ``client.beta.messages.create``: imprime lo que recibe y responde con un guion.

    Vuelta 1: pide ``estado_paper`` y ``decisiones_recientes`` a la vez (uso paralelo de
    herramientas). Vuelta 2: con los resultados ya en la conversación, responde con texto.
    """

    def __init__(self) -> None:
        self.vuelta = 0

    def __call__(self, **request: Any) -> SimpleNamespace:
        self.vuelta += 1
        mensajes = request["messages"]
        _linea(f"Vuelta {self.vuelta}: el bot llama a la API")
        print(f"modelo: {request['model']}  ·  esfuerzo: {request['output_config']['effort']}")
        print(f"herramientas ofrecidas: {[t['name'] for t in request['tools']]}")
        print(f"mensajes en la conversación: {len(mensajes)}")
        if self.vuelta > 1:
            for bloque in mensajes[-1]["content"]:
                estado = "ERROR" if bloque["is_error"] else "ok"
                print(f"\n  resultado de {bloque['tool_use_id']} ({estado}):")
                print("  " + _recorta(bloque["content"]).replace("\n", "\n  "))
        uso = SimpleNamespace(input_tokens=0, output_tokens=0)  # sin llamada real: coste 0
        if self.vuelta == 1:
            print("\n→ el modelo responde stop_reason=tool_use y pide dos herramientas:")
            pedidas = [
                SimpleNamespace(type="tool_use", id="estado_paper", name="estado_paper", input={}),
                SimpleNamespace(
                    type="tool_use",
                    id="decisiones_recientes",
                    name="decisiones_recientes",
                    input={"cuantas": 5},
                ),
            ]
            for p in pedidas:
                print(f"   · {p.name}({p.input})")
            return SimpleNamespace(stop_reason="tool_use", content=pedidas, usage=uso)
        print("\n→ el modelo responde stop_reason=end_turn con el texto final")
        texto = (
            "[Respuesta simulada: sin clave de API. Con clave, Claude la redactaría en español"
            " llano a partir de los resultados de arriba, sin inventar cifras.]"
        )
        return SimpleNamespace(
            stop_reason="end_turn",
            content=[SimpleNamespace(type="text", text=texto)],
            usage=uso,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pregunta", nargs="?", default="¿Por qué no hay posición abierta hoy?")
    args = parser.parse_args(argv)

    settings = Settings()
    paths = PaperPaths(settings.data_dir / "paper")
    journal = JsonlEventJournal(paths.journal)
    ctx = asst.Context(
        paths=paths, data_dir=settings.data_dir, replay=lambda: list(journal.replay())
    )

    _linea("Pregunta del usuario (Telegram: /pregunta …)")
    print(args.pregunta)
    print(f"\nprompt de sistema:\n  {asst.SYSTEM}")
    print(f"tope de vueltas: {asst.MAX_TURNS}  ·  tope de la pregunta: {asst.MAX_QUESTION_CHARS}")

    with tempfile.TemporaryDirectory() as tmp:
        ledger = asst.CostLedger(Path(tmp) / asst.COST_FILE, Decimal("1"))
        assistant = asst.Assistant(
            create=ModeloGuionado(), ctx=ctx, ledger=ledger, clock=SystemClock()
        )
        respuesta = assistant.answer(args.pregunta)

    _linea("Respuesta que el bot envía a Telegram")
    print(respuesta)

    _linea("Prueba de seguridad: ¿y si el modelo pidiera una herramienta que no existe?")
    contenido, es_error = asst.run_tool("cerrar_posicion", {"simbolo": "SOLUSDT"}, ctx)
    print(f"run_tool('cerrar_posicion') → error={es_error}: {contenido}")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
