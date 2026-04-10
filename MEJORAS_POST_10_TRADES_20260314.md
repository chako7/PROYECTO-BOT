# Mejoras Post 10 Trades - 2026-03-14

Objetivo:
- Guardar ideas de mejora reales, alineadas con la arquitectura actual del bot.
- No romper lo que ya esta funcionando.
- Priorizar precision, estabilidad, disciplina y aprendizaje util.

Estado actual resumido:
- El bot ya es robusto en OCR, cambio de cuenta, memoria dual, MTF y persistencia.
- En esta sesion no se ve bloqueado por errores tecnicos.
- Lo que mas domina ahora es la disciplina de filtros y la paciencia operativa.

Regla de trabajo recomendada:
- No tocar nada grande antes de terminar la observacion de los 10 trades.
- Si aparece un bug real, corregirlo.
- Si no hay bug, mejorar por capas pequenas y medibles.

Estado de implementacion actual:
- Ya aplicado en codigo:
  - `timeframe truth states` base
  - `auditor de coherencia` base por trade
  - `calibrador de confianza` base con historial real
  - `detector de regimen` enriquecido
  - `payout OCR deep verify` para ambiguedades como `71` vs `77`
  - `rotacion por par` con default en `3 trades maximos`
  - `sensor fusion OCR` base pre-click + snapshot
  - `timeframe truth enforcement` base antes del click real
  - `S/R fino` con `third touch` expuesto al contexto experto
  - `EMA 21` como zona dinamica de rechazo dentro del contexto experto
  - `orquestador liviano de indicadores por regimen`
  - `S/R horizontal` multi-toque dentro del contexto experto
  - `Fib multi-swing` base dentro del contexto experto
  - `figuras chartistas robustas` base dentro del contexto experto
  - `memoria global` enriquecida con bandas horizontales, Fib y patrones
  - `sensor fusion OCR` profundizado con historial por campo, consenso y bloqueo por ambiguedad
  - `sensor fusion OCR` profundizado ademas con historial de snapshots, `overall_score` y bloqueo por inestabilidad reciente
  - `retry budgets` mas adaptativos por familia (`payout`, `pair`, `account`, `timeframe`, `balance`)
  - `ranking de pares` enriquecido con `opportunity_ema`, `trade_quality_ema` y frescura contextual
  - `memoria contextual por par` con compresion por firma/tiempo para no contaminarse con frames repetidos
  - `S/R` horizontal con `flip zone` y `zone_quality`
  - `Fib multi-swing` con ventanas `8/13/21`, confluencia, `timing_hint` y `time_zone_bars`
  - `Fib` ahora tambien aporta guia prudente de expiracion contextual antes del trade
  - `figuras chartistas` ampliadas con `triple top/bottom`, `rectangle`, `bull_flag`, `bear_flag`
  - `price action engine` base con `trend pullback`, `failed break`, `breakout acceptance` y `micro compression`
  - `EMA 21` mas integrada con continuidad de pullback y conflicto por failed break
  - `data quality tags` en el `ReplayBuffer` para trades reales, contrafactuales y experiencias `WAIT`, con ponderacion prudente en el sampler
  - `auto-correccion de explicaciones` con chequeo de coherencia entre decision, setup experto, OCR fusionado, paciencia, vision y cola de oportunidades
  - `gobernador de paciencia por sesion` ya detecta sesiones impulsivas o demasiado estrictas y puede sesgar confianza/expiracion sin forzar entradas
  - `cola de oportunidades` con TTL, estados, deduplicacion por prioridad, promocion fresca y reconfirmacion prudente
  - `meta-aprendizaje de thresholds` ya conectado de forma prudente a confianza, expiracion y familias de setup
  - `alineacion con la vision real` ya formalizada con `support_level`, `runtime_profile`, familias visibles y claims no soportados
  - `politica de vision por hardware` ya cerrada con perfiles por stage, `requested_stage`, `vision_stage` real y cap por hardware
  - `curriculum de madurez` `jardin -> escuela -> secundario -> universidad -> doctorado`
  - `modo jurado` para `demo/train`: la IA decide, los filtros enseñan y solo la seguridad operativa puede vetar
  - `gracia operativa` al `PRE_CLICK OCR fusion` cuando el historial inmediato demuestra estabilidad real
- Pendiente de aplicar por fases:
  - Ningun pendiente critico del roadmap original.
  - Lo que queda de aqui en adelante ya es refinamiento opcional o investigacion avanzada, no hueco estructural.

## Prioridad alta

### 1. Timeframe con estados de verdad
Idea:
- Separar claramente `unknown`, `assumed`, `verified_ocr`, `verified_ui`, `verified_click`.

Por que sirve:
- Evita que una suposicion interna parezca una lectura real.
- Hace mas confiable el bootstrap del timeframe.

Donde tocar:
- `core/core_engine.py`
- `core/ocr_learning_precise.py`

Implementacion ideal:
- No usar `entry_default` como si fuera deteccion real.
- Guardar `timeframe_state` y `timeframe_truth_level`.
- Permitir decisiones sensibles solo con estado verificado o con fallback explicitamente marcado.

### 2. Calibrador de confianza real
Idea:
- Medir si la confianza del modelo y del experto coincide con el resultado real por contexto.

Por que sirve:
- Hoy una confianza de `0.36` puede significar cosas distintas segun par, payout, cuenta o regimen.
- Esto permite que el bot se vuelva mas preciso sin volverlo mas rigido.

Donde tocar:
- `core/performance_tracker.py`
- `core/core_engine.py`

Implementacion ideal:
- Guardar tablas de calibracion por:
  - par
  - timeframe de entrada
  - payout bucket
  - account type
  - regime
- Ajustar thresholds de `EXPLORE_GUARD`, `HYBRID_GATE` y `expert filter` con datos reales.

### 3. Detector de regimen de mercado
Idea:
- Agregar una capa que clasifique el entorno en:
  - tendencia limpia
  - rango
  - compresion
  - expansion
  - posible manipulacion
  - ruptura con seguimiento

Por que sirve:
- El mismo setup no vale igual en todos los contextos.
- Ayuda a decidir cuando ser paciente y cuando dejar correr mas a la IA.

Donde tocar:
- `core/ocr_learning_precise.py`
- `core/expert_context.py`
- `core/core_engine.py`

Implementacion ideal:
- Construir un `regime_score` a partir de:
  - pendiente EMA
  - dispersion de velas
  - fuerza de desplazamiento
  - mechas extremas
  - compresion previa
  - distancia a zonas
- Usarlo como multiplicador de confianza, no como veto duro al inicio.

### 4. Sensor fusion de OCR
Estado:
- Aplicado y profundizado. Ya existe verdad observada por campo, historial, consenso, `overall_score` y vigilancia de inestabilidad reciente.

Idea:
- Crear una capa comun de "verdad observada" para payout, timeframe, cuenta, par, expiracion y monto.

Por que sirve:
- Hoy cada lectura ya es buena, pero sigue habiendo decisiones muy distribuidas.
- Una capa comun permite decir: "esto esta confirmado", "esto esta dudoso", "esto cambio hace 2 segundos".

Donde tocar:
- `core/ocr_learning_precise.py`
- `core/core_engine.py`

Implementacion ideal:
- Para cada variable guardar:
  - valor
  - fuente
  - confianza
  - timestamp
  - estabilidad
  - intentos
- Solo ejecutar cuando el conjunto minimo este en estado estable.

### 5. Soportes y resistencias con confirmacion fina y aprendizaje
Idea:
- Llevar la deteccion de S/R desde "nivel recordado por cruce" a "zonas estructurales confirmadas y aprendibles".

Por que sirve:
- Un nivel visual aislado no siempre es soporte o resistencia de verdad.
- Lo valioso es detectar:
  - zona
  - cantidad y calidad de toques
  - tipo de reaccion
  - si fue rechazo, ruptura falsa, ruptura valida o retest limpio

Donde tocar:
- `core/ocr_learning_precise.py`
- `core/expert_context.py`
- `core/setup_memory.py`
- `core/core_engine.py`

Implementacion ideal:
- Detectar zonas S/R por varias fuentes:
  - cruces EMA historicos
  - pivots repetidos
  - extremos de rango
  - sweeps de liquidez
  - FVG / imbalance cercanos
- Para cada zona guardar:
  - `zone_id`
  - timeframe origen
  - centro y ancho de zona
  - toques acumulados
  - ultimo rechazo
  - ultima ruptura
  - fuerza de reaccion
  - edad
  - par
- Confirmacion fina:
  - primer toque: observar
  - segundo toque: habilitar sesgo
  - toque con rechazo fuerte: boost
  - ruptura con cierre y seguimiento: invalidar zona anterior
  - retest limpio despues de ruptura: crear nueva tesis de continuidad
- Aprendizaje:
  - guardar en memoria global si cierto tipo de zona funciona mejor o peor
  - aprender por par, timeframe, payout bucket y regimen
  - no bloquear con pocas muestras
- Resultado esperado:
  - entradas mucho mas precisas en rebotes, retests y falsas rupturas
  - menos operaciones impulsivas en mitad del rango
  - mejor lectura de manipulacion y de continuidad real

### 6. Motor de Fibonacci multi-swing con aprendizaje contextual
Estado:
- Aplicado y profundizado. Ya existe `Fib multi-swing`, con capas `entry/context/macro`, confluencia estructural y una guia prudente de expiracion contextual antes del trade.

Idea:
- Implementar Fibonacci como capa de contexto estructural aprendible, no como disparador bruto.

Por que sirve:
- Ayuda a ubicar zonas probables de reaccion, continuidad y agotamiento.
- Puede mejorar precision de entradas, calidad de contexto y seleccion de expiracion.
- Le da a la red informacion geometrica adicional sobre profundidad del retroceso.

Regla importante:
- Nunca usarlo como "si toca 61.8 entonces entrar".
- Usarlo como una fuente mas de confluencia junto con:
  - regimen
  - S/R
  - sweep
  - rechazo
  - divergencia
  - displacement
  - FVG / imbalance

Calculo correcto:
- Impulso alcista `L -> H`:
  - `R(r) = H - r * (H - L)`
- Impulso bajista `H -> L`:
  - `R(r) = L + r * (H - L)`
- Extensiones de continuidad:
  - alcista desde retroceso `C`: `E(r) = C + r * (H - L)`
  - bajista desde rebote `C`: `E(r) = C - r * (H - L)`

Lectura practica:
- `23.6%`: retroceso superficial, compatible con impulso fuerte
- `38.2%`: retroceso sano de continuidad
- `50%`: zona intermedia, necesita confirmacion adicional
- `61.8%`: retroceso profundo, muy util si hay rechazo claro
- `78.6%`: nivel opcional avanzado, con peso menor al inicio

Uso por contexto:
- Alcista:
  - buscar soporte de continuidad en pullback
- Bajista:
  - buscar resistencia de continuidad en rebote
- Neutral / rango:
  - no usarlo como señal principal
  - usarlo solo si coincide con borde de rango, S/R, sweep, rechazo, divergencia o ruptura/retest

Lo mas importante:
- Elegir bien el swing
- No calcular Fib sobre cualquier mini movimiento
- Detectar swings por:
  - pivots
  - fractales
  - zigzag suave

Capas sugeridas:
- macro: `1h / 30m`
- contexto: `15m / 5m`
- entrada: `5m / 1m`

Donde tocar:
- `core/ocr_learning_precise.py`
- `core/expert_context.py`
- `core/setup_memory.py`
- `core/core_engine.py`

Implementacion ideal:
- Detectar anclas `swing_low / swing_high` por timeframe
- Calcular niveles:
  - `23.6`
  - `38.2`
  - `50`
  - `61.8`
  - `78.6`
  - extensiones de continuidad
- Calcular tambien calidad del swing:
  - fuerza del impulso
  - limpieza del recorrido
  - cantidad de velas
  - presencia de mechas extremas
  - alineacion con tendencia/regimen
- Medir distancia del precio actual a cada nivel
- Construir un `fib_confluence_score`
- Usar `Fibonacci Time Zones` solo como ventana suave de timing, no como reloj duro

Features recomendadas para la red:
- `fib_anchor_tf`
- `fib_impulse_dir`
- `fib_impulse_strength`
- `fib_span_px`
- `fib_level_active`
- `fib_dist_to_23`
- `fib_dist_to_38`
- `fib_dist_to_50`
- `fib_dist_to_61`
- `fib_dist_to_78`
- `fib_zone_width`
- `fib_confluence_score`
- `fib_reaction_type`
- `fib_extension_target`
- `fib_time_zone_bars`
- `fib_anchor_quality`

Expiracion sugerida:
- impulso fuerte + pullback `23.6 / 38.2` + continuacion:
  - expiracion corta / media
- pullback `50 / 61.8` con rechazo claro:
  - expiracion media
- rango neutral:
  - corta o `WAIT`
- nunca fijar expiracion solo por Fib; debe depender tambien del regimen y la confirmacion

Aprendizaje:
- guardar historial de zonas Fib que funcionaron o fallaron
- aprender por:
  - par
  - timeframe
  - payout bucket
  - regimen
  - tipo de reaccion
- usar memoria global con decay temporal
- no bloquear con pocas muestras

Resultado esperado:
- mejor precision en pullbacks y continuaciones
- menos entradas impulsivas en retrocesos mediocres
- mejor relacion entre contexto estructural y expiracion

### 7. Cola de oportunidades en vez de solo loop lineal
Estado:
- Aplicado y profundizado. Ya existe una cola fresca con TTL, score minimo, estados `watch/armed/ready_for_confirm/executable`, deduplicacion por prioridad, promocion prudente desde `WAIT` y reconfirmacion por alineacion/OCR antes de rescatar una oportunidad.

Idea:
- Que el bot no solo analice y decida en el momento, sino que "arme" oportunidades.

Por que sirve:
- Algunas entradas buenas se enfrien mientras pasa por MTF, payout, OCR y revalidaciones.
- Una cola de oportunidades permite detectar setups prometedores y dispararlos solo si confirman.

Donde tocar:
- `core/core_engine.py`
- `core/setup_memory.py`

Implementacion ideal:
- Estados tipo:
  - `SCANNING`
  - `ARMED`
  - `READY_FOR_CONFIRM`
  - `EXECUTABLE`
  - `CANCELLED`
- TTL corto para cada oportunidad.
- Reconfirmacion final justo antes del click.

## Prioridad media

### 8. Data quality tags para replay buffer
Estado:
- Aplicado y profundizado. Ya se guardan tags de calidad en experiencias reales, contrafactuales y `WAIT`, y el sampler ya puede ponderarlos de forma prudente sin romper el entrenamiento actual.

Idea:
- Etiquetar cada experiencia con calidad de datos y claridad del contexto.

Por que sirve:
- No toda experiencia de entrenamiento vale igual.
- Un trade con OCR dudoso o entorno inestable no deberia pesar igual que uno limpio.

Donde tocar:
- `core/core_engine.py`
- buffer / checkpoints donde ya se guarda replay

Implementacion ideal:
- Tags sugeridos:
  - `ocr_quality`
  - `context_stability`
  - `execution_alignment`
  - `payout_stability`
  - `regime_clarity`
- Luego usar esos tags para samplear mejor el replay.

### 9. Memoria historica mas contextual
Estado:
- Aplicado y enriquecido. La memoria ya incorpora mas contexto estructural, calidad/timing del trade, oportunidad por par, frescura y componentes de S/R, Fib y patrones.

Idea:
- Hacer que la memoria global no recuerde solo setup + par, sino tambien regimen.

Por que sirve:
- Un patron puede ser bueno en tendencia y malo en rango.
- Esto reduce falsos recuerdos utiles solo a medias.

Donde tocar:
- `core/setup_memory.py`

Implementacion ideal:
- Ampliar keys con:
  - `regime`
  - `payout_bucket`
  - `session_volatility_bucket`
  - `entry_truth_level`
  - `fib_context`
  - `sr_context`
- Seguir usando decay temporal.

### 10. Retry budgets adaptativos por familia
Estado:
- Aplicado y profundizado. Ya existen presupuestos adaptativos por familia y por estabilidad reciente para `payout`, `pair`, `account`, `timeframe` y `balance`.

Idea:
- No usar el mismo estilo de reintentos para todas las lecturas.

Por que sirve:
- Cuenta, payout, par, timeframe y outcome no necesitan la misma paciencia.
- Reduce latencia cuando la lectura ya es confiable.

Donde tocar:
- `core/ocr_learning_precise.py`
- `core/core_engine.py`

Implementacion ideal:
- Presupuestos distintos por:
  - `critical_ui`
  - `pre_trade`
  - `post_trade`
  - `startup`
- Reintentos basados en estabilidad y no solo en contador.

### 11. Gobernador de paciencia por sesion
Estado:
- Aplicado y profundizado. Ya detecta sesion impulsiva o demasiado estricta, puede bloquear trades debiles, relajar prudencialmente confianza/expiracion y seguir actuando sin forzar entradas.

Idea:
- Medir si la sesion esta demasiado estricta o demasiado impulsiva.

Por que sirve:
- Si el bot pasa horas en `WAIT`, puede haber thresholds demasiado duros para el contexto actual.
- Si opera demasiado, puede estar relajando demasiado los filtros.

Donde tocar:
- `core/performance_tracker.py`
- `core/core_engine.py`

Implementacion ideal:
- KPIs por sesion:
  - tiempo entre oportunidades
  - porcentaje de WAIT por motivo
  - señales armadas que se cayeron
  - entradas abortadas por payout
- Ajustes pequenos y temporales, nunca permanentes en caliente.

### 12. Auditor de coherencia decision -> ejecucion -> resultado
Idea:
- Guardar una trazabilidad compacta de cada trade desde la tesis hasta el outcome.

Por que sirve:
- Permite saber si perdio por mala lectura, mal timing, mal payout, mal setup o mala ejecucion.
- Es oro puro para mejorar sin adivinar.

Donde tocar:
- `core/core_engine.py`
- `core/performance_tracker.py`

Implementacion ideal:
- Guardar por trade:
  - tesis inicial
  - factores a favor
  - factores en contra
  - payout antes y despues
  - timeframe real final
  - tiempo desde decision hasta click
  - motivo de cancelacion si no opero

## Prioridad baja pero muy potente

### 13. Meta-aprendizaje de thresholds
Estado:
- Aplicado y profundizado en modo seguro. Ya genera sugerencias por contexto con evidencia minima, persistencia historica, familias de setup y sesgo suave sobre confianza/expiracion, sin auto-reescribir thresholds duros.

Idea:
- Que el bot aprenda lentamente que thresholds le sirven mejor segun contexto.

Por que sirve:
- En vez de tener umbrales totalmente fijos, se puede volver mas fino con experiencia.

Riesgo:
- Si se hace agresivo, puede sobreajustarse.

Forma segura:
- Ajustar poco y solo dentro de bandas estrechas.
- Aplicar solo despues de suficiente muestra.

### 14. Ranking de pares por oportunidad futura
Estado:
- Aplicado y enriquecido. El ranking ya considera oportunidad esperada, calidad/timing historico, payout reciente, frescura y contexto estructural por par.

Idea:
- No solo rotar por payout o cooldown, sino por "probabilidad de contexto operable".

Por que sirve:
- Hace mas eficiente el tiempo del bot.
- Reduce el costo de analizar pares pobres.

Donde tocar:
- `core/setup_memory.py`
- `core/core_engine.py`

Implementacion ideal:
- Score por par usando:
  - payout reciente
  - estabilidad OCR
  - claridad estructural
  - historial por regimen
  - historial Fib / S-R
  - frecuencia de falsas alarmas

### 15. Auto-correccion de explicaciones
Estado:
- Aplicado y profundizado. La explicacion ya se reconcilia con la decision final, el setup experto, el OCR fusionado, el hibrido, el estado de paciencia, la alineacion visual y los eventos de la cola de oportunidades.

Idea:
- Detectar cuando la explicacion textual no coincide del todo con la decision final.

Por que sirve:
- Ya hay casos donde la tesis textual dice una cosa y el ensamblado final se enfria o cambia.
- Tener explicaciones limpias ayuda mucho a depurar.

Donde tocar:
- `core/core_engine.py`

## Lo que NO haria por ahora

No haria todavia:
- Un rewrite completo del motor.
- Cambiar toda la estrategia de entrada.
- Quitar filtros expertos.
- Forzar mas operaciones solo para llegar rapido a 10 trades.
- Meter demasiada complejidad nueva sin medir impacto.

## Mi lectura honesta

El bot ya esta en un punto donde no necesita una reconstruccion total.
Lo que sigue ya no es "hacerlo funcionar", sino:
- hacerlo mas interpretable
- mas calibrado
- mas consciente del contexto
- mas fino al usar memoria y confianza

## Orden recomendado despues de los 10 trades

1. Corregir `timeframe truth states`.
2. Implementar `auditor de coherencia`.
3. Implementar `regime detector`.
4. Implementar `sensor fusion de OCR`.
5. Implementar `calibrador de confianza`.
6. Implementar `S/R con confirmacion fina y aprendizaje`.
7. Implementar `motor Fib multi-swing`.
8. Conectar `memoria historica de zonas Fib + S/R`.
9. Implementar `orquestador de indicadores por regimen`.
10. Implementar `motor de figuras chartistas avanzadas`.
11. Implementar `motor de accion del precio en tiempo real`.

Si estas 11 capas salen bien, el bot puede subir bastante de nivel sin perder originalidad.

## Capas adicionales alineadas con la vision del bot

### 16. Motor de figuras chartistas avanzadas
Estado:
- Aplicado y profundizado. Ya hay deteccion usable de `double/triple top-bottom`, `triangles`, `rectangle`, `bull/bear flag`, `fake breakout`, `head and shoulders`, `wedges` e `inside/outside bars`, conectada al contexto experto y a memoria.

Idea:
- Enseñar al bot a detectar patrones chartistas clasicos y avanzados que realmente sean visibles con su pipeline actual.

Patrones mas valiosos para esta arquitectura:
- reversales:
  - `head and shoulders`
  - `double top / double bottom`
  - `triple top / triple bottom`
  - `rising wedge / falling wedge`
  - `bump and run reversal`
- continuacion:
  - `flag`
  - `pennant`
  - `symmetrical triangle`
  - `ascending / descending triangle`
  - `rectangle`
  - `cup with handle`
- price action corto:
  - `engulfing`
  - `hammer / inverted hammer`
  - `morning star / evening star`
  - `inside bar / outside bar`
  - `fake breakout / failed break`

Como implementarlo:
- usar swings detectados por pivots / fractales / zigzag suave
- medir:
  - simetria
  - pendiente
  - profundidad
  - anchura
  - neckline / borde de ruptura
  - tiempo de formacion
  - fuerza de breakout
- no depender solo de la forma visual; exigir confirmacion contextual

Features sugeridas:
- `pattern_family`
- `pattern_type`
- `pattern_dir`
- `pattern_quality`
- `pattern_breakout_state`
- `pattern_neckline_dist`
- `pattern_target_dist`
- `pattern_age_bars`
- `pattern_confirmed`

Regla importante:
- primero priorizar patrones clasicos y robustos
- dejar patrones armonicos ultra-finoss para una fase posterior

### 17. Orquestador de indicadores por regimen
Estado:
- Aplicado y profundizado. Ya existe una politica contextual por regimen que redistribuye el peso de indicadores, incorpora patrones/Fib/impulso y evita mezclar senales redundantes cuando el contexto no las justifica.

Idea:
- Que el bot no use todos los indicadores con el mismo peso todo el tiempo.

Por que sirve:
- Hay indicadores que funcionan mejor en tendencia y otros que se degradan en rango.
- Evita ruido y reduce conflictos inutiles.

Regla de uso recomendada:
- mercado en tendencia:
  - priorizar `EMA`, `MACD`, `DMI / ADX`, `Keltner`
- mercado en rango:
  - priorizar `RSI`, `Bollinger`, `pivot / S-R`, `candlestick reversals`
- compresion / breakout:
  - priorizar `Bollinger Band Width`, `ATR`, `flags`, `triangles`, `breakout confirmation`
- reversales en zona:
  - priorizar `S/R`, `Fib`, `sweep`, `rechazo`, `divergencia RSI`, `patron vela`

Como implementarlo:
- construir un `indicator_policy` por regimen
- cada indicador entrega:
  - `signal`
  - `confidence`
  - `regime_fit`
  - `stability`
- el core fusiona solo los indicadores apropiados al contexto

Regla anti-ruido:
- no sumar indicadores duplicados que midan casi lo mismo
- combinar familias distintas:
  - tendencia
  - momentum
  - volatilidad
  - estructura

### 18. Motor de accion del precio en tiempo real
Estado:
- Aplicado y profundizado. Ya lee presion/respuesta, `trend pullback`, `failed break`, `breakout acceptance`, `micro compression`, rechazo de mechas, impulso, aceleracion/desaceleracion y escenarios tipo LMTA para afinar timing.

Idea:
- Llevar la lectura de price action a un nivel mas micro y en vivo.

Por que sirve:
- Permite detectar si la entrada realmente esta siendo aceptada o rechazada por el mercado.
- Es ideal para afinar timing de entradas y expiraciones.

Que deberia leer:
- velocidad de desplazamiento
- secuencia de cuerpos y mechas
- cambio de pendiente de EMAs
- perdida o recuperacion de nivel
- breakout con seguimiento vs breakout fallido
- compresion antes del impulso
- aceleracion / desaceleracion
- rechazo repetido en la misma zona

Features sugeridas:
- `price_action_mode`
- `impulse_strength`
- `pullback_quality`
- `breakout_followthrough`
- `wick_rejection_score`
- `failed_break_score`
- `compression_score`
- `micro_structure_dir`

Regla importante:
- usar esta capa para timing y confirmacion fina
- no para reemplazar la lectura estructural macro

### 19. Alineacion con la vision real del bot
Estado:
- Aplicado y profundizado. Ya existe una capa de alineacion visual que mide primitives visibles, coherencia con la tesis, precision runtime, familias soportadas/no soportadas y puede enfriar entradas debiles cuando la vision real no acompana.

Observaciones de las imagenes de depuracion:
- el bot ve muy bien:
  - velas
  - EMAs
  - MACD
  - RSI
  - estructura general del chart
- por lo tanto, las mejoras mas alineadas con su vision real son:
  - patrones clasicos
  - S/R
  - Fib
  - swing structure
  - compresion / expansion
  - breakouts y retests
  - divergencias

Lo que conviene dejar para mas adelante:
- patrones demasiado geometricos y fragiles
- armonicos ultra-exactos que dependan de ratios perfectos sobre una imagen ruidosa
- cualquier tecnica que exija una precision visual mas fina de la que el ROI actual ofrece

Regla de diseno:
- cada mejora nueva debe respetar lo que la vision del bot ya segmenta bien
- si una idea no es estable visualmente, primero hay que mejorar la vision, no forzar la estrategia

### 20. Estrategia de evolucion de vision 480 / 720 / 1080
Estado:
- Aplicado y profundizado en modo seguro. El proyecto ya decide politicamente `480` en CPU, usa perfiles de runtime por stage, habilita rama reciente liviana y prepara el salto a `720` solo cuando haya entorno CUDA, sin forzar `1080` ni cambiar el shape actual del modelo.

Idea:
- Mejorar la vision de la red con criterio tecnico y segun el hardware disponible.

Conclusion principal:
- subir a `720` o `1080` no es automaticamente mejor
- si no se enriquecen los features de velas, mas resolucion sola no garantiza mejor lectura de apertura/cierre

Estado actual del proyecto:
- en CPU el bot usa `480 x 480`
- en CUDA el bot ya esta preparado para subir a `720 x 720`
- la secuencia simbolica actual sigue siendo relativamente pobre para velas: `shape = (T, 5)`

Lectura correcta:
- para aprender mejor velas, el mayor salto no es solo aumentar resolucion
- el mayor salto es pasar de secuencia pobre a secuencia rica

Con el hardware actual:
- `Intel i5-4690K`
- `8 GB RAM`
- `HDD`
- `AMD R7 200` sin CUDA util para PyTorch

Recomendacion:
- no subir ahora a `1080`
- no recomendaria tampoco `720` full para inferencia/training estable en esta PC
- mantener `480` como vision full chart
- agregar una segunda rama ligera de velas / microestructura en crop dedicado

Camino ideal ahora:
- full chart:
  - mantener `480`
- crop de velas:
  - agregar rama secundaria `256 / 320 / 384`
- enriquecer secuencia con features reales de geometria de velas

Features de velas que conviene agregar:
- `body_ratio`
- `upper_wick_ratio`
- `lower_wick_ratio`
- `body_center_norm`
- `range_norm`
- `open_close_proxy`
- `ema_gap_norm`
- `ema_slope`
- `sr_dist_norm`
- `fib_dist_norm`

Regla importante:
- con vision pura el bot aprende sobre geometria de apertura/cierre
- no sobre precio numerico exacto
- si algun dia quieres precio OHLC numerico exacto, ahi ya conviene API o mapeo precio-pixel mucho mas serio

Plan recomendado:
- ahora:
  - `480 full + mejores features secuenciales`
- despues con NVIDIA CUDA:
  - probar `720` full
  - medir latencia, RAM/VRAM y calidad real
- mucho mas adelante:
  - evaluar `1080` solo si hay ganancia medible y hardware fuerte

### 21. Politica de rotacion adaptativa por par
Idea:
- Permitir hasta `3 operaciones por par`, pero sin obligar al bot a completar las 3 si el par deja de ser valido.

Regla operativa:
- objetivo normal:
  - `max_trades_per_pair = 3`
- salida anticipada obligatoria:
  - si el `payout` baja del minimo operativo
  - si el par aparece como cerrado / no disponible
  - si falla la validacion de chart / disponibilidad
  - si el contexto se degrada de forma fuerte antes del siguiente trade

Principio correcto:
- el limite de `3 trades` es un maximo, no una obligacion
- si el par sigue sano, puede hacer 3
- si el par se deteriora, debe rotar aunque haya hecho 0, 1 o 2

Por que sirve:
- permite exprimir pares buenos sin rotar demasiado rapido
- evita quedarse atado a un par que ya perdio calidad
- hace la rotacion mas inteligente y menos mecanica

Donde tocar:
- `core/core_engine.py`
- `core/setup_memory.py`
- configuracion de trading / rotacion

Implementacion ideal:
- contador por par:
  - `pair_trade_count_session`
- razones de corte:
  - `low_payout`
  - `pair_closed`
  - `chart_unavailable`
  - `structural_degradation`
  - `max_trades_reached`
- logs claros:
  - si rota por limite
  - si rota por deterioro

Regla recomendada:
- si el par baja de calidad, la salud del par manda mas que el contador

### 22. Tercer toque, zonas de decision y soporte/resistencia flip
Estado:
- Aplicado y profundizado. El contexto ya expone `third touch`, `flip zone`, `touch_phase`, `zone_quality`, aceptacion/rechazo y decision contextual entre reversal, breakout, fake break o `WAIT`.

Idea:
- Enseñar al bot a reconocer cuando una zona llega a `tercer toque` y deja de ser solo S/R simple para convertirse en punto de decision.

Por que sirve:
- Muchas veces el tercer toque no significa automaticamente reversal.
- Puede significar:
  - rechazo valido
  - breakout inminente
  - falsa ruptura con barrida de liquidez
  - flip de soporte a resistencia o de resistencia a soporte

Lo que el bot debe aprender:
- contar toques reales por zona
- medir si los toques son limpios o desordenados
- detectar compresion hacia la zona
- detectar perdida de impulso antes del tercer toque
- detectar si hay rechazo inmediato o aceptacion del precio dentro de la zona
- distinguir entre:
  - `third_touch_reversal`
  - `third_touch_breakout`
  - `third_touch_fake_break`
  - `sr_flip_retest`

Reglas practicas:
- tercer toque contra tendencia fuerte:
  - no entrar en contra por reflejo
  - esperar rechazo real o falsa ruptura confirmada
- tercer toque con compresion y velas cada vez mas chicas:
  - mayor probabilidad de breakout
  - conviene esperar ruptura o retest posterior
- tercer toque con mecha larga, rechazo y agotamiento:
  - mejor candidato para reversal
- tercer toque en zona con divergencia + S/R + Fib:
  - confluencia alta
- tercer toque sin confirmacion:
  - `WAIT`

Decision que debe aprender:
- si conviene:
  - esperar retroceso y ejecutar con confirmacion
  - ir en contra del movimiento por rechazo de zona
  - seguir el breakout despues de aceptacion
  - no operar

Features sugeridas:
- `zone_touch_count`
- `zone_touch_quality`
- `zone_compression_score`
- `zone_rejection_score`
- `zone_acceptance_score`
- `zone_break_pressure`
- `zone_flip_state`
- `zone_decision_type`
- `third_touch_context`

Donde tocar:
- `core/ocr_learning_precise.py`
- `core/expert_context.py`
- `core/setup_memory.py`
- `core/core_engine.py`

Resultado esperado:
- menos entradas impulsivas por “tocar nivel”
- mejor lectura de breakout vs reversal
- mejor timing en retests y falsas rupturas

### 23. EMA 21 como soporte/resistencia dinamica y zona de rechazo
Estado:
- Aplicado y profundizado. La `EMA 21` ya pesa como zona dinamica de pullback/rechazo, continuidad, conflicto por ruptura y lectura de respeto vs aceptacion.

Idea:
- Enseñar al bot a detectar cuando el precio respeta o rechaza repetidamente la `EMA 21` como nivel dinamico.

Por que sirve:
- En muchas capturas la `EMA 21` actua como resistencia dinamica en bajadas o soporte dinamico en subidas.
- El bot hoy entiende el `cruce EMA 7/21`, pero no explota del todo el patron de:
  - acercamiento a EMA 21
  - toque
  - rechazo
  - continuation o fallo

Lo que debe aprender:
- si la `EMA 21` esta siendo respetada
- si el precio llega extendido o llega con retroceso sano
- si el toque a EMA 21 es:
  - rechazo limpio
  - aceptacion parcial
  - ruptura real
  - falsa ruptura
- si el movimiento esta:
  - siguiendo tendencia
  - agotandose
  - entrando en compresion

Reglas practicas:
- tendencia bajista + pullback a EMA 21 + rechazo:
  - buena zona para continuation `PUT`
- tendencia alcista + pullback a EMA 21 + rechazo:
  - buena zona para continuation `CALL`
- toque a EMA 21 sin rechazo claro:
  - `WAIT`
- ruptura de EMA 21 con cierre y seguimiento:
  - no tomar continuation vieja; reevaluar cambio de contexto
- EMA 21 + S/R horizontal + Fib + divergencia:
  - confluencia fuerte

Features sugeridas:
- `ema21_dist_px`
- `ema21_dist_norm`
- `ema21_rejection_score`
- `ema21_acceptance_score`
- `ema21_touch_count`
- `ema21_slope`
- `ema21_context_role`
- `ema21_flip_state`

Donde tocar:
- `core/ocr_learning_precise.py`
- `core/expert_context.py`
- `core/setup_memory.py`
- `core/core_engine.py`

Estado actual del proyecto:
- ya lee `ema7_y` y `ema21_y`
- ya detecta `ema_signal`
- ya usa parte del contexto de cruces y retests
- falta la capa de `EMA 21 rejection / respect learning`

Resultado esperado:
- mejor lectura de continuaciones limpias
- menos entradas en contra de una EMA 21 dominante
- mejor timing para esperar retroceso antes de ejecutar

### 24. Clasificador de calidad del trade y ajuste inteligente de expiracion
Idea:
- Enseñar al bot a clasificar cada operacion cerrada en tres grupos:
  - `good_entry_good_timing`
  - `good_entry_bad_timing`
  - `bad_entry`
- Usar esa clasificacion para que aprenda a corregir por si solo la expiracion segun contexto, no solo segun resultado `WIN/LOSS`.

Por que sirve:
- No toda perdida significa mala lectura.
- A veces la direccion fue correcta, pero la expiracion fue corta, larga o mal alineada con el ritmo del precio.
- Si el bot aprende esa diferencia, puede ajustar el tiempo sin romper una idea estructural que era buena.

Lo que debe aprender:
- si la tesis de entrada tenia sentido estructural
- si el punto de entrada fue bueno o tardio
- si el precio desarrollo la idea despues del vencimiento
- si la expiracion fue:
  - demasiado corta
  - adecuada
  - demasiado larga
- si la operacion se perdio por:
  - timing
  - ruido
  - falta de confirmacion
  - lectura estructural equivocada

Clasificacion objetivo:
- `good_entry_good_timing`
  - idea correcta, entrada correcta, expiracion correcta
- `good_entry_bad_timing`
  - idea correcta, pero expiracion suboptima o entrada apenas adelantada/atrasada
- `bad_entry`
  - contexto o tesis mal leidos, o trade tomado en mala zona

Reglas practicas:
- si el precio desarrolla la tesis poco despues del vencimiento:
  - marcar como `good_entry_bad_timing`
- si la tesis falla rapido y el contexto contradice desde el inicio:
  - marcar como `bad_entry`
- si la tesis avanza limpia dentro de la ventana esperada:
  - marcar como `good_entry_good_timing`
- si hay continuacion clara pero demasiado lenta:
  - probar expiracion mas amplia para setups similares futuros
- si hay reaccion instantanea y luego agotamiento:
  - favorecer expiracion mas corta en setups similares

Features sugeridas:
- `entry_quality_score`
- `timing_quality_score`
- `post_expiry_followthrough_score`
- `thesis_validity_score`
- `price_progress_at_25_50_75_100`
- `time_to_first_favorable_move`
- `time_to_thesis_confirmation`
- `expired_then_worked`
- `expired_then_failed_hard`
- `setup_speed_profile`
- `expiry_fit_score`

Aprendizaje esperado:
- el bot debe empezar a detectar que ciertos setups:
  - necesitan expiracion corta
  - necesitan expiracion media
  - necesitan mas paciencia
  - no deben operarse aunque la direccion aparente sea buena
- esto debe alimentarse en:
  - `setup_memory`
  - memoria historica global
  - ranking de setups por regimen, par y timeframe

Donde tocar:
- `core/core_engine.py`
- `core/setup_memory.py`
- `core/performance_tracker.py`
- `core/ocr_learning_precise.py`

Resultado esperado:
- mejor separacion entre mala entrada y mala expiracion
- aprendizaje mas profundo sobre el ritmo real del precio
- ajuste progresivo y automatico de expiraciones
- menos perdidas por quedar bien direccionado pero mal temporizado

### 25. Capa de contexto estilo LMTA: presion, respuesta y escenarios
Idea:
- Convertir lectura tipo `price action discrecional` en metricas objetivas para el bot.
- No copiar frases humanas, sino traducir ese estilo a senales aprendibles.

Por que sirve:
- Muchas veces el valor no esta en la figura, sino en:
  - quien insiste mas
  - quien responde mas rapido
  - si un nivel es rechazado, aceptado o barrido
  - si el mercado esta pidiendo continuidad, retroceso, reversal o `WAIT`

Lo que debe aprender:
- `buyer_insistence_score`
- `seller_insistence_score`
- `response_latency_bars`
- `opposing_response_strength`
- `level_reaction_quality`
- `scenario_continuation_score`
- `scenario_reversal_score`
- `scenario_breakout_score`
- `pressure_bias`

Reglas practicas:
- impulso fuerte + respuesta contraria debil:
  - continuidad favorecida
- impulso fuerte + respuesta contraria inmediata y limpia:
  - cuidado con reversal o agotamiento
- toque de nivel + rechazo sin seguimiento:
  - no alcanza; esperar confirmacion
- toque de nivel + rechazo + falta de respuesta del lado opuesto:
  - mejor confluencia
- si el patron dice una cosa pero la presion real dice otra:
  - debe pesar mas la presion real

Donde tocar:
- `core/expert_context.py`
- `core/setup_memory.py`
- `core/core_engine.py`

Resultado esperado:
- mejor lectura de intencion real del precio
- menos entradas por patron aislado
- mas precision en timing, continuacion y reversales

### 26. Mejora critica de OCR de payout: evitar 77% -> 71%
Problema observado:
- En logs reales el bot leyo `71%` con consenso total:
  - `OCR crudo: ['71%', '71%', '71%']`
- Pero visualmente el payout real era `77%`.
- Esto es peligroso porque el bot puede:
  - rotar un par valido por creer que el payout es bajo
  - abortar una buena operacion
  - contaminar memoria historica de payouts por par

Hipotesis tecnica:
- No fue un error aleatorio simple, sino un error consistente de OCR.
- El segundo `7` pudo degradarse visualmente y parecer `1` por:
  - recorte muy justo de `payout_region`
  - binarizacion que adelgaza o corta el segundo digito
  - confusion tipica `7 <-> 1`
  - consenso de varias lecturas sobre el mismo frame mal procesado

Lo correcto:
- El bot no debe inventar el payout.
- Pero si una lectura es sospechosa, debe activar una verificacion mas profunda antes de aceptar el valor.

Mejora propuesta:
- agregar un `payout ambiguity resolver`
- detectar casos donde el payout:
  - cae cerca del umbral minimo
  - repite exactamente el mismo valor pero con baja calidad estructural
  - presenta patrones ambiguos como `71`, `91`, `17`, `19`, `79`, `77`
- en esos casos:
  - hacer captura estable extra
  - resegmentar digito por digito
  - aplicar heuristica morfologica especializada para `7` vs `1`
  - comparar OCR directo vs recovery de BW separado
  - aceptar el valor solo si la evidencia estructural mejora realmente

Reglas practicas:
- si el payout queda por debajo del minimo por poco margen y la forma es ambigua:
  - no rotar de inmediato
  - lanzar `deep_verify_payout()`
- si OCR directo y recovery discrepan pero el recovery tiene mejor forma y mismo contexto:
  - priorizar recovery
- si las lecturas vienen del mismo frame congelado:
  - no asumir que `3/3 iguales` significa verdad
  - exigir diversidad de preprocess o captura estable adicional
- si el nuevo payout revalidado cambia fuerte:
  - loggear `payout_corrected_after_deep_verify`
- si sigue ambiguo:
  - mejor devolver `None` y reintentar que aceptar un payout falso

Features / metricas sugeridas:
- `payout_read_quality`
- `payout_digit_ambiguity_score`
- `payout_structural_confidence`
- `payout_deep_verify_triggered`
- `payout_deep_verify_corrected`
- `payout_recovery_source`
- `payout_same_frame_consensus`
- `payout_variant_diversity_score`

Donde tocar:
- `core/ocr_learning_precise.py`
- `core/core_engine.py`
- `core/settings.py`

Resultado esperado:
- menos falsos `payout bajo`
- menos rotacion innecesaria de pares
- mejor precision alrededor de umbrales criticos
- memoria historica de payout mas limpia
- menos casos donde `77%` termine leido como `71%`

### 27. Curriculum de madurez: jardin -> escuela -> secundario -> universidad -> doctorado
Estado:
- Aplicado. Ya existe como sistema formal de stages dentro del bot, conectado a disciplina, jurado estrategico, explicaciones, auditoria y feedback post-trade.

Idea:
- Hacer que la IA no nazca con todos los filtros duros activados.
- Dejar que primero acumule experiencia y despues gane disciplina de forma progresiva.
- Convertir la paciencia y la conservacion en una habilidad aprendida por etapas, no en una imposicion rigida desde el inicio.

Filosofia:
- `jardin`:
  - explora mas
  - opera mas
  - se equivoca mas
  - junta experiencia real sin tantos bloqueos
- `escuela`:
  - aparecen filtros suaves
  - empieza a exigirse contexto minimo y algo de coherencia
- `secundario`:
  - entran filtros intermedios de paciencia
  - ya no alcanza con una senal aislada; necesita mejor timing y mas orden
- `universidad`:
  - filtros duros de disciplina, coherencia y calidad estructural
  - menos entradas, pero mejor justificadas
- `doctorado`:
  - ultra selectiva
  - conservadora
  - paciente
  - memoria historica fuerte y ejecucion muy pulida

Por que sirve:
- Si el bot empieza demasiado protegido, nunca acumula los miles de experiencias que necesita para madurar.
- Si el bot se queda demasiado libre para siempre, nunca desarrolla disciplina real.
- El curriculum permite primero `crecer`, despues `entender`, despues `filtrar`, y al final `dominar`.

Lo correcto:
- No quitar filtros operativos de seguridad:
  - `cuenta`
  - `payout`
  - `timeframe`
  - `OCR/UI`
  - `pre_click`
- Lo que debe escalar por etapas son los filtros de criterio:
  - `hard_wait`
  - paciencia por sesion
  - peso de experto vs modelo
  - exigencia de confluencia
  - severidad del ranking de pares
  - libertad de exploracion
  - tolerancia a entradas de calidad media

Metricas de madurez sugeridas:
- `lifetime_trades`
- `closed_trades`
- `recent_trade_quality_ema`
- `timing_quality_ema`
- `discipline_score`
- `patience_score`
- `coherence_score`
- `risk_control_score`
- `stage_progress`

Stages sugeridos:
- `stage_0_jardin`
  - prioridad: recolectar experiencia
  - filtros suaves
  - mas libertad en demo/training
- `stage_1_escuela`
  - prioridad: empezar a pedir coherencia minima
  - mas peso a contexto y quality
- `stage_2_secundario`
  - prioridad: timing y paciencia
  - bloqueos intermedios a setups torpes
- `stage_3_universidad`
  - prioridad: disciplina y consistencia
  - filtros mas duros y menor tolerancia a conflicto interno
- `stage_4_doctorado`
  - prioridad: precision profesional
  - conservacion, paciencia y memoria historica fuerte

Reglas practicas:
- al principio:
  - permitir mas trades validos aunque no sean premium
  - no castigar tanto contradicciones leves
- a mitad de madurez:
  - empezar a bloquear setups impulsivos y expiraciones flojas
- en etapas altas:
  - exigir alineacion fuerte entre modelo, experto, memoria y OCR fusion
  - dar mas valor a paciencia y calidad que a frecuencia

Donde tocar:
- `core/core_engine.py`
- `core/risk_management.py`
- `core/settings.py`
- `core/performance_tracker.py`
- `core/setup_memory.py`

Resultado esperado:
- mas velocidad de aprendizaje en etapas tempranas
- mas trades y mas experiencia util al principio
- paciencia real aprendida con el tiempo
- transicion natural desde exploracion torpe hacia disciplina profesional
- una IA que no solo gane experiencia, sino que madure como trader
