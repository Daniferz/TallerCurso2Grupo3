# Tarea final · MCP · Ejecución real del coordinador · LOCAL · 2026-11-30

Complementa `tests/test_mcp_coordinador.py` (t09) con una ejecución real: Gemini decide llamar la
herramienta de transporte, el coordinador la invoca por MCP en el servidor `src/coordinador/servidor_mcp_viajes.py`
(se inicia solo porque `MCP_COMANDO` y `MCP_ARGS` están vacíos) y usa el resultado en la respuesta.

| Dato | Registro |
|---|---|
| Entorno y fecha | LOCAL · 2026-11-30 · `python main.py coordinador "..." --saltos` con Gemini real (`gemini-3.5-flash-lite`), servidor MCP local por stdio, sin agentes A2A (`URLS_AGENTES` vacío) y memoria volátil para no ensuciar la base |
| Solicitud | "Cuánto nos sale viajar de Santiago a Pucón 3 días, 2 personas, presupuesto medio, contando el bus ida y vuelta" |
| Resultado esperado | Flujo `presupuesto`; el modelo pide `transporte_interurbano` y la llamada sale por **MCP**; el monto que devuelve el servidor MCP aparece en la respuesta final |
| Resultado obtenido | El supervisor eligió `presupuesto`. En el ciclo ReAct el modelo pidió `estimar_presupuesto` (protocolo `interna`) y `transporte_interurbano` (protocolo **`mcp`**). El servidor MCP devolvió 1.580 km y **$142.200 CLP**, y ese monto aparece en la respuesta junto al total de estadía $396.000. Parada `respuesta_modelo` en 2 iteraciones |
| Observaciones | El aviso de listas desparejas de la primera línea se debe a que para esta prueba se vació `URLS_AGENTES` sin vaciar `CLAVES_AGENTES`; no afecta el flujo de presupuesto. Los valores son referenciales y salen de los datos del servidor MCP, no del modelo |

```
nodo: supervisor
  flujo elegido: presupuesto
  agente elegido: ninguno
  motivo: La persona pregunta el costo total y el transporte para un viaje a Pucón, por lo que corresponde el flujo de presupuesto.
nodo: flujo_presupuesto
  flujo: presupuesto
  herramienta: estimar_presupuesto {'personas': 2, 'destino': 'Pucón', 'estilo': 'medio', 'dias': 3}
    protocolo: interna
    resultado: Presupuesto referencial para Pucón: 2 persona(s), 3 día(s), estilo medio. - Alojamiento: $25.000 por persona/día × 3 día(s) × 2 persona(s) = $150.000 ...
  herramienta: transporte_interurbano {'destino': 'Pucón', 'ida_y_vuelta': True, 'origen': 'Santiago', 'personas': 2}
    protocolo: mcp
    resultado: Transporte interurbano referencial Santiago → Pucón: - Distancia aproximada: 790 km (ida y vuelta). - Recorrido total: 1.580 km. - 2 persona(s) a $45 por km: $142.200 CLP. ...
  iteraciones: 2
  parada: respuesta_modelo
  respuesta: Para tu viaje de 3 días a Pucón para 2 personas con estilo medio, el presupuesto referencial de estadía y el
  transporte interurbano (ida y vuelta desde Santiago) se calculan por separado:
    Presupuesto estimado en Pucón: Alojamiento $150.000 · Comida $108.000 · Traslados locales $48.000 · Actividades $90.000
    Total estimado (estadía): $396.000 CLP
    Transporte interurbano (Santiago ⇄ Pucón, 2 personas, ida y vuelta): $142.200 CLP (1.580 km)
Saltos: 2
```
