# Tarea final · Observabilidad · Diagnóstico de un problema concreto · LOCAL · 2026-11-30

Uso de las trazas y métricas de t11 para diagnosticar una falla real: las rutinas de entrenamiento
dejan de llegar. Se sigue el ciclo síntoma → trazas → métricas → causa → corrección → verificación.

| Dato | Registro |
|---|---|
| Entorno y fecha | LOCAL · 2026-11-30 · coordinador y 3 agentes con Gemini real. El agente de Entrenamiento (Pato, puerto 8005) se apaga sin avisar |
| Solicitud | Dos veces "Arma una rutina de piernas para fuerza, 4 días por semana" (conversaciones distintas); luego `GET /metricas` con la clave del coordinador; se levanta otra vez el agente y se repite la solicitud |
| Resultado esperado | Las trazas muestran en qué nodo y con qué agente falla, si es timeout o falta de conexión y cuánto tarda; las métricas confirman que es un patrón y no un caso aislado; tras corregir, la traza vuelve a `ok` |
| Resultado obtenido | Síntoma: la persona recibe "La parte de Agente de Entrenamiento de Pato no está disponible...". Trazas: ruta `supervisor → agente_remoto`, el supervisor eligió bien; la llamada A2A a Pato falla con `sin_conexion` en **2 intentos** (~4,6 s). Métricas: `Agente de Entrenamiento de Pato · sin_conexion: 2`, `reintentos_a2a: 2`, mientras Maleta seguía `ok`. Tras levantar el agente: traza `ok` en 1 intento (2938 ms) y `respuesta_a2a` |
| Observaciones | Conclusión del diagnóstico: el problema no está en el enrutamiento, ni en el modelo, ni en las claves (sería `acceso_rechazado`), ni es lentitud (sería `timeout`): el proceso del agente de Entrenamiento no está escuchando. Corrección: volver a levantarlo. Ningún registro contiene la pregunta, la respuesta, el ID de la conversación (solo `c-…`), claves ni stack traces. `/metricas` sin clave: 401 |

```
# 1. Síntoma (POST /chat, dos conversaciones)
HTTP 200 | agente: Agente de Entrenamiento de Pato | terminacion: agente_no_disponible
  "La parte de Agente de Entrenamiento de Pato no está disponible en este momento. Puedes seguir preguntando sobre los otros temas."
HTTP 200 | agente: Agente de Entrenamiento de Pato | terminacion: agente_no_disponible

# 2. Trazas del coordinador
[traza] {"conversacion": "c-93d8a3995b", "ruta": ["supervisor", "agente_remoto"], "flujo": "delegar", "llamadas_a2a": [{"agente": "Agente de Entrenamiento de Pato", "intentos": 2, "duracion_ms": 4578, "resultado": "sin_conexion"}], "duracion_ms": 6407, "terminacion": "agente_no_disponible"}
[traza] {"conversacion": "c-34dc1c4fea", "ruta": ["supervisor", "agente_remoto"], "flujo": "delegar", "llamadas_a2a": [{"agente": "Agente de Entrenamiento de Pato", "intentos": 2, "duracion_ms": 4594, "resultado": "sin_conexion"}], "duracion_ms": 6328, "terminacion": "agente_no_disponible"}

# 3. Métricas (GET /metricas)
sin clave: 401
{"solicitudes_por_terminacion": {"respuesta_a2a": 1, "sin_agente": 1, "agente_no_disponible": 2},
 "llamadas_a2a_por_agente_y_resultado": {"Agente de Maleta de Dani · ok": 1, "Agente de Entrenamiento de Pato · sin_conexion": 2},
 "intentos_a2a": 5, "reintentos_a2a": 2,
 "duracion_a2a_ms": {"Agente de Maleta de Dani": {"llamadas": 1, "total": 1938, "maxima": 1938, "promedio": 1938},
                     "Agente de Entrenamiento de Pato": {"llamadas": 2, "total": 9172, "maxima": 4594, "promedio": 4586}}}

# 4. Causa: el agente de Entrenamiento no escucha en su puerto -> corrección: se vuelve a levantar
python -m uvicorn src.agente_pato.server:app --port 8005

# 5. Verificación
HTTP 200 | agente: Agente de Entrenamiento de Pato | terminacion: respuesta_a2a
[traza] {"conversacion": "c-42927fd03e", "ruta": ["supervisor", "agente_remoto"], "flujo": "delegar", "llamadas_a2a": [{"agente": "Agente de Entrenamiento de Pato", "intentos": 1, "duracion_ms": 2938, "resultado": "ok"}], "duracion_ms": 4703, "terminacion": "respuesta_a2a"}
{"llamadas_a2a_por_agente_y_resultado": {"Agente de Maleta de Dani · ok": 1, "Agente de Entrenamiento de Pato · sin_conexion": 2, "Agente de Entrenamiento de Pato · ok": 1}, "intentos_a2a": 6, "reintentos_a2a": 2}
```

Las solicitudes `respuesta_a2a: 1` y `sin_agente: 1` iniciales de las métricas corresponden a la prueba
de memoria hecha antes en el mismo proceso (`TareaFinal-LOCAL-memoria-reinicio.md`).
