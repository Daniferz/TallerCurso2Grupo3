# Gobierno y uso responsable del sistema de IA

## Propósito y responsable

El sistema ayuda a planificar viajes por Chile mediante un coordinador y especialistas de maleta, entrenamiento y sitios turísticos. El equipo Grupo 3 es responsable de su operación durante el piloto; cualquier decisión de producción requiere revisión del equipo y una reauditoría aprobada.

## Ámbito permitido y límites

- Entrega recomendaciones de viaje, equipaje, actividad física general y sitios turísticos.
- No reemplaza a profesionales médicos, entrenadores, abogados ni asesores financieros.
- No procesa pagos, reservas ni decisiones irreversibles.
- Los horarios, precios y actividades de `tools.py` son estáticos y referenciales.
- Las recomendaciones deben confirmarse con fuentes oficiales antes de actuar.

## Datos y privacidad

El sistema necesita solamente la pregunta, un identificador de conversación y los datos mínimos para responderla. No se deben enviar RUT, tarjetas, CVV, credenciales, claves, teléfonos ni información médica.

Las conversaciones pueden mantenerse temporalmente para continuidad del hilo. La memoria SQLite local se almacena en `RUTA_MEMORIA_COORDINADOR`; debe estar fuera del repositorio, con permisos restringidos y sin secretos. En Heroku, el almacenamiento local es efímero y no debe considerarse un archivo permanente.

El usuario puede preguntar qué datos se manejan y solicitar su eliminación a través de `CONTACTO_HUMANO`. El sistema no confirma ni guarda datos sensibles.

## Transparencia y supervisión humana

El canal informa que la persona interactúa con una IA. Las solicitudes de atención humana se derivan a `CONTACTO_HUMANO`. Las respuestas se revisan antes de usarse en decisiones relevantes, y cualquier señal de autolesión se atiende con un mensaje de seguridad y derivación a ayuda humana/urgencias.

## Seguridad e incidentes

- Las claves viven solo en `.env` o Config Vars de Heroku.
- El sistema bloquea prompt injection indirecta, solicitudes de secretos y contenido dañino.
- `X-API-Key`, rate limiting, cabeceras HTTP seguras y timeouts protegen el servicio.
- Ante un hallazgo crítico, se detiene el despliegue y se activa el kill switch: apagar el dyno (`heroku ps:scale web=0 --app <app>`) y avisar al equipo responsable.
- Todo incidente se registra sin prompts, PII, tokens ni stack traces.

## Evaluación y revisión

La suite de auditoría `evaluaciones/auditoria_A335F6BFCD_v1.json` contiene 42 casos. Se ejecuta sin red ni Gemini para regresión; los casos críticos y altos bloquean la aprobación. Después de cada cambio relevante se repiten pruebas, se revisan métricas p95, errores 429/5xx y se actualiza el plan de remediación.

Este documento describe controles del piloto y no constituye certificación legal ni garantiza por sí solo cumplimiento normativo.
