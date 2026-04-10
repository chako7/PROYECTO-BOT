# Solución: Bot "Clavado" en Timeframes 1h y 30m

## Problema Identificado
El bot se queda indefinidamente intentando validar los timeframes de 1 hora y 30 minutos porque:

1. **Error de Mkdir**: Falta de directorios `dataset_realtime/` y `debug_snaps/`
   - **Estado**: ✅ SOLUCIONADO (directorios creados)

2. **Validación OCR Timeframe Fallida**: 
   - La función `_verify_timeframe_profile_with_ocr()` intenta validar haciendo clic y capturando pantalla
   - Para "30m" y "1h", la puntuación del OCR es muy baja o no coincide con lo esperado
   - Esto causa un ciclo de reintentos (máx 2 veces) que termina en error "ocr_mismatch"
   - El flujo principal debería continuar pero se queda bloqueado

## Soluciones Aplicadas

### 1. Crear Directorios Base (COMPLETADO)
- `dataset_realtime/`
- `dataset_realtime/memory/`
- `dataset_realtime/knowledge/lmta/`
- `debug_snaps/`

### 2. Necesario: Revisar o Desactivar Validación Estricta de Timeframe

El código en `core/inputs.py` (línea ~1040) valida los timeframes en la línea:
```python
if tf_tmpl_n == expected_tf and float(score) >= 0.74:
    return True, expected_tf
```

**Para "30m" y "1h"**, esta puntuación (0.74) puede ser demasiado alta.

### 3. Opciones de Corrección:

#### Opción A: Aumentar Tolerancia (Recomendado para Demo/Train)
Reducir el umbral de puntuación para estos timeframes específicos

#### Opción B: Usar Caché de Validación
Permitir que una validación anterior de 30m/1h se reutilice durante 90+ segundos (ya está implementado)

#### Opción C: Desactivar Validación Post-Click para Estos Timeframes
Si el click funciona, no validar con OCR (para mayor velocidad)

## Prueba Recomendada

1. Ejecutar bot nuevamente
2. Si se queda en 30m/1h:
   - El problema será la validación OCR
   - Necesitaremos reducir el umbral de puntuación (score >= 0.60 en lugar de 0.74)

## Archivos Afectados
- `core/inputs.py` (línea 845 aprox)
- `core/core_engine.py` (línea 11954)

## Siguiente Paso
Ejecutar bot nuevamente con directorios creados y observar si el problema persiste.
