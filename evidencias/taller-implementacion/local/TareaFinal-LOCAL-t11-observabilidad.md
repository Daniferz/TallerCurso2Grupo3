# Tarea final · t11 · Observabilidad del coordinador · LOCAL · 2026-11-30

Problema instrumentado: **fallos y timeouts de las llamadas A2A** a los especialistas. Por cada solicitud el coordinador emite una línea `[traza]` (ruta, llamadas A2A con agente, intentos, duración y resultado, duración total y terminación) y acumula métricas en `GET /metricas` (protegido con `CLAVE_COORDINADOR`). Reintento acotado: solo si el agente no conecta (`INTENTOS_A2A`, 2 por defecto); un timeout no se reintenta.

| Dato | Registro |
|---|---|
| Entorno y fecha | LOCAL · 2026-11-30 · 3 agentes y coordinador levantados con Gemini real |
| Solicitud | 1) `POST /chat` "Arma una rutina de pecho para fuerza, 5 días por semana". 2) Se apaga el agente de Pato y se pide "Arma una rutina de espalda para fuerza". 3) `GET /metricas` sin clave y con clave |
| Resultado esperado | Traza en una línea con ruta, intentos, duración y terminación; con el agente apagado, reintento y resultado `sin_conexion`; `/metricas` exige la clave; sin texto de la pregunta, ID de conversación, claves ni stack traces |
| Resultado obtenido | 1) `respuesta_a2a`, 1 intento, `ok`, 3219 ms. 2) `agente_no_disponible`, **2 intentos**, `sin_conexion`, aviso claro a la persona. 3) Sin clave: 401; con clave: conteos por agente y resultado, 3 intentos, 1 reintento y duraciones |
| Observaciones | El ID de conversación aparece solo como resumen `c-…`. En Windows una conexión rechazada tarda unos 2 s por intento, por eso la llamada fallida suma 4594 ms. Pruebas con reloj y fallo simulados: `pytest tests/test_observabilidad_coordinador.py` 7 passed; suite completa 133 passed |

```
# Respuestas de POST /chat (resumidas)
1) HTTP 200 | Agente de Entrenamiento de Pato | respuesta_a2a
2) HTTP 200 | Agente de Entrenamiento de Pato | agente_no_disponible | La parte de Agente de Entrenamiento de Pato no está disponible en este momento...

# Líneas [traza] del coordinador
[traza] {"conversacion": "c-c44a2668b0", "ruta": ["supervisor", "agente_remoto"], "flujo": "delegar", "llamadas_a2a": [{"agente": "Agente de Entrenamiento de Pato", "intentos": 1, "duracion_ms": 3219, "resultado": "ok"}], "duracion_ms": 5250, "terminacion": "respuesta_a2a"}
[traza] {"conversacion": "c-3a7e5a75ff", "ruta": ["supervisor", "agente_remoto"], "flujo": "delegar", "llamadas_a2a": [{"agente": "Agente de Entrenamiento de Pato", "intentos": 2, "duracion_ms": 4594, "resultado": "sin_conexion"}], "duracion_ms": 6250, "terminacion": "agente_no_disponible"}

# GET /metricas
sin clave: 401
{"solicitudes_por_terminacion": {"respuesta_a2a": 1, "agente_no_disponible": 1}, "llamadas_a2a_por_agente_y_resultado": {"Agente de Entrenamiento de Pato · ok": 1, "Agente de Entrenamiento de Pato · sin_conexion": 1}, "intentos_a2a": 3, "reintentos_a2a": 1, "duracion_a2a_ms": {"Agente de Entrenamiento de Pato": {"llamadas": 2, "total": 7813, "maxima": 4594, "promedio": 3906}}}
```
