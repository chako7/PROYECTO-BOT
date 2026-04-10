Estos .BAT deben colocarse en la RAIZ del proyecto (misma carpeta donde esta main.py).
Todos asumen que existe el entorno virtual en .venv\ (creado con python -m venv .venv) y que ya instalaste requirements.txt.

Nombres:
- BOT_<MODO>_<CUENTA>_<EXPLAIN>.bat
  MODO: AUTO / TRAIN / REAL
  CUENTA: AUTO / DEMO / LIVE
  EXPLAIN: DEFAULT / EXPLAIN / NOEXPLAIN

Extras:
- BATs con WARMUP, NO_REPLAY_PERSIST, etc.
- BOT_CUSTOM_PARAMS.bat permite elegir parametros al ejecutar.

Si se abre una consola y se cierra rapido, revisa el mensaje de error y/o ejecuta el .bat desde CMD para ver logs completos.
