# Validación automatizada de la base · LOCAL · 2026-11-29

| Dato | Resultado |
|---|---|
| Entorno | Python 3.12.10; pytest 9.2.0; dependencias instaladas desde `requirements-lock.txt` en un entorno temporal. |
| Comando | `python -m pytest` |
| Esperado | Todas las pruebas automatizadas pasan. |
| Obtenido | **94 passed**, 2 avisos deprecados de FastAPI, en 9,55 s. |
| Observaciones | No se llamaron Gemini, Telegram ni Heroku. Las pruebas usan modelos/agentes simulados y validan lógica del código; no acreditan por sí solas la traza ReAct completa, el bloqueo de acciones no autorizadas ni las ampliaciones seleccionadas. |
