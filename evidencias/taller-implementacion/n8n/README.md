# T06 · Flujo A2A adicional en n8n

## Flujo creado

- Nombre: `Especialista n8n · Itinerario de viaje`
- ID en n8n: `tZwDmKWfJg8H1lwr`
- URL del editor: https://cmezari.app.n8n.cloud/workflow/tZwDmKWfJg8H1lwr
- Exportación reproducible: `n8n/flujo_a2a_itinerario.json`

## Encargo de entrada

El webhook `POST /webhook/especialista-itinerario-a2a` acepta un JSON como:

```json
{
  "encargo": "itinerario",
  "destino": "Valparaíso",
  "dias": 2,
  "presupuesto": "economico",
  "personas": 1
}
```

El flujo normaliza el encargo, genera un itinerario estático de bajo costo y
devuelve JSON con `ok`, `destino`, `dias`, `itinerario` y `respuesta`. No usa
credenciales ni llamadas de red.

## Importación y prueba

1. En n8n, importar `n8n/flujo_a2a_itinerario.json`.
2. Activar el flujo o usar la URL de prueba del webhook.
3. Enviar el JSON de ejemplo con `POST`.
4. Comprobar que la respuesta incluya actividades para cada día.

La validación del código SDK fue correcta con 4 nodos. La ejecución se completó
después de renovar la suscripción de n8n y sus evidencias se guardaron abajo.

## Evidencias de ejecución

- `Evidencia n8n flujo coordinador.png`: flujo con la rama propia y la delegación al coordinador.
- `Evidencia n8n flujo propio.png`: ejecución del itinerario generado directamente por n8n.
- `Evidencia n8n funcionando.png`: JSON enviado y respuestas obtenidas en las dos rutas.
