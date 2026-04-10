UNIFICADO (REPACK) - JARVIS QUOTEX BOT

Este paquete aplica en el proyecto ORIGINAL las mejoras acordadas:
- Multi-timeframe (15m bias + 5m confirmación + 1m gatillo prioritario)
- Memoria persistente conservadora (setup/scenario/pair cooldown) + rotación por edge
- Bootstrap en modo --real: si no existe core/modelo_pesos_final.pth, carga checkpoints/default.pth
- Autosave de pesos cada N trades (default 5) y guardado atómico para evitar corrupción

Archivos clave modificados/agregados:
- main.py (bootstrap en --real)
- core/core_engine.py (MTF + memoria + autosave + rotación)
- core/setup_memory.py (nuevo)

Notas:
- La memoria se guarda en dataset_realtime/memory/setup_memory.json (se crea sola).
- Para resetear memoria: borrar ese JSON.
