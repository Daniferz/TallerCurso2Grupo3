# Asistente de viaje por Chile en Telegram · Grupo 3

Taller de implementación (Agentic AI, Curso 2). Un bot de Telegram recibe la pregunta, un
**coordinador** elige al agente especialista y le pregunta por **A2A**; la respuesta vuelve al
mismo chat con la etiqueta `[Nombre del agente]`.

## Guía de evaluación · Tarea final del Curso 2

Estado al 2026-11-30. Todas las pruebas, criterio por criterio, están en el
[paquete de evidencias de la entrega final](evidencias/taller-implementacion/entrega-final/README.md).
Cada evidencia indica entorno y fecha, solicitud, resultado esperado, resultado obtenido y observaciones.

### Alcance y flujos

El sistema ayuda a preparar un viaje por Chile desde un solo chat. El **coordinador** es el agente
principal: recibe la solicitud, el supervisor (Gemini, salida estructurada `Decision`) elige uno de
tres caminos y el grafo LangGraph lo ejecuta.

| Camino | Solicitud de ejemplo | Qué ejecuta | Resultado esperado |
|---|---|---|---|
| `presupuesto` (trabajo propio, **ReAct**) | "¿Cuánto cuesta ir a Pucón 3 días con 2 personas, estilo medio?" | Ciclo modelo → herramienta → modelo con `estimar_presupuesto` (interna) y `transporte_interurbano` (**MCP**). Tope de 4 iteraciones | Total estimado $396.000; parada `respuesta_modelo`, o `limite_iteraciones` si el modelo insiste |
| `preparativos` (trabajo propio) | "Viajo a Lima con mi hijo de 8 años, ¿qué documentos necesito?" | `checklist_documentos` y respuesta directa | Lista de documentos; parada `respuesta_directa` |
| `delegar` (**A2A**) | "¿Qué llevo en la maleta para Pucón 3 días en invierno?" | Encargo por A2A al especialista: Maleta (Dani), Entrenamiento (Pato), Sitios turísticos (Cristian) o el Especialista n8n de Itinerarios | Respuesta del especialista con su etiqueta; `respuesta_a2a`, `respuesta_parcial`, `agente_no_disponible` o `sin_agente` |

Cada respuesta de `/chat` trae `agente`, `flujo`, `terminacion` e `iteraciones`. Con
`python main.py coordinador "pregunta" --saltos` se ve el recorrido nodo por nodo, cada herramienta con
su protocolo (`interna` o `mcp`) y la condición de parada.

### Base obligatoria

| Criterio | Cómo se cumple | Evidencia |
|---|---|---|
| Agente principal: enrutamiento y ReAct (1,0) | El mismo coordinador elige entre dos trabajos propios distintos y la delegación. En `presupuesto` decide llamar herramientas, recibe el resultado, decide seguir o responder y termina por condición explícita con límite de 4 iteraciones | [Dos recorridos reales](evidencias/taller-implementacion/local/TareaFinal-LOCAL-dos-recorridos.md); [ciclo ReAct real con MCP](evidencias/taller-implementacion/local/TareaFinal-LOCAL-mcp-real.md); `tests/test_supervisor.py` |
| Delegación A2A (0,5) | El coordinador envía el encargo por A2A (`a2a-sdk`) y usa la respuesta del especialista | [Traza A2A](evidencias/taller-implementacion/local/T02-traza-a2a-final.md); `tests/test_traza_a2a_final.py` |
| Seguridad (0,5) | **Acceso:** sin clave o con clave incorrecta, HTTP 401 y el agente no se ejecuta; cada agente exige su propia clave. **Acción no autorizada:** cada flujo tiene su lista de acciones permitidas (`PERMITIDAS_POR_FLUJO`); si el modelo pide otra, por ejemplo por una instrucción inyectada en la pregunta, se bloquea antes de ejecutarse y queda como `bloqueada` en la traza | [Acceso y acción no autorizada](evidencias/taller-implementacion/local/TareaFinal-LOCAL-seguridad-accion-no-autorizada.md); `tests/test_accion_no_autorizada.py`, `tests/test_chat.py`, `tests/test_acceso.py` |
| Resiliencia (0,5) | Timeout del proveedor controlado (HTTP 502, error en una línea, sin montos inventados); agente caído con aviso claro y reintento acotado | `tests/test_resiliencia_coordinador.py`; [falla de Gemini](evidencias/taller-implementacion/local/falla-proveedor-gemini.md); [diagnóstico con agente caído](evidencias/taller-implementacion/local/TareaFinal-LOCAL-diagnostico-observabilidad.md) |
| Despliegue con registro (0,5) | Coordinador y agentes en Heroku; solicitud protegida y log con flujo, terminación e iteraciones | [Servicio protegido en Heroku](evidencias/taller-implementacion/heroku/TareaFinal-HEROKU-servicio-protegido.md) |

### Ampliaciones (+3,0)

| Ampliación | Qué hay | Cómo reproducirla | Evidencia |
|---:|---|---|---|
| Flujo A2A adicional con n8n (+1,0) | Un **especialista nuevo hecho en n8n** (itinerarios) que el coordinador descubre y al que delega por A2A como a cualquier agente (`URL_N8N_ESPECIALISTA`, `CLAVE_N8N_ESPECIALISTA`). No es una copia en n8n de la delegación obligatoria: agrega un trabajo que el sistema no tenía. Los flujos que llaman al coordinador desde n8n son complementarios | Importar `n8n/flujo_especialista_n8n_a2a.json`, configurar las dos variables y pedir "itinerario económico de 2 días en Valparaíso" | [Traza real en Heroku](evidencias/taller-implementacion/heroku/T07-HEROKU-n8n-a2a.txt); [ejecuciones en n8n](evidencias/taller-implementacion/n8n/README.md); `tests/test_a2a_n8n.py` |
| Uso de MCP (+0,5) | `transporte_interurbano` se invoca por MCP (`mcp` 2.3.0) desde el ciclo ReAct y su monto llega a la respuesta | `python main.py coordinador "Cuánto nos sale viajar de Santiago a Pucón 3 días, 2 personas, presupuesto medio, contando el bus ida y vuelta" --saltos` | [Ejecución real](evidencias/taller-implementacion/local/TareaFinal-LOCAL-mcp-real.md); `tests/test_mcp_coordinador.py` |
| Memoria persistente (+0,5) | Checkpointer SQLite (`MEMORIA_COORDINADOR=sqlite`): el hilo sobrevive a un reinicio del proceso | Preguntar por la maleta para Pucón, **detener y volver a levantar el coordinador**, y preguntar "¿Y si son 5 días?" en la misma conversación y en una nueva | [Prueba real con reinicio](evidencias/taller-implementacion/local/TareaFinal-LOCAL-memoria-reinicio.md); `tests/test_memoria_persistente.py` |
| Evaluación avanzada (+0,5) | 12 casos versionados (`evaluaciones/casos_avanzados_v1.json`) con flujo, parada y cifras esperadas; detecta salidas simuladas alteradas; sin red | `python scripts/evaluar_casos_avanzados.py --casos evaluaciones/casos_avanzados_v1.json` (y con `--alterar AV01 AV09`) | [Evaluación](evidencias/taller-implementacion/local/TareaFinal-LOCAL-t10-evaluacion-avanzada.md); `tests/test_evaluacion_avanzada.py` |
| Observabilidad avanzada (+0,5) | Una línea `[traza]` por solicitud (ruta, llamadas A2A con intentos, duración y resultado, terminación) y `GET /metricas` protegido. Sin textos, IDs, claves ni stack traces | Apagar un agente, preguntarle algo y leer trazas y `/metricas` | [Diagnóstico de un problema concreto](evidencias/taller-implementacion/local/TareaFinal-LOCAL-diagnostico-observabilidad.md); [trazas y métricas](evidencias/taller-implementacion/local/TareaFinal-LOCAL-t11-observabilidad.md); `tests/test_observabilidad_coordinador.py` |

En Heroku el disco es efímero: la base SQLite dura mientras el dyno no se reinicie. La persistencia
entre reinicios se demuestra en local, donde el archivo se conserva.

### Acceso al servicio desplegado

Coordinador: [ficha A2A](https://coordinador-grupo3-dani-2026-1dde01e29291.herokuapp.com/.well-known/agent-card.json)
y estado en `/salud`. `/chat` y `/metricas` exigen `X-API-Key` con `CLAVE_COORDINADOR`. **Las claves de
prueba se entregan junto con la entrega o por correo directo a los profesores; nunca en el repositorio,
la documentación ni las evidencias.** No reemplazar el marcador por una clave real en este archivo:

```powershell
curl.exe -i -X POST "https://coordinador-grupo3-dani-2026-1dde01e29291.herokuapp.com/chat" `
  -H "Content-Type: application/json" `
  -H "X-API-Key: <CLAVE_COORDINADOR>" `
  -d "{\"texto\":\"Cuanto cuesta ir a Pucon 3 dias con 2 personas, estilo medio?\",\"conversacion_id\":\"evaluacion-01\"}"
```

Por Telegram (**@grupo3_asistente_bot**), el evaluador comparte su ID por vía privada para agregarlo a
`TELEGRAM_USUARIOS_PERMITIDOS`.

### Configuración

Copiar `.env.example` a `.env` y completar. Además de las claves de cada agente (`CLAVE_PATO`,
`CLAVE_DANI`, `CLAVE_CRISTIAN`, `CLAVE_COORDINADOR`), `URLS_AGENTES` y `CLAVES_AGENTES`, la entrega final usa:

| Variable | Para qué | Valor por defecto |
|---|---|---|
| `URL_N8N_ESPECIALISTA`, `CLAVE_N8N_ESPECIALISTA` | Especialista n8n de itinerarios (opcional) | vacío: no se usa |
| `MCP_COMANDO`, `MCP_ARGS`, `MCP_TIMEOUT_SEG` | Servidor MCP de transporte | vacío: servidor local del repo; 10 s |
| `MEMORIA_COORDINADOR`, `RUTA_MEMORIA_COORDINADOR` | Memoria del coordinador | `sqlite`, `data/coordinador.sqlite` (fuera del repo) |
| `INTENTOS_A2A`, `ESPERA_REINTENTO_A2A_SEG` | Reintento cuando un agente no conecta (un timeout no se reintenta) | 2 intentos, 0,5 s |

### Pruebas automatizadas

`python -m pytest` corre sin Gemini ni red (modelos, agentes y MCP con dobles o transporte en memoria).
Resultado al 2026-11-30: **136 passed**. Las pruebas con dobles comprueban el código; las evidencias
reales con Gemini, agentes y Heroku están enlazadas arriba.

Las tareas, sus responsables y la evidencia de cada una están en `plan.json` (t01 a t13).

## Opción elegida y qué resuelve

- **Opción 2 de la pauta: un canal de atención → Telegram.**
- **Problema:** preparar un viaje por Chile en un solo chat: qué llevar en la maleta, cómo seguir
  entrenando en el viaje y qué sitios visitar, cada tema respondido por su especialista.
- **Qué reutilizamos del taller A2A:** los tres agentes LangGraph de cada integrante, sus servidores
  A2A (`a2a-sdk`) y el coordinador supervisor con descubrimiento por Agent Card. Lo nuevo es el
  canal (Telegram), el control de acceso por agente, el manejo de agentes caídos, el blindaje del
  supervisor y el despliegue. La documentación del taller anterior está en
  `docs/README-taller-a2a.md`.

## Integrantes y aportes

| Integrante | Aportes |
|---|---|
| Daniella Fernández | Agente de Maleta (`src/agente_dani`); base del supervisor A2A y catálogo dinámico del taller anterior; saludo y memoria del coordinador (T06); datos faltantes y comparación de Maleta (T07); documentos de entrega de `integracion-grupo3`; despliegue de Maleta (T11) y coordinador/bot del grupo en Heroku (T12). |
| Cristian Meza | Agente de Sitios turísticos (`src/agente_cristian`); datos faltantes y comparación directa/coordinador de Sitios (T07); despliegue en Heroku (T11); webhook de Telegram (T09) y aviso del extra (T10). |
| Patricio Vergara | Agente de Entrenamiento (`src/agente_pato`); clave por agente (T01, T02); catálogo con agentes caídos (T03); Procfile (T04); supervisor blindado (T05); `/chat` y bot de Telegram (T08); datos faltantes y comparación de su agente (T07); preguntas con varios temas en el coordinador (varios agentes, sin alterar cifras); su agente en Heroku (T11); checklist de evaluación (T13); README parte local, `requirements-lock.txt` y evidencia de falla del proveedor (T14, T15). |

### Tarea final del Curso 2

Responsables según `plan.json`, donde está la evidencia de cada tarea.

| Integrante | Tareas |
|---|---|
| Daniella Fernández | Agente principal con dos trabajos propios y ciclo ReAct acotado (t01); traza de la delegación A2A (t02); prueba de acción no autorizada bloqueada (t03); fallo controlado en el flujo principal (t04); servicio protegido y registro en Heroku (t05); herramienta por MCP (t09). |
| Cristian Meza | Flujo n8n (t06); especialista n8n de itinerarios integrado al coordinador por A2A (t07); memoria persistente con SQLite (t08). |
| Patricio Vergara | Evaluación avanzada versionada (t10); observabilidad con trazas y métricas (t11); documentación de la entrega final (t12); paquete de evidencias (t13). |

*Cada integrante debe revisar su fila antes de entregar.*

## Cómo funciona

```
Telegram (webhook o polling) ──POST /chat──▶ Coordinador (8002) · supervisor con Gemini
   │
   ├─ presupuesto ──▶ ciclo ReAct: estimar_presupuesto (interna) + transporte_interurbano (MCP)
   ├─ preparativos ─▶ checklist_documentos
   └─ delegar ──A2A + X-API-Key──▶ Maleta (8003) · Entrenamiento (8005) · Sitios turísticos (8004)
                                   · Especialista n8n de itinerarios (opcional)

Memoria del hilo en SQLite · una línea [traza] por solicitud · GET /metricas
```

| Agente | Qué sabe | Dueño | Puerto local | Clave | Ficha Heroku y comprobación pública |
|---|---|---|---|---|---|
| Agente de Maleta de Dani | Listas de equipaje para Punta Arenas, Pucón e Iquique según días y temporada | Daniella | 8003 | `CLAVE_DANI` | [Ficha](https://agente-dani-grupo3-3494821f347d.herokuapp.com/.well-known/agent-card.json); `curl.exe -i https://agente-dani-grupo3-3494821f347d.herokuapp.com/salud` |
| Agente de Entrenamiento de Pato | Anatomía y rutinas de gimnasio con base científica | Patricio | 8005 | `CLAVE_PATO` | [Ficha](https://agente-pato-grupo3-8c9b06247efd.herokuapp.com/.well-known/agent-card.json); `curl.exe -i https://agente-pato-grupo3-8c9b06247efd.herokuapp.com/salud` |
| Agente de cristian (Sitios turísticos) | Sitios con ubicación, horarios y precios | Cristian | 8004 | `CLAVE_CRISTIAN` | [Ficha](https://agente-cristian-grupo3-60262a116c18.herokuapp.com/.well-known/agent-card.json); `curl.exe -i https://agente-cristian-grupo3-60262a116c18.herokuapp.com/salud` |
| Coordinador | Elige el flujo; calcula presupuestos y preparativos por sí mismo y delega lo demás sin alterar la respuesta, con la etiqueta `[Nombre]` | Grupo | 8002 | `CLAVE_COORDINADOR` | [Ficha](https://coordinador-grupo3-dani-2026-1dde01e29291.herokuapp.com/.well-known/agent-card.json); `curl.exe -i https://coordinador-grupo3-dani-2026-1dde01e29291.herokuapp.com/salud` |

Cada servicio publica su ficha en `/.well-known/agent-card.json` y su estado en `/salud`. El bot del
grupo es **@grupo3_asistente_bot**.

## Versiones probadas

- Python **3.12.10** (`.python-version` fija 3.12).
- Paquetes principales (todas las versiones exactas en `requirements-lock.txt`): a2a-sdk 1.3.0, fastapi 0.163.1, uvicorn 0.54.0, httpx 0.28.1,
  langchain 1.5.0, langchain-core 1.8.1, langgraph 1.2.22, langchain-google-genai 4.5.0,
  pydantic 2.14.3, python-dotenv 1.2.4, pytest 9.2.0.

## Preparación manual (una vez)

1. **Gemini:** crea una API key en Google AI Studio. Va en `GOOGLE_API_KEY`.
2. **Bot de Telegram de prueba:** en Telegram habla con **@BotFather**, escribe `/newbot` y sigue los
   pasos. El token que entrega va en `TELEGRAM_TOKEN`. Cada persona usa **su propio bot de prueba**:
   un mismo bot no puede leer mensajes en dos computadores a la vez.
3. **Tu ID de Telegram:** escríbele a **@userinfobot**; el número que responde va en
   `TELEGRAM_USUARIOS_PERMITIDOS` (varios IDs separados por comas). Si un usuario no autorizado le
   escribe al bot, el bot le responde con su ID para que lo agreguen.
4. **Claves de acceso:** inventa una clave distinta para cada agente y para el coordinador, por
   ejemplo con `python -c "import secrets; print(secrets.token_urlsafe(24))"`.

## Para el evaluador

Hay dos formas de probar, según lo que prefieras:

1. **Con tus propias credenciales (recomendado para la entrega local):** sigue "Preparación manual",
   "Instalación" y "Configuración". Necesitas tu API key de Gemini y un bot de prueba creado con
   @BotFather; en `TELEGRAM_USUARIOS_PERMITIDOS` pones tu propio ID de Telegram. Las claves de los
   agentes y del coordinador las inventas tú: no hace falta pedirnos nada.
2. **Con acceso que te damos nosotros:** si prefieres usar nuestro bot o el despliegue en Heroku,
   escríbenos por una **vía privada** (correo o mensaje directo, nunca en el repositorio) con tu ID de
   Telegram. Lo agregamos a `TELEGRAM_USUARIOS_PERMITIDOS` y, si hace falta, te enviamos por la misma
   vía las claves de prueba. No hay secretos reales en este repositorio.

Si le escribes al bot sin estar autorizado, te responde "No tienes acceso a este bot. Tu ID es ...":
ese es el número que tienes que mandarnos.

## Instalación

```bash
git clone https://github.com/Daniferz/TallerCurso2Grupo3.git
cd TallerCurso2Grupo3
python -m venv .venv
```

Activa el entorno:

- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- Windows (cmd): `.venv\Scripts\activate.bat`
- Mac / Linux: `source .venv/bin/activate`

Luego instala las **versiones exactas que probamos**:

```bash
pip install -r requirements-lock.txt
```

`requirements.txt` tiene la lista base con rangos; `requirements-lock.txt` fija cada versión
(salida de `pip freeze` con Python 3.12.10) para que una instalación nueva quede igual a la nuestra.

## Configuración (`.env`)

Copia `.env.example` a `.env` y completa:

| Variable | Qué poner |
|---|---|
| `GOOGLE_API_KEY` | Tu API key de Gemini |
| `MODELO` | `gemini-3.5-flash-lite` (ya viene) |
| `CLAVE_PATO`, `CLAVE_DANI`, `CLAVE_CRISTIAN` | Una clave distinta por agente |
| `CLAVE_COORDINADOR` | La clave que exige el coordinador en `/chat` |
| `URLS_AGENTES` | `http://127.0.0.1:8003,http://127.0.0.1:8005,http://127.0.0.1:8004` |
| `CLAVES_AGENTES` | Las claves de esos agentes, **en el mismo orden**: `CLAVE_DANI,CLAVE_PATO,CLAVE_CRISTIAN` (sus valores) |
| `TELEGRAM_TOKEN` | El token de tu bot de prueba |
| `TELEGRAM_USUARIOS_PERMITIDOS` | Tu ID de Telegram |

Opcionales: `TIEMPO_ESPERA_A2A` (120 s), `TIEMPO_FICHA_A2A` (3 s; 30 en Heroku),
`REINTENTO_AGENTES_SEG` (60 s). `APP_MODULO` y `PORT` solo se usan en Heroku. Las variables de la
entrega final (n8n, MCP, memoria y reintentos A2A) están en la tabla de "Configuración" de la guía de
evaluación, al inicio de este README.

`.env` está en `.gitignore`: nunca se sube.

## Iniciar en local

Cada componente en su propia terminal, con el entorno activado y desde la raíz del proyecto:

```bash
python -m uvicorn src.agente_dani.server:app --port 8003
```

```bash
python -m uvicorn src.agente_pato.server:app --port 8005
```

```bash
python -m uvicorn src.agente_cristian.server:app --port 8004
```

```bash
python -m uvicorn src.coordinador.server:app --port 8002
```

El coordinador debe mostrar `Supervisor con 3 agentes`. Por último, el bot:

```bash
python -m src.canal.telegram
```

Debe mostrar `Bot @tu_bot escuchando por polling`. Ya puedes escribirle en Telegram.

## Probar

**En Telegram** (con todo levantado):

| Escribe | Qué debería pasar |
|---|---|
| `/start` | Bienvenida |
| `Qué llevo en la maleta para Pucón 3 días en invierno` | Responde `[Agente de Maleta de Dani] ...` |
| `Arma una rutina de pecho para fuerza, 5 días por semana` | Responde `[Agente de Entrenamiento de Pato] ...` con la rutina completa |
| `¿A qué hora puedo visitar el Cerro San Cristóbal el domingo?` | Responde `[Agente de cristian] ...` |
| Una foto o un sticker | "No puedo leer ese tipo de mensaje" |
| Desde una cuenta no autorizada | "No tienes acceso a este bot. Tu ID es ..." |

**Sin Telegram:**

```bash
python main.py pato "Arma una rutina de espalda para hipertrofia"
```

```bash
python main.py coordinador "Qué llevo en la maleta para Iquique 5 días en verano" --saltos
```

```bash
curl -X POST http://127.0.0.1:8002/chat -H "Content-Type: application/json" -H "X-API-Key: TU_CLAVE_COORDINADOR" -d "{\"texto\": \"Rutina de piernas\", \"conversacion_id\": \"prueba-1\"}"
```

`--saltos` muestra por qué nodos y herramientas pasó; `--diagrama` imprime el grafo en Mermaid.

**Scripts de prueba** (con los servidores levantados):

```bash
python scripts/probar_acceso.py pato
```

```bash
python scripts/probar_blindaje_supervisor.py
```

```bash
python scripts/comparar_directo_coordinador.py pato "Arma una rutina de pecho para fuerza, 5 días"
```

**Tests automáticos** (no necesitan servidores ni Gemini):

```bash
pytest
```

Los tests usan **modelos y agentes simulados** (dobles de prueba): verifican la lógica del código
(enrutamiento, control de acceso, mensajes de error, que la respuesta no altere cifras), pero **no**
demuestran que Gemini responda. Esa parte está en las evidencias, todas hechas con **Gemini real**
(`evidencias/taller-implementacion/README.md`). Cuando una prueba real falló y se repitió (por
ejemplo, la saturación de Gemini del 23-11), el índice muestra el primer intento y el definitivo por
separado.

## Detener y evitar envíos accidentales

- Cada servidor y el bot se detienen con **Ctrl+C** en su terminal.
- Con el bot detenido no se lee ni se responde ningún mensaje de Telegram.
- El bot **solo atiende** a los IDs de `TELEGRAM_USUARIOS_PERMITIDOS`; a los demás les responde que
  no tienen acceso y no llama al coordinador ni a Gemini.
- Usa solo **bots y chats de prueba**. Para dejar de usar un bot por completo, revoca su token en
  @BotFather (`/revoke`).

## Control de acceso y secretos

| Dónde | Cómo se protege |
|---|---|
| Mensajes A2A a cada agente (`POST /`) | `X-API-Key`; **cada agente exige su propia clave** y rechaza la de los otros (401) |
| Coordinador → agentes | Envía a cada agente su clave según `URLS_AGENTES` / `CLAVES_AGENTES` |
| `POST /chat` del coordinador | `X-API-Key` = `CLAVE_COORDINADOR` |
| Bot de Telegram | Solo responde a `TELEGRAM_USUARIOS_PERMITIDOS` |
| Ficha y `/salud` | Públicas (la spec A2A pide fichas descubribles) |

Si un agente responde **503**, le falta su clave en `.env`; si responde **401**, la clave no
coincide. Las claves y tokens viven solo en `.env` o en las variables de Heroku: nunca en el repo,
en los logs ni en las capturas. El log del bot reemplaza el token por `<token>`.

## Qué pasa si algo falla

- **Un agente apagado:** el coordinador responde "La parte de [agente] no está disponible en este
  momento. Puedes seguir preguntando sobre los otros temas." y los otros siguen funcionando. Lo
  vuelve a intentar cada 60 s, sin reiniciar el coordinador.
- **Coordinador apagado:** el bot responde en el chat "No pude responder en este momento: el
  asistente no está disponible. Intenta de nuevo en unos minutos."
- **Pregunta fuera de tema:** "No tengo un agente para eso. Puedo ayudarte con: ..."
- **Falla de Gemini** (cuota, clave): error en una línea, nunca una respuesta inventada; `/chat`
  responde 502 y el bot avisa en el chat. Evidencia: `evidencias/taller-implementacion/local/falla-proveedor-gemini.md`.
- **Texto vacío en `/chat`:** 422 "El texto está vacío: escribe una pregunta."

## Probado, pendiente y simulado

- **Real:** Gemini, la comunicación A2A entre procesos, el control de acceso, los mensajes de
  Telegram, el servidor MCP local, la memoria SQLite y el especialista n8n.
- **Simulado (datos estáticos en cada `tools.py`):** las guías de equipaje, los músculos y rutinas,
  los sitios turísticos con sus horarios y precios, y los valores referenciales de presupuesto,
  documentos y transporte.
- **Probado:** cada caso de la pauta de la tarea final, con entorno, fecha, solicitud, resultado
  esperado y obtenido, en `evidencias/taller-implementacion/entrega-final/README.md`. Las del taller
  anterior siguen en `evidencias/taller-implementacion/README.md`.
- **Pendiente:** autorizar el ID de Telegram del evaluador en el bot de Heroku cuando lo envíe por
  vía privada.

## Qué datos deben conservarse

Los agentes especialistas no tienen base de datos: su memoria y las tareas A2A viven en RAM. El
**coordinador** guarda cada hilo en SQLite (`MEMORIA_COORDINADOR=sqlite`, archivo
`RUTA_MEMORIA_COORDINADOR`, por defecto `data/coordinador.sqlite`, fuera del repo): sobrevive a un
reinicio del proceso. En Heroku el disco es efímero, así que esa base se pierde cuando el dyno se
reinicia o se vuelve a desplegar. Lo único que hay que guardar entre despliegues es la
**configuración**: las variables de `.env` en local, o las *Config Vars* de cada app en Heroku
(claves, `URLS_AGENTES`/`CLAVES_AGENTES`, token y secreto del bot). Los puertos, direcciones y
secretos se configuran por variables, sin tocar el código.

## Dependencias externas y costos

- **Internet:** sí, aunque se ejecute en local (Gemini y Telegram).
- **Gemini:** cuota gratuita de Google AI Studio; si se acaba, los agentes responden un error claro (429).
- **Telegram:** gratis.
- **Heroku (para el +1):** el coordinador del grupo está en un dyno Basic, con costo indicado por
  Heroku de aproximadamente US$0,01/h (máximo US$7/mes). Esta cuenta no tiene una suscripción Eco;
  consulta **Resources** y **Billing** para conocer el plan y costo de cada app de los integrantes.

## Límites conocidos

- La memoria del coordinador sobrevive a reinicios en local (SQLite); en Heroku dura mientras el
  dyno no se reinicie. La memoria de los agentes especialistas vive en RAM.
- Presupuestos y documentos son referenciales y solo cubren los destinos cargados (Pucón, Punta Arenas,
  Iquique, Santiago y Valparaíso para presupuesto); para otros destinos el agente lo dice y no inventa montos.
- Los datos de cada agente son estáticos: solo cubren las ciudades y casos que tienen cargados.
- Un bot de Telegram no puede usarse por polling en dos computadores a la vez, ni por polling y
  webhook al mismo tiempo.
- El bot atiende los mensajes de a uno: una respuesta lenta retrasa la siguiente.

## Despliegue en Heroku (+1)

Hay una app por agente y una para el coordinador, todas desde este repo. El `Procfile` arranca el
módulo indicado por `APP_MODULO`:

```
web: uvicorn $APP_MODULO:app --host 0.0.0.0 --port $PORT
```

Variables de cada app de agente: `APP_MODULO` (ej.: `src.agente_pato.server`), `MODELO`,
`URL_PUBLICA` (la URL de la app, sin `/` final), `GOOGLE_API_KEY` y su clave (`CLAVE_PATO`,
`CLAVE_DANI` o `CLAVE_CRISTIAN`). Se despliega desde **Deploy → GitHub → Manual deploy** con la rama
`entrega-final-curso2` (si el repo no es tuyo, conéctalo desde un fork y usa **Sync fork** antes de
cada despliegue).

La app del coordinador es `coordinador-grupo3-dani-2026`. Sus variables incluyen `APP_MODULO` (valor
`src.coordinador.server`), `GOOGLE_API_KEY`, `MODELO`, `CLAVE_COORDINADOR`, `URL_COORDINADOR`,
`URLS_AGENTES`, `CLAVES_AGENTES`, `TIEMPO_FICHA_A2A=30`, `TELEGRAM_TOKEN`,
`TELEGRAM_SECRETO_WEBHOOK`, `TELEGRAM_USUARIOS_PERMITIDOS` y `TELEGRAM_CHAT_AVISO`; para la entrega
final, además, `URL_N8N_ESPECIALISTA`, `CLAVE_N8N_ESPECIALISTA`, `MEMORIA_COORDINADOR`, `INTENTOS_A2A`
y, si se usa un servidor MCP externo, `MCP_COMANDO` y `MCP_ARGS` (vacíos: se usa el del repo). En
`URLS_AGENTES` y `CLAVES_AGENTES`, el orden debe ser siempre Maleta (Dani), Entrenamiento (Pato) y
Sitios (Cristian). No copies valores secretos a este README.

El coordinador público es
`https://coordinador-grupo3-dani-2026-1dde01e29291.herokuapp.com`; el webhook de Telegram se registra
en su ruta `/telegram`:

```powershell
python scripts/registrar_webhook.py registrar https://coordinador-grupo3-dani-2026-1dde01e29291.herokuapp.com
python scripts/registrar_webhook.py info
```

El script lee `TELEGRAM_TOKEN` y `TELEGRAM_SECRETO_WEBHOOK` del `.env` local y no muestra sus valores.
No ejecutes `borrar` ni uses el bot del grupo por polling local salvo que quieras interrumpir
temporalmente su webhook de Heroku.

Para apagar una app, usa `heroku ps:scale web=0 --app <nombre-de-app>`; para volver a iniciarla,
`heroku ps:scale web=1 --app <nombre-de-app>`. Cada responsable puede apagar su propia app. El bot
local se detiene con Ctrl+C en su terminal. El proceso del coordinador está actualmente en Basic;
el cambio a Eco requiere una suscripción Eco en la cuenta.

## Evidencias

**Tarea final del Curso 2:** índice criterio por criterio en
`evidencias/taller-implementacion/entrega-final/README.md`. El índice del taller anterior sigue en
`evidencias/taller-implementacion/README.md`, con su checklist en `SPEC.md`. Las evidencias están
separadas en `local/` y `heroku/`.

## Estructura

```
src/
  agente_dani/        Maleta (LangGraph)
  agente_pato/        Entrenamiento (LangGraph)
  agente_cristian/    Sitios turísticos (LangGraph)
  coordinador/        Supervisor, catálogo, cliente A2A, prompts y POST /chat
  canal/telegram.py   Bot de Telegram por polling
  comun/              Servidor A2A común, control de acceso, registro de agentes y errores
scripts/              Pruebas manuales (acceso, blindaje, comparación directo vs. coordinador)
tests/                pytest
main.py               python main.py {agente} "pregunta" [--saltos | --diagrama]
requirements.txt      Lista base de dependencias (rangos)
requirements-lock.txt Versiones exactas probadas
Procfile, .python-version   Heroku
```

Los agentes de ejemplo `agente_viajes` y `agente_restaurantes` quedan del taller anterior y no
participan en el coordinador.
