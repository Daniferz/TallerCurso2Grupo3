# Plantilla n8n para los tres agentes

Importar:

```text
n8n/flujo_coordinador_tres_agentes.json
```

## Completar antes de ejecutar

En `Consultar coordinador Heroku`, reemplazar:

```text
https://COORDINADOR-HEROKU.example.com/chat
```

por la URL real del coordinador.

Crear una credencial **Header Auth** con:

```text
Nombre del encabezado: X-API-Key
Valor: CLAVE_COORDINADOR
```

No escribir la clave en el JSON ni en el repositorio.

## Flujo

```text
Webhook → Normalizar → Coordinador Heroku → Respuesta
                                      └── Error claro
```

El coordinador decide si la consulta corresponde a:

- Maleta de Dani.
- Actividad física de Pato.
- Sitios turísticos de Cristian.

El campo `conversacion_id` debe conservarse entre solicitudes para mantener
la memoria del hilo.
