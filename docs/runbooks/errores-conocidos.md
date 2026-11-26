# Errores conocidos (KEDB)

Registro de problemas ya analizados y su solución temporal (*workaround*) o definitiva, según la
práctica de gestión de problemas de ITIL 4. Antes de investigar un fallo, buscar aquí.

**Formato:** cada error tiene un identificador, síntomas, causa, workaround y estado. Al resolverse se
marca **Resuelto**, con el PR que lo arregló. No se borra: queda como historia.

| ID | Error | Estado |
|---|---|---|
| KE-001 | El rebalanceo no mantenía el apalancamiento 1x | Resuelto |
| KE-002 | Modelos por defecto sin la tasa base en la formulación residual | Resuelto |
| KE-003 | La CI rechaza el `uv.lock` aunque en local pasa | Resuelto |
| KE-004 | Material for MkDocs en mantenimiento; MkDocs 2.0 lo rompe | Workaround |
| KE-005 | MLflow completo exige `pyarrow < 24` | Workaround |
| KE-006 | El almacén en archivos de MLflow está en mantenimiento | Workaround |
| KE-007 | Días ausentes en las velas del perp de SOL y XRP en 2022 | Abierto |
| KE-008 | `docker` no se encuentra en WSL cuando Docker Desktop está cerrado | Resuelto |
| KE-009 | `gh pr edit` falla por la deprecación de Projects clásicos | Workaround |
| KE-010 | El modo automático bloquea el force-push | Workaround |
| KE-011 | La tabla oficial de comisiones de futuros no se lee sin sesión | Abierto |
| KE-012 | Dependencias de desarrollo con CVE (`filelock`, `virtualenv`) | Resuelto |
| KE-013 | Los tests leían el `.env` real de quien los ejecuta | Resuelto |
| KE-014 | La evaluación de desarrollo incluye la liquidación del 2024-07-01 00:00 (holdout) | Resuelto (reejecución 2026-11-24, PQ-66) |
| KE-015 | `CERTIFICATE_VERIFY_FAILED` contra Binance en una red con inspección TLS | Workaround |
| KE-016 | El backtest del carry ejecuta en la vela que abre en *t*, no en *t* + 1 h (enmienda 1.1) | Resuelto (reejecución 2026-11-24, PQ-66) |
| KE-017 | Los logs no enmascaraban secretos dentro de textos libres | Resuelto |
| KE-018 | El stream de futuros de Binance abre la conexión pero no envía nada | Resuelto |
| KE-021 | El silver de mercados de Polymarket cargaba el JSON crudo de todo el catálogo y tumbó WSL | Resuelto (PQ-93) |
| KE-022 | La descarga del catálogo de Polymarket juntaba el mes entero en memoria: 3,4 GB con 2026-06 | Resuelto (PQ-93) |
| KE-023 | El silver de precios de Polymarket fallaba entero por un precio imposible (1,0025 y −0,0025) del CLOB | Resuelto (PQ-93) |

---

### KE-001: el rebalanceo no mantenía el apalancamiento 1x

- **Síntoma:** en la prueba de humo, B1 cobraba un funding de 1,79 sobre un capital de 1.
- **Causa:** la regla literal igualaba la pata perp a la spot, pero no reducía el nocional cuando el
  precio subía. Llegaba a ~4x y el margen del short quedaba negativo.
- **Solución:** ambas patas se llevan a capital/2 si una se desvía más del 10 %. Declarado en la
  enmienda 2 del pre-registro (las 2 ejecuciones cuentan en N). **Resuelto** (PR #23 y #24).

### KE-002: modelos por defecto sin la tasa base en la formulación residual

- **Síntoma:** Ridge con α = 1 daba R² −0,02, y con α = 10 daba 0,71.
- **Causa:** una edición de texto no se aplicó a una línea que ruff había partido en varias. Los
  modelos sin ajustar predecían el residuo sin sumar la tasa actual.
- **Solución:** corrección y test de regresión `test_default_and_tuned_ridge_are_close_in_residual_mode`.
  **Resuelto** (PR #25).

### KE-003: la CI rechaza el `uv.lock` aunque en local pasa

- **Síntoma:** `error: The lockfile at uv.lock needs to be updated, but --locked was provided`.
- **Causa:** la CI usa la última versión de uv y en local había una más vieja; además, Dependabot
  genera partes del lock con la versión nueva.
- **Solución:** `uv self update` antes de tocar dependencias. Workaround: `uvx uv@latest lock`.
  **Resuelto.**

### KE-004: Material for MkDocs en mantenimiento; MkDocs 2.0 lo rompe

- **Workaround:** `mkdocs<2` fijado en `pyproject.toml`; configuración sin plugins de terceros para
  poder migrar a Zensical ([ADR-0007](../adr/0007-mkdocs-material-para-la-documentacion.md)).

### KE-005: MLflow completo exige `pyarrow < 24`

- **Workaround:** `mlflow-skinny` (cliente de tracking) + SQLite. La interfaz se abre aparte con
  `uvx mlflow ui --backend-store-uri sqlite:///data/mlflow/mlflow.db`.

### KE-006: el almacén en archivos de MLflow está en mantenimiento

- **Síntoma:** `MlflowException: The filesystem tracking backend … is in maintenance mode`.
- **Workaround:** backend SQLite (`adapters/mlflow_registry.py`).

### KE-007: días ausentes en las velas del perp de SOL y XRP en 2022

- **Síntoma:** faltan del 2022-02-26 al 28 y del 2022-04-01 al 02 (120 velas de 1 h por símbolo);
  BTC y ETH no tienen el hueco.
- **Workaround:** silver lo informa y no lo imputa; el backtest ejecuta en la siguiente vela disponible.
- **Pendiente:** contrastar con los archivos diarios y la API REST.

### KE-008: `docker` no se encuentra en WSL cuando Docker Desktop está cerrado

- **Síntoma:** `The command 'docker' could not be found in this WSL 2 distro`, aunque la integración WSL
  esté activada; el binario de `/mnt/wsl/docker-desktop/cli-tools` se cae al arrancar.
- **Causa:** Docker Desktop no estaba abierto (`wsl.exe -l -v` muestra `docker-desktop  Stopped`). El
  enlace `/usr/bin/docker` y el socket `/var/run/docker.sock` solo existen mientras corre. La integración
  con Ubuntu siempre estuvo activa.
- **Diagnósticos erróneos previos:** primero se atribuyó a la integración WSL desactivada y luego (PR #37)
  a una limitación de la terminal del agente. Con Docker Desktop abierto el agente sí ejecuta `docker`.
- **Solución:** abrir Docker Desktop. Para no depender de acordarse: *Settings* → *General* →
  *Start Docker Desktop when you sign in*. **Resuelto** (2026-11-06).
- **Lección:** antes de culpar a la configuración, comprobar si el servicio del que depende está corriendo.

### KE-009: `gh pr edit` falla por la deprecación de Projects clásicos

- **Workaround:** `gh api -X PATCH repos/<org>/<repo>/pulls/<n> -F body=@archivo.md`.

### KE-010: el modo automático bloquea el force-push

- **Workaround:** subir la rama rebasada con un nombre nuevo y abrir un PR que reemplace al anterior.

### KE-011: la tabla oficial de comisiones de futuros no se lee sin sesión

- **Workaround:** fuentes secundarias y el taker más conservador (0,05 %). La verificación desde la
  cuenta queda en PQ-17 y bloquea el holdout de H2.

### KE-012: dependencias de desarrollo con CVE

- **Síntoma:** `make audit` encontró 25 CVE en `filelock 4.2.0` y `virtualenv 21.14.8`, que llegan
  por `pre-commit`.
- **Solución:** `uv lock --upgrade-package filelock --upgrade-package virtualenv`. La CI audita cada PR
  desde entonces (PQ-37). **Resuelto.**

### KE-013: los tests leían el `.env` real de quien los ejecuta

- **Síntoma:** al crear un `.env` con el bot de Telegram, `test_notifier_selection_by_settings` falló:
  en `dev` esperaba «sin canal» y obtuvo un `TelegramNotifier` con el token real.
- **Causa:** `Settings()` lee `.env` del directorio actual y las variables `PQ_*`. Solo los tests de
  `settings` se aislaban; los demás dependían de que no existiera `.env`. Ningún test llegó a enviar
  nada, pero uno mal escrito podría haber usado el token o las claves reales.
- **Solución:** fixture `autouse` en `tests/conftest.py` que desactiva el `.env` y borra las `PQ_*`
  en todos los tests; el test que prueba la lectura del `.env` lo reactiva sobre `tmp_path`.
  **Resuelto** (PQ-38).

### KE-014: la evaluación de desarrollo incluye la liquidación del 2024-07-01 00:00 (holdout)

- **Síntoma:** encontrado por la revisión adversarial de PQ-46 (skill `doubt-driven-development`).
  - `daily_returns.parquet` termina con la valoración del 2024-07-01 00:00.
  - Esa valoración incluye el cobro de la liquidación de ese instante y la decisión que se toma con ella.
  - El pre-registro (§7) pone el holdout **desde 2024-07-01 00:00 UTC**.
- **Causa:** el corte de `simulate_symbol` (`open_time < HOLDOUT_START`) se aplica solo a las velas.
  - La última vela cierra exactamente a las 00:00 y aplica `settle_and_decide` con la liquidación de ese instante.
  - Afecta a las evaluaciones de PQ-23 a PQ-25 desde el Sprint 2.
- **Impacto medido (insignificante):**
  - En H2, la configuración elegida estaba fuera de posición ese día (retorno 0) y B1 movió −0,003 %.
  - Sin ese día, el Sharpe pasa de 5,573 a 5,575, el CAGR de 5,030 % a 5,033 % y el de B1 de 0,659 a 0,660.
  - En H1 el cambio es igual de pequeño.
  - Ningún gate ni prueba de PQ-48 cambia de resultado.
- **Mitigación hoy:** la capa gold excluye esa valoración y todo lo que se devenga en el holdout.
  Sus hechos terminan el 2024-06-29.
- **Solución pendiente (PQ-50):**
  - La corrección del código exige volver a ejecutar la evaluación, que cuenta en N (pre-registro §10).
  - Se hará en la misma reejecución que pida PQ-17 si las comisiones reales son más altas, o
    al preparar la evaluación del holdout.
  - Sea como sea, la evaluación del holdout debe contar esa liquidación como suya, y la del
    desarrollo no.
- **Corregido en código (PQ-66, 2026-11-21):** con `end`, `simulate_symbol` ya no cobra ni decide
  con la liquidación de `end`; la última valoración sigue en `end`. Prueba de regresión:
  `test_development_does_not_collect_or_decide_at_the_boundary`. **Los artefactos actuales siguen
  siendo los de antes**: la reejecución única de H1 y H2, que cuenta en N, espera a que PQ-17 confirme
  las comisiones (enmienda 1.11). Pasa a *Resuelto* con esa reejecución.

### KE-015: `CERTIFICATE_VERIFY_FAILED` contra Binance en una red con inspección TLS

- **Síntoma:** `pq paper run` o `pq ingest --source api` fallan con
  `[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate`.
  `curl` también falla. En otra red, el mismo comando funciona.
- **Causa:** un cortafuegos de la red (visto el 2026-11-06: Fortinet) intercepta el TLS hacia
  `*.binance.com` y presenta un certificado firmado por su propia CA, que no está en el almacén de
  `certifi`. Se confirma mirando el emisor:
  `openssl s_client -connect api.binance.com:443 -servername api.binance.com </dev/null | openssl x509 -noout -issuer`.
  Si el emisor no es una CA pública, la red está inspeccionando el tráfico. Otros dominios (p. ej.
  `github.com`) pueden no estar interceptados.
- **Workaround:** **nunca desactivar la verificación de certificados.**
  - Lo más simple: usar otra red (casa, datos móviles) o el servidor compartido (PQ-115).
  - Si la red es de confianza y su CA está disponible: `export SSL_CERT_FILE=/ruta/ca-de-la-red.pem`.
    `httpx` 0.28 la usa en lugar de `certifi` (`httpx/_config.py`). Sin esa variable, nada cambia.
  - Los tests no se ven afectados: no salen a la red (`httpx.MockTransport`).

### KE-016: el backtest del carry ejecuta en la vela que abre en *t*, no en *t* + 1 h

- **Síntoma:** lo encontró la revisión adversarial de PQ-54 al comparar el runner con el backtest.
  La enmienda 1.1 del pre-registro dice que las órdenes se ejecutan al `open` de la vela que
  **abre en t + 1 h**. Con un precio que sube 1 por hora, una decisión a las 00:00 se ejecuta al
  `open` de la vela de las 00:00 (124) y no al de la de las 01:00 (125).
- **Causa:** `simulate_symbol` decide al cierre de la vela que termina en *t* y marca la orden
  como pendiente. La ejecuta en la iteración siguiente, que es la vela que **abre** en *t*. Le
  falta esperar una vela más.
- **Qué no es:** no es look-ahead. La tasa liquidada en *t* se conoce en *t*, y se opera después.
  Es una latencia de 0 h en lugar de 1 h: el backtest opera una hora antes de lo pre-registrado.
- **Impacto:** por medir. Hay que volver a ejecutar la evaluación, y esa ejecución cuenta en N
  (pre-registro §10).
- **Decisión (titular, 2026-11-07):** el backtest no se toca en PQ-54. Se corrige junto con KE-014,
  en la misma reejecución (PQ-50 o la que pida PQ-17), que cuenta en N. El runner de paper
  (PQ-54) ya aplica la latencia de 1 h.
- **Corregido en código (PQ-66, 2026-11-21):** la orden de una decisión en *t* se ejecuta al `open`
  de la vela que abre en *t* + 1 h, o de la siguiente con precio. `SymbolResult.executions` registra
  cada ejecución para auditarlo. Pruebas: `test_orders_fill_at_the_open_of_the_bar_one_hour_after_the_decision`
  y `test_a_missing_bar_at_t_plus_one_fills_at_the_next_one`. Igual que KE-014, pasa a *Resuelto* con
  la reejecución.

### KE-017: los logs no enmascaraban secretos dentro de textos libres

- **Síntoma:** lo encontró el code review final (PQ-61). Un token con el formato de Telegram dentro
  de `detail=` (por ejemplo, la URL de un error HTTP) salía tal cual en el log y en la alerta
  reenviada a Telegram.
- **Causa:** dos defectos juntos. El procesador `redact_secrets` solo enmascaraba `SecretStr` y
  campos con nombre sensible: los **valores** de texto no pasaban por `redact_text`, aunque
  `AGENTS.md` decía que sí. Y el patrón de Telegram de `redact_text` exigía un límite de palabra
  antes de los dígitos, así que no reconocía el token en su forma real, dentro de la URL
  (`/bot<token>/sendMessage`).
- **Impacto:** no hay constancia de una fuga. Los adaptadores registran el tipo de la excepción y no
  la URL; el riesgo estaba en el `str(exc)` que el runner registra de cualquier excepción.
- **Solución:** `_redact` aplica `redact_text` a todo valor `str`, también dentro de listas y tuplas,
  y el patrón acepta el prefijo `bot`. Pruebas en `tests/unit/ops/` (log, alerta y URL).
  **Resuelto** (PQ-118).

### KE-018: el stream de futuros de Binance abre pero no envía nada

- **Síntoma:** encontrado al probar PQ-80 contra Binance. `wss://fstream.binance.com/stream?streams=solusdt@markPrice@1s`
  completa el handshake en ~1,6 s, pero no llega ningún mensaje: `recv` vence a los 10 s. El stream
  spot (`stream.binance.com:9443/stream`) sí funciona.
- **Causa:** Binance movió los streams de mercado de USDⓈ-M a la ruta **`/market`**
  (`wss://fstream.binance.com/market/stream?...`, verificado el 2026-11-22, también para `kline_1h`).
  La ruta antigua sigue aceptando conexiones, por eso no hay error.
- **Solución:** `FUTURES_WS` apunta a `/market`. Además, el hilo del stream trata **el silencio como
  un corte** (`recv(timeout=30)`) y reconecta, y el runner cae a REST si el precio tiene más de 15 s.
  Un cambio parecido en el futuro ya no deja precios viejos. **Resuelto** (PR de PQ-80).

### KE-019: `capture_logs` no ve los eventos del runner después de otras pruebas

- **Síntoma:** al agregar la prueba de datos atrasados (PQ-98), pasaba sola pero fallaba en la
  suite: `structlog.testing.capture_logs()` no capturaba ningún evento del runner.
- **Causa:** `test_paper_monitoring.py` hace `monkeypatch.setattr(runner.log, "error", …)` sobre el
  *proxy* perezoso de structlog. Para restaurarlo, `monkeypatch` guarda `getattr(log, "error")`, que
  resuelve el logger con la configuración de ese momento, y al deshacer **fija** ese método en el
  proxy. Desde entonces, `log.error` ya no sigue la configuración global y `capture_logs` no lo ve.
- **Solución:** en las pruebas del runner, verificar los eventos con el mismo patrón
  (`monkeypatch.setattr(runner_module.log, "<nivel>", …)`), que no depende del orden de las
  pruebas. Una corrección de fondo sería no parchear el proxy en `test_paper_monitoring.py`.
  **Resuelto** (PQ-98).

### KE-020: en Docker Desktop, la «red del host» no es la de WSL

- **Síntoma:** al probar el perfil `observability` en la laptop (PQ-71), Prometheus no podía leer
  `127.0.0.1:9108` del runner (`connection refused`). Desde WSL tampoco respondían Grafana ni
  Prometheus en `127.0.0.1`, aunque los contenedores estaban sanos.
- **Causa:** con `network_mode: host`, Docker Desktop usa el espacio de red de **su** VM
  (`docker-desktop`). Su `127.0.0.1` no es el de la distro de WSL donde corre el runner. En una VM
  Linux con Docker Engine (el servidor, PQ-57), el host es la propia VM y funciona como está
  diseñado.
- **Solución:** en la laptop, para probar la pila, el exportador corre en un contenedor con
  `--network host` y la imagen del proyecto, y las consultas se hacen con `docker exec` desde un
  contenedor de la pila (ver «Verificación de la pila» en el
  [runbook de observabilidad](observabilidad.md#verificacion-de-la-pila)). En el servidor no
  hace falta nada. **Workaround documentado.**

### KE-021: el silver de mercados de Polymarket tumbó WSL por falta de memoria

- **Síntoma:** el 2026-11-24, al construir el silver tras ingerir el catálogo completo, WSL2 se
  cerró de golpe. Se cayeron el runner, el vigilante, el dashboard, el reintento de Oracle y la
  ingesta.
- **Causa:** `build_markets` recibía todo el bronze ya cargado (`read_bronze` concatena los 51 meses
  con el JSON crudo) y además creaba un diccionario de Python por mercado. Midió 20,3 MB por cada
  1.000 mercados. Con 407.848 mercados eran unos 8 GB, y WSL tiene 5 GB. Ese día además corrían a la
  vez dos agentes con `make check`.
- **Solución:**
    - `build_markets_from_files` lee archivo por archivo, en tandas de 5.000 filas y solo con
      `raw` y `fetched_at`. Cada tanda se tipa y el crudo se descarta.
    - Con 281.148 mercados (2026), el pico real es de 1.032 MB y el catálogo tipado ocupa 140 MB.
    - Un test comprueba que da lo mismo que la versión en memoria.

  **Resuelto.**
- **Prevención:** no lanzar varios procesos pesados a la vez en la laptop. Para medir el pico de un
  proceso, usar `resource.getrusage(...).ru_maxrss`; `ulimit -v` corta antes de tiempo, porque
  polars reserva mucha memoria virtual que no usa.

## KE-022: la descarga del catálogo de Polymarket juntaba el mes entero en memoria

- **Síntoma:** `pq polymarket mercados` para 2026-06 pasa de 3 GB de memoria y sigue subiendo. Con
  los ~5,8 GB de WSL, un mes más grande lo vuelve a tumbar, como en KE-021.
- **Causa:** `closed_markets` devolvía la lista de todas las páginas del mes, y `ingest_markets`
  copiaba cada fila a JSON antes de escribir. Un mes de 2026 tiene más de 110.000 mercados, unos
  20 MB de JSON por cada 1.000: más de 2 GB solo de texto, más los diccionarios.
- **Arreglo:**
    - `closed_markets` es un generador. Retiene solo las páginas de una ventana, como mucho
      2.100 filas, hasta saber si cabe en el tope de offset de Gamma.
    - `ingest_markets` escribe el mes por tandas de `BATCH_ROWS` con un `ParquetWriter`, en un
      `.tmp` que solo se renombra si el mes llega entero.
    - `fetched_at` pasa a ser la hora de cada página y no la del final del mes. Es más fiel al
      point-in-time, porque un mes tarda unos 20 minutos en bajar.

  **Resuelto.**
- **Prevención:** mientras corre una ingesta larga, `~/pq-ingesta/vigilante-memoria.sh` la corta
  si pasa de 3,8 GB. Repetir un mes cuesta menos que un cierre de WSL.

## KE-023: un precio imposible del CLOB tumbaba todo el silver de precios de Polymarket

- **Síntoma:** `pq polymarket silver` termina con «silver no se construyó: polymarket/prices: falló
  el check 'precios en [0, 1]': 2 filas».
- **Causa:** el CLOB devolvió, para un mercado de mayo de 2025, el punto diario del 2025-04-26
  00:00:06 UTC con precios 1,0025 y −0,0025 en sus dos resultados (suman 1, pero se salen del
  rango). El check rechazaba la tabla entera por esas dos filas.
- **Arreglo:** como el relleno de 0,5 (pre-registro §4), el punto se conserva en `raw_price`,
  `price` queda nulo y la fila lleva `is_out_of_range`. La evaluación ya ignora los precios nulos.
  Si hay más de `MAX_OUT_OF_RANGE` (100) a la vez, el silver sigue fallando: sería un fallo de la
  fuente, no un dato suelto. La regla se fijó **antes** de ejecutar la evaluación de PQ-93.

  **Resuelto.**
- **Prevención:** el informe de calidad cuenta los precios fuera de rango en cada construcción.

## KE-024: los mutantes de `gold.validate` se colgaban y contaban como detectados

- **Síntoma:** `make mutation` se queda parado en los mutantes de `gold.validate`. Los procesos
  `mutmut: …gold.x_validate__mutmut_N` siguen vivos varios minutos con 0 % de CPU (en
  `futex_wait_queue`) y terminan como `timeout`. La medición del 25-nov se quedó horas en 1622/2900.
- **Causa:** mutmut 3 crea cada mutante con `fork()` desde el proceso que ya ejecutó todas las
  pruebas para medir tiempos. polars tenía ahí su pool de hilos creado, y los hilos no sobreviven
  a un `fork`. En el hijo, la primera operación paralela de polars espera a un hilo que no existe.
  El límite de mutmut es de **tiempo de CPU**, así que un proceso dormido no lo alcanza hasta el
  tope de reloj. Lo grave es que `timeout` cuenta como detectado: sobrevivientes reales inflaban
  el score. Los «timeout espurios» que PQ-99 atribuyó a la lentitud (`timeout_constant`) eran,
  muy probablemente, este mismo cuelgue.
- **Arreglo:** `process_isolation = "forkserver"` en `[tool.mutmut]`. Los procesos se crean desde
  un servidor que solo importa y recolecta las pruebas, sin ejecutar polars. Con esto, el mutante
  `gold.x_validate__mutmut_10` pasa de colgarse a resolverse en segundos.

  **Resuelto** (PQ-121).
- **Prevención:** si `make mutation` se para, mirar la CPU de los procesos `mutmut:`. Si están a
  0 % no es lentitud sino un cuelgue, y el informe no es fiable. No subir `timeout_constant` para
  taparlo.
