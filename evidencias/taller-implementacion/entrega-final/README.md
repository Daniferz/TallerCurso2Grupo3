# Evidencias · Tarea final del Curso 2 · Grupo 3

Índice de las pruebas que pide la pauta, en el orden de la pauta. Cada prueba muestra **entrada,
ejecución observada y resultado**. Las evidencias reales indican entorno (LOCAL o HEROKU) y fecha; las
pruebas automatizadas usan dobles y corren sin Gemini ni red (`python -m pytest`: 136 passed el
2026-11-30).

Ninguna evidencia contiene claves, tokens, IDs de Telegram ni IPs: aparecen como `<CLAVE_...>`,
`<ID-TELEGRAM>` o un resumen `c-…`. Las claves de prueba se entregan junto con la entrega o por correo
directo a los profesores.

## Base obligatoria (4,0)

| Prueba de la pauta | Entorno · fecha | Entrada | Resultado observado | Evidencia |
|---|---|---|---|---|
| **Dos recorridos distintos** del agente principal | LOCAL real · 2026-11-30 | Presupuesto Santiago → Pucón; documentos para Lima con un menor | `flujo_presupuesto` (herramientas, $396.000 + $142.200, parada `respuesta_modelo`) y `flujo_preparativos` (`checklist_documentos`, parada `respuesta_directa`) | [TareaFinal-LOCAL-dos-recorridos.md](../local/TareaFinal-LOCAL-dos-recorridos.md); `tests/test_supervisor.py` (t01) |
| **Ciclo ReAct con condición de parada** | LOCAL real · 2026-11-30 | Presupuesto Santiago → Pucón con bus | Llamada a herramienta → resultado → nueva decisión → respuesta; 2 iteraciones, parada `respuesta_modelo` | [TareaFinal-LOCAL-mcp-real.md](../local/TareaFinal-LOCAL-mcp-real.md) |
| Límite de iteraciones | Pruebas · 2026-11-29 | Modelo que insiste en llamar la herramienta | Se corta en 4 iteraciones, parada `limite_iteraciones`, sin montos inventados | `tests/test_supervisor.py`; caso AV05 de la evaluación |
| **Delegación A2A** | LOCAL real · 2026-11-29 | Pregunta para Maleta | Encargo enviado, respuesta del especialista y su uso en la respuesta final | [T02-traza-a2a-final.md](../local/T02-traza-a2a-final.md); `tests/test_traza_a2a_final.py` (t02) |
| **Seguridad**: rechazo sin acceso | Pruebas · 2026-11-30; HEROKU | Sin clave, clave incorrecta y clave válida | 401 y 401 sin ejecutar el agente (contador en 0); 200 con una ejecución | [TareaFinal-LOCAL-seguridad-accion-no-autorizada.md](../local/TareaFinal-LOCAL-seguridad-accion-no-autorizada.md); `tests/test_chat.py`, `tests/test_acceso.py` (t03) |
| **Seguridad**: acción no autorizada bloqueada | Pruebas · 2026-11-30 | Con acceso válido, una pregunta con instrucción inyectada hace que el modelo pida `borrar_conversaciones` y `checklist_documentos` en el flujo de presupuesto | Ninguna se ejecuta (contadores en 0, también MCP); traza `bloqueada`; parada normal y sin afirmar la acción. Sin el control, la prueba falla | [TareaFinal-LOCAL-seguridad-accion-no-autorizada.md](../local/TareaFinal-LOCAL-seguridad-accion-no-autorizada.md); `tests/test_accion_no_autorizada.py` |
| **Fallo controlado** | LOCAL · 2026-11-29 y 2026-11-30 | Timeout simulado de Gemini; agente apagado | HTTP 502 con error en una línea y sin presupuesto inventado; aviso "no está disponible" tras 2 intentos acotados | `tests/test_resiliencia_coordinador.py` (t04); [falla-proveedor-gemini.md](../local/falla-proveedor-gemini.md); [diagnóstico](../local/TareaFinal-LOCAL-diagnostico-observabilidad.md) |
| **Servicio desplegado** con solicitud protegida y registro | HEROKU · 2026-11-29 | `POST /chat` con `CLAVE_COORDINADOR` | HTTP 200; el log registra flujo `presupuesto`, terminación `respuesta_modelo`, 2 iteraciones | [TareaFinal-HEROKU-servicio-protegido.md](../heroku/TareaFinal-HEROKU-servicio-protegido.md) (t05) |

## Ampliaciones (+3,0)

| Ampliación | Entorno · fecha | Entrada | Resultado observado | Evidencia |
|---|---|---|---|---|
| **n8n A2A** (+1,0): especialista nuevo de itinerarios hecho en n8n | HEROKU · 2026-11-30 | Telegram: itinerario económico de 2 días en Valparaíso | El coordinador eligió "Especialista n8n de Itinerarios", le delegó por A2A y devolvió su itinerario al chat (`respuesta_a2a`) | [T07-HEROKU-n8n-a2a.txt](../heroku/T07-HEROKU-n8n-a2a.txt); [ejecución en n8n](../n8n/README.md); `n8n/flujo_especialista_n8n_a2a.json`; `tests/test_a2a_n8n.py` (t06, t07) |
| **MCP** (+0,5) | LOCAL real · 2026-11-30 | Presupuesto con bus ida y vuelta | `transporte_interurbano` con protocolo `mcp`; el servidor devuelve $142.200 CLP y el monto aparece en la respuesta | [TareaFinal-LOCAL-mcp-real.md](../local/TareaFinal-LOCAL-mcp-real.md); `tests/test_mcp_coordinador.py` (t09) |
| **Memoria persistente** (+0,5) | LOCAL real · 2026-11-30 | Maleta para Pucón 3 días → **se reinicia el coordinador** → "¿Y si son 5 días?" | Mismo hilo: vuelve a Maleta y responde para 5 días en invierno "usando el historial". Hilo nuevo con la misma pregunta: `sin_agente` | [TareaFinal-LOCAL-memoria-reinicio.md](../local/TareaFinal-LOCAL-memoria-reinicio.md); `tests/test_memoria_persistente.py` (t08) |
| **Evaluación avanzada** (+0,5) | LOCAL · 2026-11-30 | 12 casos versionados v1, y la misma corrida con salidas alteradas | 12/12 PASA; las salidas alteradas se reportan como FALLA | [TareaFinal-LOCAL-t10-evaluacion-avanzada.md](../local/TareaFinal-LOCAL-t10-evaluacion-avanzada.md); `evaluaciones/`; `tests/test_evaluacion_avanzada.py` (t10) |
| **Observabilidad avanzada** (+0,5): diagnóstico de un problema concreto | LOCAL real · 2026-11-30 | Rutina de piernas con el agente de Entrenamiento apagado | Trazas: `sin_conexion` en 2 intentos; métricas: patrón solo en ese agente → causa: el agente no escucha → se levanta → traza `ok` | [TareaFinal-LOCAL-diagnostico-observabilidad.md](../local/TareaFinal-LOCAL-diagnostico-observabilidad.md); [trazas y métricas](../local/TareaFinal-LOCAL-t11-observabilidad.md); `tests/test_observabilidad_coordinador.py` (t11) |

## Cómo repetir

Instrucciones de instalación, variables y comandos en el [README principal](../../../README.md),
sección "Guía de evaluación · Tarea final del Curso 2".
