# Servicio protegido y registro del flujo · HEROKU · 2026-11-29

| Dato | Resultado |
|---|---|
| Entorno y fecha | HEROKU · 2026-11-29 |
| Solicitud | `POST /chat`: “Estima presupuesto para 3 días en Pucón, para 2 personas, estilo medio.” |
| Acceso | `X-API-Key` válida; el log registra `PERMITIDO`. La clave no se incluye en esta evidencia. |
| Esperado | Respuesta HTTP 200 y un registro que identifique el flujo ejecutado y cómo terminó. |
| Obtenido | Heroku registró HTTP 200 (755 bytes); flujo `presupuesto`, agente `ninguno`, terminación `respuesta_modelo`, 2 iteraciones. |
| Observaciones | La evidencia suministrada confirma la respuesta del servicio y su flujo. Se omiten la IP, el correo de la cuenta y el identificador de solicitud. |

## Extracto de logs

```text
[acceso 2026-11-29 20:21:06] Coordinador POST /chat desde <IP-REDACTADA>: PERMITIDO
method=POST path="/chat" host=coordinador-grupo3-dani-2026-1dde01e29291.herokuapp.com request_id=<ID-REDACTADO> status=200 bytes=755
[chat] conversación t05-prueba-heroku -> flujo: presupuesto; agente: ninguno; terminación: respuesta_modelo; iteraciones: 2
```

La clave de acceso y los identificadores privados se entregan solo por canales autorizados; no deben
agregarse al repositorio, a los registros compartidos ni a capturas.
