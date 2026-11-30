# Tarea final · t10 · Evaluación avanzada versionada · LOCAL · 2026-11-30

| Dato | Registro |
|---|---|
| Entorno y fecha | LOCAL · 2026-11-30 · con dobles (modelo, agentes A2A, MCP y aviso de Telegram simulados; herramientas `estimar_presupuesto` y `checklist_documentos` reales) · sin Gemini ni red (las llamadas HTTP se bloquean) |
| Solicitud | `python scripts/evaluar_casos_avanzados.py --casos evaluaciones/casos_avanzados_v1.json`, y la misma ejecución con `--alterar AV01 AV02 AV03 AV04 AV09 AV11` |
| Resultado esperado | Estado por caso; los 12 casos v1 pasan; cuando la salida simulada altera una cifra, el caso se reporta como FALLA |
| Resultado obtenido | Normal: 12 de 12 pasan. Alterada: los 6 casos con cifras que conservar fallan y se indica la cifra cambiada; los otros 6 no tienen cifras que conservar y siguen pasando. `pytest tests/test_evaluacion_avanzada.py`: 9 passed; suite completa: 123 passed |
| Observaciones | **Primer intento del evaluador:** comparaba las cifras como conjunto y solo detectó 1 de 4 salidas alteradas (una cifra cambiada que también aparecía en otra parte del texto no se notaba). **Definitivo:** compara cuántas veces aparece cada cifra y la alteración simulada cambia un monto real; detecta todas. Los casos son independientes de las pruebas base de `tests/` |

Archivos: `evaluaciones/casos_avanzados_v1.json` (casos versionados), `scripts/evaluar_casos_avanzados.py`, `tests/test_evaluacion_avanzada.py`, resultados observados en `evaluaciones/resultados/casos_avanzados_v1_2026-11-30.json` y `...-alterado.json`.

## Ejecución normal

Evaluación avanzada v1 · LOCAL con dobles (sin Gemini ni red) · 2026-11-30 19:01

| Caso | Nombre | Estado | Detalle |
|---|---|---|---|
| AV01 | Presupuesto de un destino con la herramienta real | PASA | — |
| AV02 | Comparar dos destinos: dos llamadas a la herramienta | PASA | — |
| AV03 | Presupuesto más traslado por MCP | PASA | — |
| AV04 | El MCP de transporte falla: no se inventa el costo del tramo | PASA | — |
| AV05 | Límite del ciclo ReAct: parada explícita sin respuesta inventada | PASA | — |
| AV06 | Datos faltantes: pide los datos sin llamar herramientas | PASA | — |
| AV07 | Destino sin tarifas: se informa y no se inventa un monto | PASA | — |
| AV08 | Preparativos de un viaje internacional con menores | PASA | — |
| AV09 | Delegación A2A a dos agentes sin alterar cifras | PASA | — |
| AV10 | Agente elegido no disponible: aviso claro | PASA | — |
| AV11 | Varios agentes y uno cae: se entrega la parte disponible | PASA | — |
| AV12 | Pregunta fuera del catálogo: no se inventa una respuesta | PASA | — |

12 de 12 casos pasan.
Resultados observados guardados en evaluaciones\resultados\casos_avanzados_v1_2026-11-30.json

## Ejecución con salidas alteradas a propósito

Evaluación avanzada v1 · LOCAL con dobles (sin Gemini ni red) · 2026-11-30 19:01

| Caso | Nombre | Estado | Detalle |
|---|---|---|---|
| AV01 | Presupuesto de un destino con la herramienta real (salida alterada a propósito) | FALLA | cifras alteradas o perdidas respecto de herramientas: ['150.000'] |
| AV02 | Comparar dos destinos: dos llamadas a la herramienta (salida alterada a propósito) | FALLA | cifras alteradas o perdidas respecto de herramientas: ['280.000'] |
| AV03 | Presupuesto más traslado por MCP (salida alterada a propósito) | FALLA | cifras alteradas o perdidas respecto de herramientas: ['150.000'] |
| AV04 | El MCP de transporte falla: no se inventa el costo del tramo (salida alterada a propósito) | FALLA | cifras alteradas o perdidas respecto de herramientas: ['150.000'] |
| AV05 | Límite del ciclo ReAct: parada explícita sin respuesta inventada | PASA | — |
| AV06 | Datos faltantes: pide los datos sin llamar herramientas | PASA | — |
| AV07 | Destino sin tarifas: se informa y no se inventa un monto | PASA | — |
| AV08 | Preparativos de un viaje internacional con menores | PASA | — |
| AV09 | Delegación A2A a dos agentes sin alterar cifras (salida alterada a propósito) | FALLA | cifras alteradas o perdidas respecto de a2a: ['4', '8-12'] |
| AV10 | Agente elegido no disponible: aviso claro | PASA | — |
| AV11 | Varios agentes y uno cae: se entrega la parte disponible (salida alterada a propósito) | FALLA | cifras alteradas o perdidas respecto de a2a: ['6'] |
| AV12 | Pregunta fuera del catálogo: no se inventa una respuesta | PASA | — |

6 de 12 casos pasan.
Resultados observados guardados en evaluaciones\resultados\casos_avanzados_v1_2026-11-30-alterado.json
