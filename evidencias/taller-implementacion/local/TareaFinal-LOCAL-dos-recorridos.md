# Tarea final · Dos recorridos del agente principal · LOCAL · 2026-11-30

Dos solicitudes al mismo coordinador activan flujos distintos que ejecutan trabajos distintos.
Ejecución real con Gemini (`gemini-3.5-flash-lite`): `python main.py coordinador "..." --saltos`,
sin agentes A2A y con memoria volátil.

| Dato | Recorrido 1 · presupuesto (ReAct) | Recorrido 2 · preparativos |
|---|---|---|
| Entorno y fecha | LOCAL · 2026-11-30 | LOCAL · 2026-11-30 |
| Solicitud | "Cuánto nos sale viajar de Santiago a Pucón 3 días, 2 personas, presupuesto medio, contando el bus ida y vuelta" | "Viajo a Lima con mi hijo de 8 años, ¿qué documentos necesito?" |
| Resultado esperado | Flujo `presupuesto`: ciclo modelo → herramientas → modelo, con parada explícita | Flujo `preparativos`: lista de documentos, con parada directa |
| Resultado obtenido | `estimar_presupuesto` (interna) y `transporte_interurbano` (MCP); estadía $396.000 y transporte $142.200; 2 iteraciones; parada `respuesta_modelo` | `checklist_documentos` con viaje internacional y menor; pasaporte, autorización notarial del menor, certificado de nacimiento…; 1 iteración; parada `respuesta_directa` |
| Observaciones | Detalle completo en [TareaFinal-LOCAL-mcp-real.md](TareaFinal-LOCAL-mcp-real.md) | El supervisor dedujo `internacional` y `con_menores` de la pregunta |

```
# Recorrido 2 · preparativos
nodo: supervisor
  flujo elegido: preparativos
  agente elegido: ninguno
  motivo: La pregunta trata sobre los documentos y preparativos necesarios para viajar con un menor de edad.
nodo: flujo_preparativos
  flujo: preparativos
  herramienta: checklist_documentos {'tipo_viaje': 'internacional', 'con_menores': True, 'destino': 'Lima'}
    protocolo: interna
    resultado: Preparativos para un viaje internacional a Lima: - pasaporte vigente (revisa que tenga al menos 6 meses de validez) - visa o autorización de entrada si el destino la exige - seguro de viaje con cobert...
  iteraciones: 1
  parada: respuesta_directa
  respuesta: Preparativos para un viaje internacional a Lima:
- pasaporte vigente (revisa que tenga al menos 6 meses de validez)
- visa o autorización de entrada si el destino la exige
- seguro de viaje con cobertura médica
- pasajes y comprobante de alojamiento
- documento de identidad del menor
- autorización notarial de salida del menor, firmada por quien no viaja
- certificado de nacimiento o documentos de filiación
Revisa estos requisitos con anticipación: son referencias generales y pueden cambiar según el destino, la aerolínea o la fecha del viaje.
Saltos: 2
```

El recorrido 1 con su salida `--saltos` completa está en `TareaFinal-LOCAL-mcp-real.md`. La
tercera vía, delegar por A2A, está en `T02-traza-a2a-final.md`.
