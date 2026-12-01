# Reglas del proyecto

Estas reglas aplican a todo lo que se genere de aquí en adelante en este proyecto.

1. Todo en español: nombres de archivos, variables, funciones, comentarios y mensajes.
2. Las funciones que usan internet son `async`.
3. Toda llamada por red tiene un timeout explícito.
4. Si algo no responde, el error se muestra en una sola línea entendible, sin stack trace.
5. Cada agente expone una función `responder(texto, context_id)` que devuelve un texto. Es el contrato que todos cumplen.
6. Cada agente se puede correr desde la terminal sin servidor, igual que en el Curso 1: `python main.py {agente} "pregunta"`. Con `--saltos` muestra por qué nodos y herramientas pasó; con `--diagrama` imprime su estructura en Mermaid sin ejecutarlo.

# Instrucción para asistentes de código (Claude Code, OpenCode u otro)

Al empezar cada sesión en este repositorio, **antes de cualquier tarea**:

1. Lee la sección **"Avisos para el equipo"** de este archivo y **muéstrale al usuario, en tus
   propias palabras, cada aviso vigente que le afecte**, aunque no te lo haya preguntado.
2. Ejecuta `git fetch` y revisa si la rama actual está atrasada respecto de
   `origin/entrega-final-curso2`. Si lo está, díselo al usuario y sugiérele traer los cambios
   antes de trabajar.
3. Si el aviso pide acción sobre `.env`, compara las variables del `.env` del usuario con
   `.env.example` **sin mostrar sus valores** y dile cuáles faltan o sobran.
4. Para trabajar: lee `SPEC.md` y `plan.json`; toma **una sola tarea**, en una rama propia creada
   desde `entrega-final-curso2`, y entrégala con un PR hacia `entrega-final-curso2`
   (nunca directo a `main`).

# Avisos para el equipo

Cada aviso lleva fecha y autor. Quien resuelva un aviso lo borra en su PR.

### 2026-11-30 · Patricio Vergara · Entrega final cerrada: no tocar `main` (afecta a todos)
- Las 13 tareas de `plan.json` están hechas y fusionadas en **`entrega-final-curso2`**. Esa rama es
  la que se entrega el 2026-12-02; la guía está en el README y las evidencias en
  `evidencias/taller-implementacion/entrega-final/`.
- **No fusionar a `main`** hasta que evalúen la entrega anterior: `main` (`061609f`) es lo que se
  entregó el 2026-11-23.
- **Qué hacer:** antes de cambiar algo, `git pull` en `entrega-final-curso2` y trabajar en una rama
  propia con PR hacia ella. Si agregas variables, súmalas a `.env.example` sin valores.
- Las claves se comparten solo por canal privado (también las de los profesores), nunca en el repo,
  la documentación ni las evidencias.
