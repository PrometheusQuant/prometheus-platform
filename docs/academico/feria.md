# Feria: póster y video de la demo (PQ-77)

## Póster A3

[**Descargar el póster (PDF, A3)**](poster-feria.pdf)

Una página con:

- el problema y el protocolo como respuesta;
- la evidencia: H1 y H2 contra sus benchmarks, el exceso sobre el 4 % y la prueba final con
  datos nunca vistos, en la que el carry y la tendencia se descartaron;
- el riesgo de quiebra del exchange;
- la arquitectura y lo que sigue;
- un QR a la [página de resultados](../resultados.md).

**Ninguna cifra va a mano:** sale de los mismos artefactos que el informe final y la página
pública. Se regenera con:

```bash
make poster      # pq report inputs + Typst → docs/academico/poster-feria.pdf
```

Fuente: `reports/poster/poster.typ`. El QR (`reports/poster/qr-resultados.svg`) apunta a
`https://prometheusquant.github.io/prometheus-platform/resultados/`.

**Para imprimir:** A3 vertical, a color, sin escalar («tamaño real»). Antes de imprimir, comprueba
con el celular que el QR abre la página.

## Video de la demo (2 a 3 minutos)

Es el **plan B** si en la feria falla internet o el dashboard: se reproduce desde la laptop, sin
red. Se graba con la demo real: el runner, el vigilante y el dashboard corriendo, y el celular con
el grupo de Telegram.

**Cómo grabarlo:**

- **Pantalla:** en Windows, `Win + Alt + R` (Xbox Game Bar) graba la ventana del navegador; o
  `Win + Shift + S` → *Grabar*.
- **Celular:** su grabador de pantalla, para la parte de Telegram. Después se unen los dos clips.
- **Navegador:** abre el dashboard en <http://localhost:8501/?modo=feria>, para que la letra se lea
  en la pantalla grande.

| Tiempo | Toma | Qué se ve | Qué se dice |
|---|---|---|---|
| 0:00–0:15 | 1 | Título del tablero en modo feria | «PrometheusQuant prueba estrategias de cripto con reglas fijadas antes de ver los resultados, y solo opera las que superan una prueba final con datos nunca vistos.» |
| 0:15–0:40 | 2 | «¿Funciona? Carry y gates»: H1 y H2 | «H2 pasó los cuatro gates en el desarrollo, pero con datos nunca vistos ganó 0,22 % anual: la descartamos, y no opera con dinero real.» |
| 0:40–1:00 | 3 | «¿Qué riesgo hay? Simulación» | «El riesgo que manda es que quiebre el exchange: con ese número calibramos el límite de capital.» |
| 1:00–1:30 | 4 | «¿Cómo va en vivo?»: equity, posiciones y último latido | «Esto corre ahora mismo: dinero simulado sobre precios reales de Binance, con un ciclo por minuto.» |
| 1:30–1:50 | 5 | «¿Qué predice hoy?» y «¿Y si invierto?» con un monto | «El modelo dice qué tan probable es un funding alto hoy; y cualquiera puede simular su inversión.» |
| 1:50–2:30 | 6 | Celular: `/estado`, después `/kill` con su código, y la alerta en el grupo | «Desde el celular vemos el estado y, si algo va mal, detenemos todo: el bot pide un código para que un toque accidental no lo active.» |
| 2:30–2:45 | 7 | Dashboard: el kill-switch activado | «El kill-switch quedó activado; rearmarlo exige la terminal y un nombre.» |
| 2:45–3:00 | 8 | Póster o página de resultados con el QR | «Los resultados están en esta página, actualizados. No prometemos rentabilidad: prometemos no engañarnos.» |

**Después de grabar:** rearma el kill-switch con
`uv run pq paper kill --reset --confirm --by <nombre>` y comprueba con `/estado` que quedó
*ARMADO*.

**Dónde guardarlo:** el archivo de video **no va en git** (pesa demasiado). Súbelo a la carpeta
compartida del equipo y pon el enlace en esta página, en lugar de esta línea.

## Video para el profesor (5 minutos, simulacro de examen)

Lo pidió el profesor para calificar: **1 minuto de pitch, 1 de segmento de mercado y propuesta de
valor, y 3 del programa** (solo el dashboard). Se graba la pantalla con OBS y se oye una sola voz,
sin cámara. No es el video de la feria (ese es el plan B de la sección anterior).

### Antes de grabar (5 minutos)

1. El runtime corriendo: en el dashboard, «Runner en marcha» y «Kill-switch armado».
2. En el navegador, dos pestañas:
   - el pitch (diapositivas), para los minutos 1 y 2;
   - el dashboard en <http://localhost:8501/?modo=feria>, ya cargado en «Inicio». La primera
     carga entrena modelos: abre antes «¿Y si invierto?» para que no haga esperar en la toma.
3. En OBS: una escena con *Captura de ventana* del navegador y el micrófono; 1920 × 1080.
   - Graba **todo en un solo archivo y usa «Pausar» entre bloques**: así no hace falta editar.
   - Si no aparece el botón de pausa, en *Ajustes → Salida*, cambia *Calidad de grabación* a
     «Alta calidad» (con «Igual que la transmisión» OBS no permite pausar).
4. Ten el guion en el celular o en otra pantalla. Léelo una vez en voz alta con cronómetro: a
   ritmo tranquilo cada bloque dura lo que dice la tabla.

Las cifras del guion son las del 30-nov-2026. Si cambian (por ejemplo, los días de paper o las
liquidaciones), di la que se ve en pantalla.

### Bloque 1 · Pitch (0:00–1:00)

**Pantalla:** el pitch (<https://claude.ai/artifact/6VNs6g18vPnJ1jg1oLy1tT>), en pantalla completa.
Cada párrafo va con una diapositiva; pasa a la siguiente al empezar el párrafo.

| Frase | Diapositiva |
|---|---|
| «Hola, soy David…» y el primer párrafo | 2 · «El problema» (se abre con `#slide-2`) |
| «PrometheusQuant hace lo contrario…» | 4 · «Nuestra respuesta»: los seis pasos del protocolo |
| «El resultado es honesto…» | 7 · «Dos estrategias llegaron. Ninguna pasó.» |

> Hola, soy David, de PrometheusQuant. En cripto es muy fácil engañarse: pruebas cien variantes de
> una estrategia, te quedas con la que mejor salió en el pasado, olvidas las comisiones y crees que
> encontraste dinero fácil. Ese backtest casi nunca se repite con dinero real.
>
> PrometheusQuant hace lo contrario. Fijamos las reglas en un pre-registro antes de ver los
> resultados; contamos cada intento, y ya llevamos 107; descontamos comisiones y slippage reales;
> y cada estrategia tiene una sola prueba final con datos que nunca vio.
>
> El resultado es honesto: probamos cinco estrategias y las cinco quedaron descartadas, así que no
> arriesgamos ni un dólar. Eso no es un fracaso: es exactamente lo que el sistema tiene que hacer.

### Bloque 2 · Segmento de mercado y propuesta de valor (1:00–2:00)

**Pantalla:** el mismo pitch, en las dos diapositivas del final, hechas para este video.

| Frase | Diapositiva |
|---|---|
| «¿Para quién es?…» (primer párrafo) | 16 · «Para quién es»: segmento de hoy e hipótesis |
| «¿Qué alternativas tiene?…» (segundo párrafo) | 17 · «Decir que no, antes de poner dinero»: la tabla de alternativas |

> ¿Para quién es? Nuestro segmento hoy es concreto: el inversor cuantitativo minorista que opera
> con capital propio y pequeño, menos de mil dólares, en un exchange como Binance, y que quiere
> decidir con evidencia antes de arriesgarlo. Ese primer usuario real somos nosotros. Como hipótesis
> por validar, el mismo problema lo tienen los traders algorítmicos minoristas de Latinoamérica que
> hoy confían en backtests ingenuos.
>
> ¿Qué alternativas tiene? Los bots del exchange, servicios como 3Commas, herramientas abiertas
> como Freqtrade, o simplemente una stablecoin. Los bots prometen facilidad, pero no controlan el
> sobreajuste. Nosotros no competimos en prometer rendimiento: somos la única opción que cuenta
> cada intento, descuenta los costes reales, incluye el riesgo de que quiebre el exchange y te dice
> cuándo una estrategia no sirve, antes de poner dinero. Y la vara mínima es clara: ganarle a una
> stablecoin al 4 % anual.

### Bloque 3 · El programa: el dashboard (2:00–5:00)

| Tiempo | Página del dashboard | Qué hacer en pantalla |
|---|---|---|
| 2:00–2:30 | Inicio: ¿cómo va? | Señalar el recuadro del paper trading y luego las cinco tarjetas. |
| 2:30–3:15 | ¿Funciona? Carry y gates | Señalar la línea «prueba final: no pasa», la tabla de gates y la curva. |
| 3:15–3:55 | ¿Y si invierto? Simula tu inversión | Dejar 1.000 USD y 1 año; después mover la quiebra del exchange a la derecha. |
| 3:55–4:40 | ¿Cómo va en vivo? Paper trading | Señalar «Runner en marcha», el kill-switch, las liquidaciones y bajar a los costes. |
| 4:40–5:00 | Inicio: ¿cómo va? | Volver a la portada para cerrar. |

**2:00 · Inicio**

> Este es el dashboard, corriendo en vivo. La portada responde «¿cómo va?» en diez segundos.
> Arriba, el paper trading: dinero simulado sobre precios reales de Binance, que lleva 17 días en
> marcha. Abajo, las cinco estrategias con su veredicto: el carry y la tendencia, descartados en la
> prueba final; el momentum, el sentimiento y Polymarket, ya en el desarrollo.

**2:30 · ¿Funciona? Carry y gates**

> Veamos la mejor candidata, el carry de funding: compra el activo y vende el perpetuo para cobrar
> el funding sin apostar al precio. En el desarrollo pasó las cuatro condiciones: un Deflated Sharpe
> de 1, una probabilidad de sobreajuste del 2 %, un estadístico t de 11,8, y le ganó a estar siempre
> invertido: 5,1 % anual frente a 2,3 %. Pero aquí arriba dice «prueba final: no pasa». Con datos
> nunca vistos ganó 0,22 % al año, y exigíamos más del 4 %. Por eso no opera con dinero real.

**3:15 · ¿Y si invierto?**

> Esta página es para el usuario. Pones tu capital, digamos mil dólares, el horizonte y la
> probabilidad de que quiebre el exchange. Con un 2 % de quiebra, la mediana termina en 1.033
> dólares, por debajo de los 1.040 de la stablecoin, y hay un 18 % de probabilidad de perder
> dinero. Si subo el riesgo de quiebra, mira cómo empeora. El riesgo que manda no es el mercado:
> es el exchange.

**3:55 · ¿Cómo va en vivo?**

> Y esto corre ahora mismo: el runner está en marcha, el último ciclo fue hace un minuto y el
> kill-switch está armado. El capital sigue en mil dólares, y es a propósito: en 159 liquidaciones
> de funding ninguna llegó al umbral del 20 % anual; la más alta fue 8,6 %. Así que la regla manda
> esperar: un sistema disciplinado también sabe no operar. Más abajo comparamos costes: en 42
> órdenes en Binance Demo, el slippage y la comisión quedaron dentro de lo que suponían los
> backtests.

**4:40 · Cierre**

> Datos, señal, riesgo, ejecución y monitoreo están automatizados, y cada cifra de este dashboard
> sale de un artefacto del repositorio: nada se copia a mano. PrometheusQuant no promete
> rentabilidad: promete no engañarse. Gracias.

**Dónde guardarlo:** como el de la feria, fuera de git; súbelo a la carpeta compartida del equipo.
