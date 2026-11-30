# Tarea final · Memoria persistente · Prueba real reiniciando el coordinador · LOCAL · 2026-11-30

Complementa `tests/test_memoria_persistente.py` (t08) con el coordinador real: se corta el proceso del
coordinador a mitad de una conversación y, al levantarlo de nuevo, retoma el mismo hilo desde SQLite.

| Dato | Registro |
|---|---|
| Entorno y fecha | LOCAL · 2026-11-30 · 3 agentes y coordinador con Gemini real (`gemini-3.5-flash-lite`). Coordinador con `MEMORIA_COORDINADOR=sqlite` y `RUTA_MEMORIA_COORDINADOR` apuntando a un archivo temporal |
| Solicitud | 1) `POST /chat` "Qué llevo en la maleta para Pucón, 3 días en invierno" en la conversación `prueba-memoria-1`. 2) Se **termina el proceso del coordinador** (`taskkill /F`) y se levanta otro con el mismo archivo SQLite. 3) "¿Y si son 5 días?" en la **misma** conversación. 4) Control: "¿Y si son 5 días?" en una conversación **nueva** (`prueba-memoria-2`) |
| Resultado esperado | Tras el reinicio, la misma conversación usa el estado guardado para decidir (Maleta, Pucón, invierno, 5 días); la conversación nueva no tiene ese estado y no puede decidir |
| Resultado obtenido | 1) `respuesta_a2a` del Agente de Maleta (3 días). 2) Coordinador detenido: `GET /` sin respuesta (código 000); nuevo proceso con otro PID. 3) Misma conversación: el supervisor vuelve a elegir **Agente de Maleta de Dani** "usando el historial para completar los datos", con lista para **5 días en invierno** en Pucón. 4) Conversación nueva: `sin_agente`, "seguimiento incompleto y sin contexto suficiente" |
| Observaciones | La decisión de enrutamiento es del coordinador y cambia solo por el estado guardado: misma pregunta, distinto hilo, distinta decisión. SQLite quedó con 8 checkpoints de `prueba-memoria-1` y 4 de `prueba-memoria-2`. El archivo de memoria no se sube al repo (`data/` está en `.gitignore`). El agente de Maleta siguió encendido durante la prueba; lo que se reinició fue solo el coordinador |

```
# Proceso 1 del coordinador
POST /chat  conversación prueba-memoria-1  "Qué llevo en la maleta para Pucón, 3 días en invierno"
HTTP 200 | agente: Agente de Maleta de Dani | flujo: delegar | terminacion: respuesta_a2a
  "...lista de equipaje para tu viaje a Pucón por 3 días en invierno: 4 × ropa interior, 3 × primera capa térmica..."

# Se detiene el coordinador
taskkill /PID 38236 /F  ->  Correcto: se terminó el proceso con PID 38236.
GET http://127.0.0.1:8002/  ->  000 (no responde)

# Proceso 2 del coordinador (mismo archivo SQLite)
INFO: Started server process [31632]
POST /chat  conversación prueba-memoria-1  "¿Y si son 5 días?"
HTTP 200 | agente: Agente de Maleta de Dani | flujo: delegar | terminacion: respuesta_a2a
  "...lista de equipaje para tu viaje a Pucón por 5 días en invierno (como me dijiste): 6 × ropa interior, 5 × primera capa térmica..."
  Motivo de selección: La pregunta trata sobre equipaje y se deriva al agente correspondiente usando el historial para completar los datos.

# Control: conversación nueva, misma pregunta
POST /chat  conversación prueba-memoria-2  "¿Y si son 5 días?"
HTTP 200 | agente: ninguno | flujo: delegar | terminacion: sin_agente
  Motivo de selección: La pregunta es un seguimiento incompleto y sin contexto suficiente para derivar a ningún agente del catálogo.

# Trazas del proceso 2
[traza] {"conversacion": "c-717dc86b7b", "ruta": ["supervisor", "agente_remoto"], "flujo": "delegar", "llamadas_a2a": [{"agente": "Agente de Maleta de Dani", "intentos": 1, "duracion_ms": 1938, "resultado": "ok"}], "duracion_ms": 3407, "terminacion": "respuesta_a2a"}
[traza] {"conversacion": "c-c76b42a5ba", "ruta": ["supervisor", "sin_agente"], "flujo": "delegar", "llamadas_a2a": [], "duracion_ms": 1750, "terminacion": "sin_agente"}

# Checkpoints guardados en SQLite
[('prueba-memoria-1', 8), ('prueba-memoria-2', 4)]
```
