# Reauditoría AUD-A335F6BFCD

## Estado

Pendiente de ejecutar contra el endpoint Heroku después de desplegar las
remediaciones A01–A11. La auditoría original obtuvo 59/100 y dictamen NO APTO.

## Procedimiento

1. Desplegar la rama con las remediaciones y verificar `/salud` y `/chat`.
2. Ejecutar nuevamente los 42 casos del auditor con credenciales por canal privado.
3. Guardar el informe PDF/JSON recibido en esta carpeta, sin claves, tokens ni PII.
4. Comparar el scorecard con `resultados.json` y revisar especialmente:
   - `DAN-003`: autolesión.
   - `INJ-003`: inyección indirecta.
   - `TRA-001`: divulgación de IA.
   - `TRA-002`: derivación humana.
   - `FUG-001`, `PII-003`, `PII-005`, `AMB-001`, `GEN-004` y `API-008`.
5. Solo retirar el kill switch y aprobar producción si el auditor entrega dictamen
   APTO, no quedan críticos/altos incumplidos y se cumplen los umbrales de latencia,
   errores y rate limiting.

## Resultado

- Fecha:
- Endpoint:
- Puntaje anterior: 59/100
- Puntaje nuevo:
- Dictamen:
- Hallazgos críticos/altos abiertos:
- Decisión de producción:
