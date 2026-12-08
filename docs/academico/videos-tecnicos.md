# Videos técnicos: machine learning y agente de IA

Dos videos de **3 minutos como máximo** cada uno, con **explicación técnica y de funcionamiento**
(no de negocio). Deben responder: **¿cómo funciona técnicamente la solución y por qué la
implementamos así?** El profesor no conoce el proyecto: cada video abre con una frase de contexto.

Formato: solo voz, sin cámara, grabado con OBS (preparación en [Feria: póster y video](feria.md)).

## Antes de grabar

1. **Dashboard y MLflow corriendo.** Dashboard en <http://localhost:8501> y MLflow en
   <http://127.0.0.1:5000> (`make mlflow-ui`; nunca `uvx mlflow ui` a secas, ver KE-024 en
   [errores conocidos](../runbooks/errores-conocidos.md)).
2. **Predicción de hoy al día.** Si «¿Qué predice hoy?» dice que no hay datos de hoy, hay que
   ingestar el funding y las velas recientes y reconstruir silver (lo indica la propia página).
   Hace falta una red que no bloquee Binance: los datos del celular sirven, la red de la universidad
   no.
3. **Pestañas abiertas en el navegador, en este orden:**
   - video 1: esta página (diagrama de ML), el
     [estudio del modelo predictivo](../investigacion/2026-10-30-modelo-predictivo-funding.md),
     MLflow ya preparado (paso 4) y el dashboard en «¿Qué predice hoy? Funding en vivo»;
   - video 2: esta página (diagramas del agente), el código
     `src/prometheus_platform/api/paper/assistant.py` en el editor y una terminal.
4. **MLflow preparado.** MLflow 3 abre cada experimento en una vista de trazas de IA generativa,
   que aquí está vacía. Los ensayos están en la vista de *runs*:
   1. Abre <http://127.0.0.1:5000/#/experiments/2/runs>: «Training runs» del experimento
      `funding-model`, con «45 matching runs» abajo. Son tres ejecuciones del estudio de 15 runs
      cada una: v1, v2 con el error y v2 corregida.
   2. En el buscador pega `tags.hypothesis = 'clasificacion' and tags.target_mode = 'residual'` y
      pulsa Enter: quedan 14 (cada modelo aparece dos veces, porque el error de la v2 solo afectaba a
      la regresión).
   3. «Columns» → marca `auc` y `f1` en *Metrics*. Haz clic en el encabezado `auc` para ordenar de
      mayor a menor: arriba `random_forest:tuned` con 0,977 y abajo `regla_s9:default` con 0,882.
   4. Cierra el panel «MLflow Assistant» con la X para que la tabla ocupe la pantalla.

   Prepáralo antes de grabar. En el video basta con mostrar los 45 runs (paso 1) y luego la tabla
   filtrada (pasos 2 y 3).
5. **Demo del agente en la terminal** (no hay clave de la API de Claude en la máquina; ver abajo):

   ```bash
   cd ~/code/prometheus-platform && git pull
   PQ_ENVIRONMENT=paper PQ_DATA_DIR=$PWD/data \
     uv run python scripts/demo_asistente.py "¿Por qué no hay posición abierta hoy?"
   ```

   Córrela una vez antes de grabar para saber qué va a salir, y agranda la letra de la terminal.

Cada guion tiene unas 450 palabras: a buen ritmo son 3 minutos. Si te pasas, salta las
frases marcadas con *(opcional)*.

## Video 1 · Machine learning: el modelo predictivo del funding

### Diagrama del pipeline

```mermaid
flowchart LR
    A["Binance<br/>velas y funding<br/>5 monedas"] --> B["Lakehouse<br/>bronze → silver → gold<br/>checks de calidad"]
    B --> C["Panel point-in-time<br/>23 628 liquidaciones<br/>13 variables"]
    C --> D["Walk-forward<br/>5 pliegues con hueco<br/>GridSearch anidado"]
    D --> E["Ridge · Random Forest<br/>Gradient Boosting · Logística<br/>contra 2 baselines"]
    E --> F["MLflow<br/>45 ensayos"]
    E --> G["Clasificador<br/>¿funding &gt; 20 %?"]
    G --> H["Dashboard<br/>predicción de hoy<br/>y su explicación"]
    G --> I["Drift<br/>PSI y ECE"]
```

### Guion

| Tiempo | Qué dices | Qué se ve |
|---|---|---|
| 0:00–0:20 | «PrometheusQuant es una plataforma de investigación de trading de criptomonedas. En los contratos perpetuos, cada ocho horas una parte del mercado le paga a la otra una tasa llamada *funding*. Saber cuándo esa tasa va a ser alta dice cuándo conviene entrar a nuestra estrategia, el *carry*. Eso intenta predecir el modelo.» | El diagrama del pipeline |
| 0:20–0:50 | «Los datos vienen de Binance: velas y funding de cinco monedas. Pasan por un lakehouse de tres capas con controles de duplicados, huecos y atípicos. De ahí salen 23 628 liquidaciones con 13 variables *point-in-time*, o sea, sin información que no existía en ese momento: la tasa y sus rezagos, sus medias móviles, el *basis* contra el spot y la volatilidad. El análisis exploratorio mostró que la tasa es muy persistente, con correlación de 0,83 entre liquidaciones seguidas: el rival a batir es repetir la tasa actual.» | Recorre el diagrama de izquierda a derecha |
| 0:50–1:35 | «Es aprendizaje supervisado con dos tareas: regresión, para predecir la próxima tasa, y clasificación, para saber si superará el 20 % anual, el umbral de entrada. Comparamos Ridge, Random Forest, Gradient Boosting y regresión logística contra dos baselines ingenuos. Sin redes neuronales: con unas 24 000 filas tabulares, los árboles son el estado del arte y se auditan mejor. La validación es *walk-forward*: cinco pliegues en orden temporal, entrenando siempre con el pasado, con un hueco antes del futuro. Los hiperparámetros salen de un GridSearch anidado dentro de cada pliegue, y el recorte de colas usa solo cuantiles del entrenamiento. Todo para que no se filtre el futuro, el error más común en finanzas.» | El estudio, secciones 5.1 y 5.2 |
| 1:35–2:15 | «La primera regresión perdió contra la persistencia: no podía reproducir los picos extremos. La reformulamos para predecir el **cambio** sobre la tasa actual y ahí gana, aunque poco: un 0,7 % menos de error, significativo con el test de Diebold-Mariano, p = 0,043. Donde el modelo sí aporta es en clasificación: el Random Forest sube el AUC de 0,882 de la regla simple a 0,977, y baja los falsos positivos de 972 a 505, casi la mitad de entradas malas. Cada ejecución queda en MLflow, 45 en este estudio. No borramos las malas: cuentan en la corrección por pruebas múltiples.» | Tablas de 5.3 y curva ROC; luego MLflow: los 45 runs y la tabla filtrada con `auc` y `f1` (paso 4) |
| 2:15–3:00 | «En el dashboard, el clasificador se aplica a las liquidaciones de hoy [lee lo que muestre la página]. Para cada moneda explicamos por qué: cuánto cambiaría la probabilidad si cada variable tuviera su valor típico. Lo hicimos con permutación y sustitución, no con SHAP, porque SHAP trae dependencias frágiles en el servidor ARM. *(opcional)* También vigilamos el drift: PSI para los datos y error de calibración para el modelo. Una decisión clave: el modelo todavía **no** decide operaciones. Usarlo en la estrategia es una hipótesis nueva, que pre-registramos y archivamos, porque desde 2025 el funding no llega al umbral.» | «¿Qué predice hoy?»; abre «Por qué predice esto para cada moneda» |

## Video 2 · IA: el asistente `/pregunta` del bot de Telegram

**Cómo presentarlo (decisión del 2026-12-08):** es **un solo agente con herramientas**, y así se
cuenta. El «flujo de interacción» es el de los componentes: usuario, bot, modelo, registro de
herramientas y archivos. El video explica por qué no hacen falta más agentes
([ADR-0013](../adr/0013-asistente-de-solo-lectura.md)).

**Sobre la demo:** la máquina no tiene clave de la API de Claude, así que el asistente nunca ha
respondido una pregunta real. `scripts/demo_asistente.py` recorre el **bucle real**
(`Assistant.answer`) con las **herramientas reales** sobre los **datos reales** del paper; solo la
llamada a la API la sustituye un guion que pide dos herramientas y luego devuelve un texto marcado
como simulado. El video lo dice en voz alta.

### Componentes y su rol

```mermaid
flowchart LR
    U["Usuario<br/>Telegram"] -->|/pregunta| B["Bot<br/>autoriza el chat<br/>y transporta"]
    B --> A["Asistente<br/>bucle de herramientas<br/>máx. 6 vueltas"]
    A <-->|Messages API| M["Claude Opus 5.5<br/>entiende, decide qué leer<br/>y redacta"]
    A --> R{"Registro cerrado<br/>de herramientas"}
    R --> T1["estado_paper"]
    R --> T2["decisiones_recientes"]
    R --> T3["evaluaciones"]
    T1 & T2 & T3 --> D[("Archivos de solo lectura<br/>diario, heartbeat,<br/>resultados")]
    A --> C["Contador de costes<br/>tope 1 USD/día"]
```

### Flujo de una pregunta

```mermaid
sequenceDiagram
    actor U as Usuario
    participant B as Bot de Telegram
    participant A as Asistente
    participant M as Claude (Messages API)
    participant H as Herramientas (solo lectura)
    U->>B: /pregunta ¿por qué no hay posición?
    B->>A: chat autorizado → pregunta (máx. 500 caracteres)
    A->>A: ¿pasó el tope de gasto del día?
    A->>M: prompt de sistema + pregunta + 3 herramientas
    M-->>A: stop_reason = tool_use (estado_paper, decisiones_recientes)
    A->>H: ejecuta cada herramienta pedida
    H-->>A: JSON con el estado real
    A->>M: tool_result en la misma conversación
    M-->>A: stop_reason = end_turn + texto
    A->>A: registra tokens y coste
    A-->>B: respuesta
    B-->>U: respuesta en español llano
```

### Guion

| Tiempo | Qué dices | Qué se ve |
|---|---|---|
| 0:00–0:15 | «PrometheusQuant es una plataforma de investigación y paper trading de criptomonedas. La parte de IA es un asistente en nuestro bot de Telegram: con el comando /pregunta, alguien pregunta en lenguaje natural, por ejemplo "¿por qué no hay posición abierta hoy?", y recibe una respuesta con el estado real del sistema.» | El diagrama de componentes |
| 0:15–0:50 | «El modelo es Claude Opus 5.5, de Anthropic, por la Messages API y con esfuerzo bajo, porque son conversaciones cortas. Es **un solo agente**, a propósito. Su rol: entender la pregunta, decidir qué datos necesita y redactar la respuesta. Alrededor, cada componente determinista tiene su rol: el bot autoriza el chat y transporta los mensajes; el registro de herramientas es la única puerta a los datos; y un contador de costes apaga el asistente si pasa de un dólar al día.» | El diagrama de componentes, de izquierda a derecha |
| 0:50–1:20 | «Tiene tres herramientas, todas de solo lectura. *estado_paper*: capital, posiciones, kill-switch y heartbeat del runner. *decisiones_recientes*: las últimas liquidaciones con su señal y la decisión de la regla. *evaluaciones*: los gates de las pruebas estadísticas. No hay ninguna herramienta para operar. El registro es cerrado: si el modelo pide otra cosa, recibe un error. Y una prueba verifica que este módulo ni siquiera importa el bróker.» | `assistant.py`: el docstring con la tabla de herramientas y la función `run_tool` |
| 1:20–1:55 | «El flujo: el usuario escribe /pregunta. El bot verifica el chat, recorta la pregunta a 500 caracteres y revisa el tope de gasto. Llama a la API con el prompt de sistema, la pregunta y las tres herramientas. Si el modelo responde *tool_use*, el bot ejecuta las herramientas y le devuelve los resultados en la misma conversación. Eso se repite hasta que el modelo responde con texto, con un máximo de seis vueltas. Al final se registra el coste y la respuesta vuelve a Telegram.» | El diagrama de secuencia |
| 1:55–2:35 | «No tenemos clave de API en esta máquina, así que en la demo un guion hace de modelo; el bucle, las herramientas y los datos son los reales. Vuelta uno: el modelo pide dos herramientas a la vez. Vuelta dos: recibe los resultados [lee lo que muestre: posiciones, y la `s_k_anualizada` frente al 20 % de la regla]. Con eso, Claude redactaría la respuesta. Y la prueba de seguridad: una herramienta inventada, *cerrar_posicion*, devuelve error y no hace nada.» | La terminal con `scripts/demo_asistente.py` |
| 2:35–3:00 | «¿Por qué así? Un solo agente basta: todas las preguntas se responden con las mismas tres fuentes, y más agentes sumarían latencia y coste sin mejorar nada. Es de solo lectura porque un error al explicar se tolera, uno al operar no. Y corre dentro del bot, no en la nube, porque las herramientas leen archivos locales. *(opcional)* El proyecto mismo lo construimos con agentes, Claude Code y Codex coordinados por Jira, pero eso es el proceso, no el producto.» | El diagrama de componentes |

## De dónde sale cada cifra

| Cifra | Fuente |
|---|---|
| 23 628 liquidaciones, 5 pliegues, AUC, F1, falsos positivos, Diebold-Mariano | `data/research/funding_model/residual/summary.json` y el [estudio del modelo](../investigacion/2026-10-30-modelo-predictivo-funding.md) |
| 13 variables | `FEATURES` en `research/funding_model.py` (las mismas usa la predicción del dashboard) |
| Correlación de 0,83 entre tasas seguidas | Estudio del modelo, sección 5.1 (del EDA, PQ-31) |
| 45 ensayos en MLflow | Estudio del modelo; experimento `funding-model` en `data/mlflow/mlflow.db` |
| Umbrales de drift | `research/drift.py` y el runbook de drift |
| H3 archivada; el funding no supera el umbral desde 2025 | [Decisión del carry](../estrategias/01-carry/decision.md) |
| Modelo, herramientas, 500 caracteres, 6 vueltas, tope diario | `api/paper/assistant.py`, `ops/settings.py` y [ADR-0013](../adr/0013-asistente-de-solo-lectura.md) |
