# Delegación A2A obligatoria · LOCAL · 2026-11-29

Pauta: el agente principal encarga una tarea al especialista por A2A, recibe su respuesta y la usa
en el resultado final.

| Dato | Resultado |
|---|---|
| Entorno y fecha | LOCAL · 2026-11-29 |
| Solicitud | “¿Qué llevo en la maleta para Pucón 3 días en invierno?” |
| Esperado | El coordinador elige Maleta, envía el encargo por A2A y usa la respuesta del especialista en su respuesta final. |
| Obtenido | El coordinador eligió al Agente de Maleta de Dani; este devolvió una lista de equipaje y el coordinador la mostró en la salida final. |
| Observaciones | Ejecución con agentes locales de prueba. No se registran claves ni identificadores privados. |

## Registro de la ejecución

```text
(venv-t01) PS C:\Agents\Projects\CursoUAI\TallerCurso2> python scripts/probar_traza_a2a_final.py "¿Qué llevo en la maleta para Pucón 3 días en invierno?"
Agente sumado al catálogo: Agente de Maleta de Dani (http://127.0.0.1:8003)
Agente sumado al catálogo: Agente de cristian (http://127.0.0.1:8004)
Agente sumado al catálogo: Agente de Entrenamiento de Pato (http://127.0.0.1:8005)
nodo: supervisor
  flujo elegido: delegar
  agente elegido: Agente de Maleta de Dani
    - Agente de Maleta de Dani recibe: ¿Qué llevo en la maleta para Pucón 3 días en invierno?
  motivo: La pregunta es sobre equipaje para Pucón en invierno, por lo que corresponde al agente de maletas.
nodo: agente_remoto
  respuesta A2A recibida y usada en la salida final:
    [Agente de Maleta de Dani] Aquí tienes la lista de equipaje para tu viaje a Pucón por 3 días en invierno:

**Ropa:**
- 4 × ropa interior
- 4 × calcetines
- 3 × primera capa térmica
- polar o suéter abrigado
- chaqueta impermeable
- pantalones cómodos
- gorro
- guantes

**Documentos:**
- documento de identidad
- reservas y pasajes descargados

**Tecnología:**
- teléfono y cargador
- batería externa

**Botiquín:**
- medicamentos personales
- artículos básicos de primeros auxilios

**No te olvides:**
- bolsa para ropa húmeda
- revisar documentos antes de salir
Motivo de selección: La pregunta es sobre equipaje para Pucón en invierno, por lo que corresponde al agente de maletas.
Saltos: 2
```
