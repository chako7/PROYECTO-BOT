# COMO USAR EL BOT CORRECTAMENTE

Este documento explica **cómo entrenar, evaluar y operar** el bot de forma “sana” (sin mezclar entrenamiento con evaluación), y cómo funcionan los archivos de pesos y la memoria (replay buffer).

> Importante: en este proyecto **--train** y **--real** controlan el **modo del modelo** (si aprende o no).  
> En cambio **--demo** y **--live** controlan la **cuenta de la plataforma** (UI de Quotex) donde opera.

---

## 1) Qué se corrigió / qué hace ahora el bot

### ✅ (A) “Eval pura”: `--real` nunca entrena
Cuando ejecutás:

- `python main.py --real --demo`
- `python main.py --real --live`

El bot opera/evalúa con los pesos **congelados**:
- **NO** hace `optimizer.step()`
- **NO** actualiza la target network
- **NO** guarda pesos al cerrar (para no sobrescribir un modelo bueno)

Esto evita:
- evaluación contaminada (aprende mientras “lo medís”)
- riesgo fuerte en cuenta real (aprendizaje con OCR ruidoso)

### ✅ (B) Warm-up real: empieza a entrenar a partir de `--warmup` (default 128)
En `--train`, el bot **no entrena** hasta tener suficientes transiciones (experiencias) en replay buffer:

- `warmup_target = max(--warmup, batch_size)`
- `batch_size` (minibatch) por defecto es 32

Por defecto:
- `--warmup = 128`  
Entonces **no entrena antes de 128 trades cerrados** (aprox 128 transiciones).

### ✅ (C) Replay buffer persistente (memoria de experiencias)
En `--train`, el bot ahora:
- **carga** el replay buffer desde disco si existe
- **guarda** el replay buffer periódicamente y al cerrar

Esto evita el “warm-up infinito” cuando el bot se reinicia por problemas de OCR/UI.

### ✅ (D) Snapshot “release” automático siempre con el mismo nombre
En `--train`, el bot guarda un snapshot (release) en:

- `core/modelo_pesos_final.pth`  ✅ (siempre el mismo nombre)

Se actualiza:
- cada `--release-every` trades (default 500)
- y también al cerrar el bot

Ese archivo es el que se usa en `--real`.

---

## 2) Archivos importantes y para qué sirven

### 2.1 Pesos del modelo (conocimiento “generalizado”)
- **`checkpoints/default.pth`**  
  Checkpoint de entrenamiento. Se usa para **reanudar** entrenamiento.

- **`core/modelo_pesos_final.pth`**  
  Snapshot “release” (versión congelada). Se usa para **evaluar/operar** en `--real`.

📌 Idea simple:
- `default.pth` = “work in progress”
- `modelo_pesos_final.pth` = “versión publicada para evaluar/operar”

### 2.2 Replay buffer (memoria de experiencias concretas)
- **`checkpoints/replay_buffer.pkl`**  
  Memoria de experiencias (transiciones) que el DQN reutiliza para entrenar.

**Esto NO son pesos.**  
Es un “historial de situaciones” para entrenar mejor y más estable.

### 2.3 Progreso de trades (contador persistente)
- **`checkpoints/training_progress.json`**  
  Guarda `total_trades_lifetime` para que el bot sepa cuántos trades lleva en total.

---

## 3) Entender los números 32 / 128 / 500 / 1000

### 32 (batch_size)
Es el tamaño del minibatch para un paso de entrenamiento.
- Con menos de 32 experiencias, **no se puede** entrenar (no hay batch suficiente).

### 128 (warm-up recomendado)
Es una “fase de calentamiento”:
- Junta diversidad de ejemplos antes de empezar a ajustar pesos.
- Evita aprender de forma inestable con 10–30 trades (muy poco representativo).

En este proyecto ahora:
- **por defecto** el entrenamiento arranca cuando `replay_buffer >= 128`.

### 500 (release-every)
Cada 500 trades (lifetime) se actualiza:
- `core/modelo_pesos_final.pth`

Esto te sirve para:
- evaluar por bloques
- tener “versiones” sin cambiar nombres (siempre es el mismo archivo, pero actualizado)

### 1000 (bloques de evaluación / estabilidad)
No es una regla fija del código, es una guía práctica:
- en trading, medir performance en bloques muy chicos (30–50 trades) es ruido.
- 500–1000 trades suelen dar señales más estables (según estrategia/payout).

---

## 4) Modos de ejecución disponibles (y para qué sirven)

### 4.1 Entrenamiento en demo (aprende y guarda progreso)
✅ Recomendado para entrenar:

```bash
python main.py --train --demo
```

Qué hace:
- Opera en DEMO (UI)
- Aprende (ajusta pesos y target network)
- Guarda:
  - `checkpoints/default.pth` (checkpoint)
  - `checkpoints/replay_buffer.pkl` (memoria de experiencias)
  - `core/modelo_pesos_final.pth` (release cada N trades)

### 4.2 Evaluación en demo (NO aprende, NO guarda pesos)
✅ Recomendado para medir sin contaminar:

```bash
python main.py --real --demo
```

Qué hace:
- Opera en DEMO (UI)
- Usa pesos congelados desde `core/modelo_pesos_final.pth`
- **No entrena**
- **No guarda pesos al cerrar**

### 4.3 Operación en cuenta real (NO aprende, NO guarda pesos)
⚠️ Solo cuando la evaluación en demo sea consistente:

```bash
python main.py --real --live
```

Qué hace:
- Opera en cuenta REAL (UI)
- Usa pesos congelados (release)
- **No entrena**
- **No guarda pesos al cerrar**

---

## 5) Parámetros nuevos (CLI) y ejemplos

### Defaults
- `--warmup 128`
- `--release-every 500`
- `--replay-save-every 5`
- `--replay-path checkpoints/replay_buffer.pkl`

### Ejemplos útiles

**Entrenar con warm-up 128 y release cada 500:**
```bash
python main.py --train --demo --warmup 128 --release-every 500
```

**Si querés guardar el replay menos seguido (más liviano):**
```bash
python main.py --train --demo --replay-save-every 20
```

**Cambiar ruta del replay buffer:**
```bash
python main.py --train --demo --replay-path checkpoints/replay_buffer_mi_run.pkl
```

**Desactivar persistencia del replay (solo RAM):**
```bash
python main.py --train --demo --no-replay-persist
```

---

## 6) Flujo recomendado desde cero (paso a paso)

### Paso 1 — Entrenar en DEMO (recopilar + aprender)
Ejecutá:
```bash
python main.py --train --demo
```

Qué esperar:
- Al principio el bot junta experiencias (warm-up).
- A partir de ~128 trades (o lo que pongas en `--warmup`) empieza a entrenar.
- Se actualiza el release en `core/modelo_pesos_final.pth` cada 500 trades (default).

Si el bot se corta/rompe:
- al reiniciar, **reanuda** desde:
  - `checkpoints/default.pth` (pesos)
  - `checkpoints/replay_buffer.pkl` (experiencias)

### Paso 2 — Congelar y evaluar (sin aprender)
Ejecutá:
```bash
python main.py --real --demo
```

Objetivo:
- medir performance real del modelo “tal como está”
- comparar semanas/bloques sin que el modelo cambie durante la evaluación

### Paso 3 — Si se mantiene bien, pasar a REAL
Ejecutá:
```bash
python main.py --real --live
```

Regla sana:
- **en real no se entrena**, el modelo solo ejecuta lo ya aprendido.

### Paso 4 — Mejora continua (ciclos controlados)
Si querés que mejore con el tiempo, usá ciclos:
1) `--train --demo` (nuevos trades + entrenamiento)  
2) `--real --demo` (evaluación pura)  
3) `--real --live` (despliegue real si sigue bien)

---

## 7) Respuestas a tus dudas clave (en simple)

### “¿El replay buffer es la memoria del bot?”
Es una **memoria de experiencias para entrenar** (replay), no es el “cerebro” final.

- **Cerebro / conocimiento generalizado** = pesos `.pth` (persisten y generalizan patrones)
- **Memoria de ejemplos concretos** = replay buffer (sirve para entrenar de forma estable)

### “¿El bot se vuelve más inteligente en --real?”
No.
- En `--real` el bot **no aprende** (eval pura).
- Solo usa lo que ya sabe (pesos congelados).

### “¿Cuándo realmente aprende?”
En `--train`:
- cuando `replay_buffer >= max(warmup, 32)`  
Ahí sí empieza a ajustar pesos y target.

---

## 8) Qué NO hacer (para evitar confusiones)
- ❌ No uses `--real` esperando que “siga entrenando”.
- ❌ No evalúes un modelo si durante la evaluación cambia (eso te miente los resultados).
- ❌ No pases a REAL sin bloques grandes de evaluación DEMO.

---

Si querés, el siguiente paso “pro” es implementar un **mecanismo de defensa OCR** (reintentos, rotación de par, cooldown), pero eso es independiente del entrenamiento sano que acabamos de dejar listo.
