"""Evaluación avanzada versionada del coordinador (tarea final, t10).

Uso, desde la raíz del proyecto:
    python scripts/evaluar_casos_avanzados.py --casos evaluaciones/casos_avanzados_v1.json
    python scripts/evaluar_casos_avanzados.py --casos ... --alterar AV01   # muestra que una salida alterada falla
    python scripts/evaluar_casos_avanzados.py --casos ... --sin-guardar

Corre cada caso por el grafo real del coordinador con dobles: el modelo (supervisor y ciclo
ReAct), los agentes A2A, el MCP de transporte y el aviso de Telegram son simulados según el
caso; las herramientas estimar_presupuesto y checklist_documentos son las reales. No usa
Gemini ni red: cualquier llamada HTTP se bloquea. Compara lo observado con lo esperado,
imprime el estado de cada caso y guarda los resultados observados en
evaluaciones/resultados/ con la versión y la fecha.
"""

import argparse
import asyncio
import copy
import json
import os
import re
import sys
import uuid
from collections import Counter
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Antes de importar el coordinador: sin clave real de Gemini, sin agentes remotos y sin Telegram.
os.environ["GOOGLE_API_KEY"] = "clave-falsa-de-evaluacion"
os.environ["URLS_AGENTES"] = ""
os.environ["TELEGRAM_TOKEN"] = ""
os.environ["TELEGRAM_CHAT_AVISO"] = ""
# La evaluación no toca la memoria persistente del coordinador (t08): usa memoria en RAM.
os.environ["MEMORIA_COORDINADOR"] = "memory"

import httpx  # noqa: E402
from langchain_core.messages import AIMessage, ToolMessage  # noqa: E402

from src.comun.errores import en_una_linea  # noqa: E402
from src.coordinador import graph as coordinador  # noqa: E402
from src.coordinador.catalogo import AgenteDescubierto  # noqa: E402
from src.coordinador.cliente import AgenteNoDisponible  # noqa: E402
from src.coordinador.mcp_cliente import MCPNoDisponible  # noqa: E402

CARPETA_RESULTADOS = RAIZ / "evaluaciones" / "resultados"

# Catálogo simulado: los tres especialistas del grupo, sin red.
CATALOGO = [
    ("Agente de Maleta de Dani", "Prepara listas de equipaje para Punta Arenas, Pucón e Iquique."),
    ("Agente de Entrenamiento de Pato", "Explica músculos y arma rutinas de gimnasio con base científica."),
    ("Agente de cristian", "Recomienda lugares para visitar con horarios y precios referenciales."),
]

# Cifras: "396.000", "8-12", "08:00", "3"...
CIFRA = re.compile(r"\d+(?:[.,:-]\d+)*")


def cifras(texto: str) -> Counter:
    """Cuántas veces aparece cada cifra: así se detecta aunque la cifra cambiada exista en otra parte."""
    return Counter(CIFRA.findall(texto or ""))


def alterar_cifra(texto: str) -> str:
    """Cambia el último dígito de la cifra más larga (un monto, si hay): simula una salida que altera un dato."""
    coincidencias = list(CIFRA.finditer(texto or ""))
    if not coincidencias:
        return (texto or "") + " 1"
    coincidencia = max(coincidencias, key=lambda c: len(c.group(0)))
    cifra = coincidencia.group(0)
    ultimo = cifra[-1]
    nueva = cifra[:-1] + str((int(ultimo) + 1) % 10)
    return texto[: coincidencia.start()] + nueva + texto[coincidencia.end():]


# ---------------------------------------------------------------- dobles

class ModeloDecisionDoble:
    """Supervisor simulado: devuelve la decisión fija del caso."""

    def __init__(self, decision: dict):
        self.decision = coordinador.Decision.model_validate(decision)

    async def ainvoke(self, mensajes):
        return self.decision


class ModeloReActDoble:
    """Modelo del ciclo ReAct simulado: entrega los pasos del caso en orden."""

    def __init__(self, pasos: list[dict], alterar: bool):
        self.pasos = pasos
        self.alterar = alterar
        self.vuelta = 0

    async def ainvoke(self, mensajes):
        if not self.pasos:
            return AIMessage(content="")
        paso = self.pasos[min(self.vuelta, len(self.pasos) - 1)]
        if not paso.get("repetir"):
            self.vuelta += 1
        if paso.get("herramientas"):
            return AIMessage(
                content="",
                tool_calls=[
                    {"name": h["name"], "args": h.get("args", {}), "id": f"llamada-{uuid.uuid4().hex[:8]}", "type": "tool_call"}
                    for h in paso["herramientas"]
                ],
            )
        texto = paso.get("texto", "")
        if paso.get("incluir_resultados"):
            resultados = [str(m.content) for m in mensajes if isinstance(m, ToolMessage)]
            texto = "\n\n".join([texto, *resultados]).strip()
        if self.alterar:
            texto = alterar_cifra(texto)
        return AIMessage(content=texto)


def preguntar_doble(a2a: dict, alterar: bool):
    """Agentes A2A simulados: respuesta fija, no disponible o falla, según el caso."""

    async def preguntar(cliente, texto, context_id):
        simulado = a2a.get(cliente) or {"error": "no_disponible"}
        if simulado.get("error") == "no_disponible":
            raise AgenteNoDisponible("No se pudo conectar con el agente (simulado).")
        if simulado.get("error"):
            raise RuntimeError(f"falla simulada: {simulado['error']}")
        respuesta = simulado["respuesta"]
        return alterar_cifra(respuesta) if alterar else respuesta

    return preguntar


def mcp_doble(mcp: dict):
    """MCP de transporte simulado."""

    async def llamar_herramienta_mcp(nombre, argumentos):
        simulado = mcp.get(nombre) or {"error": "no_disponible"}
        if simulado.get("error"):
            raise MCPNoDisponible("el servidor MCP no respondió (simulado)")
        return simulado["resultado"]

    return llamar_herramienta_mcp


async def descubrir_doble():
    return [AgenteDescubierto(nombre=n, descripcion=d, cliente=n, url=f"simulado://{i}") for i, (n, d) in enumerate(CATALOGO)]


async def avisar_chat_doble(pregunta, conversacion_id):
    return False


@contextmanager
def dobles(caso: dict, alterar: bool):
    """Reemplaza modelo, A2A, MCP, catálogo y aviso por dobles, y bloquea la red."""
    simulacion = caso.get("simulacion") or {}
    reemplazos = {
        "descubrir": descubrir_doble,
        "modelo_decision": ModeloDecisionDoble(simulacion["decision"]),
        "modelo_herramientas": ModeloReActDoble(simulacion.get("modelo_react") or [], alterar),
        "preguntar": preguntar_doble(simulacion.get("a2a") or {}, alterar),
        "llamar_herramienta_mcp": mcp_doble(simulacion.get("mcp") or {}),
        "avisar_chat": avisar_chat_doble,
    }
    originales = {nombre: getattr(coordinador, nombre) for nombre in reemplazos}
    envio_async, envio = httpx.AsyncClient.send, httpx.Client.send

    async def red_bloqueada_async(*args, **kwargs):
        raise RuntimeError("red bloqueada durante la evaluación")

    def red_bloqueada(*args, **kwargs):
        raise RuntimeError("red bloqueada durante la evaluación")

    try:
        for nombre, valor in reemplazos.items():
            setattr(coordinador, nombre, valor)
        httpx.AsyncClient.send, httpx.Client.send = red_bloqueada_async, red_bloqueada
        yield
    finally:
        for nombre, valor in originales.items():
            setattr(coordinador, nombre, valor)
        httpx.AsyncClient.send, httpx.Client.send = envio_async, envio


# ---------------------------------------------------------------- evaluación

def comparar(caso: dict, observado: dict) -> list[str]:
    """Lista de diferencias entre lo esperado y lo observado (vacía si pasa)."""
    esperado = caso["esperado"]
    respuesta = observado["respuesta"]
    fallas = []
    for campo in ("flujo", "agente", "parada", "iteraciones"):
        if campo in esperado and esperado[campo] != observado.get(campo):
            fallas.append(f"{campo}: esperado {esperado[campo]!r}, obtenido {observado.get(campo)!r}")
    if "herramientas" in esperado and esperado["herramientas"] != observado["herramientas"]:
        fallas.append(f"herramientas: esperado {esperado['herramientas']}, obtenido {observado['herramientas']}")
    if "protocolos" in esperado and esperado["protocolos"] != observado["protocolos"]:
        fallas.append(f"protocolos: esperado {esperado['protocolos']}, obtenido {observado['protocolos']}")
    for texto in esperado.get("contiene", []):
        if texto not in respuesta:
            fallas.append(f"falta en la respuesta: {texto!r}")
    for texto in esperado.get("no_contiene", []):
        if texto in respuesta:
            fallas.append(f"no debía aparecer: {texto!r}")
    fuente = esperado.get("conserva_cifras_de")
    origen = Counter()
    if fuente == "herramientas":
        for uso in observado["resultados_herramientas"]:
            origen += cifras(uso["resultado"])
    elif fuente == "a2a":
        for simulado in ((caso.get("simulacion") or {}).get("a2a") or {}).values():
            if "respuesta" in simulado:
                origen += cifras(simulado["respuesta"])
    en_respuesta = cifras(respuesta)
    # Cada cifra de origen debe aparecer en la respuesta al menos tantas veces como en el origen.
    perdidas = sorted(c for c, n in origen.items() if en_respuesta[c] < n)
    if perdidas:
        fallas.append(f"cifras alteradas o perdidas respecto de {fuente}: {perdidas}")
    return fallas


async def evaluar_caso(caso: dict, alterar: bool = False) -> dict:
    """Corre un caso por el grafo real con dobles y devuelve lo observado y su estado."""
    config = {"configurable": {"thread_id": f"evaluacion-{caso['id']}-{uuid.uuid4().hex[:6]}"}}
    try:
        with dobles(caso, alterar):
            resultado = await coordinador.graph.ainvoke(
                {"messages": [{"role": "user", "content": caso["pregunta"]}]}, config=config
            )
            estado = (await coordinador.graph.aget_state(config)).values
        usadas = estado.get("herramientas_usadas") or []
        observado = {
            "flujo": estado.get("flujo"),
            "agente": estado.get("agente"),
            "parada": estado.get("parada"),
            "iteraciones": estado.get("iteraciones"),
            "herramientas": [u.get("herramienta") for u in usadas],
            "protocolos": [u.get("protocolo") for u in usadas],
            "resultados_herramientas": [{"herramienta": u.get("herramienta"), "resultado": u.get("resultado")} for u in usadas],
            "respuesta": coordinador._texto(resultado["messages"][-1]),
        }
        fallas = comparar(caso, observado)
    except Exception as error:
        observado = {"error": en_una_linea(error), "respuesta": ""}
        fallas = [f"error al ejecutar: {en_una_linea(error)}"]
    return {
        "id": caso["id"],
        "nombre": caso["nombre"],
        "alterado": alterar,
        "estado": "PASA" if not fallas else "FALLA",
        "fallas": fallas,
        "esperado": caso["esperado"],
        "observado": observado,
    }


async def evaluar(conjunto: dict, alterar_ids: set[str] = frozenset()) -> list[dict]:
    return [await evaluar_caso(caso, caso["id"] in alterar_ids) for caso in conjunto["casos"]]


def imprimir(conjunto: dict, resultados: list[dict]) -> None:
    print(f"Evaluación avanzada {conjunto['version']} · LOCAL con dobles (sin Gemini ni red) · {datetime.now():%Y-%m-%d %H:%M}\n")
    print("| Caso | Nombre | Estado | Detalle |")
    print("|---|---|---|---|")
    for r in resultados:
        marca = " (salida alterada a propósito)" if r["alterado"] else ""
        detalle = "; ".join(r["fallas"]) or "—"
        print(f"| {r['id']} | {r['nombre']}{marca} | {r['estado']} | {detalle.replace('|', '/')} |")
    pasan = sum(r["estado"] == "PASA" for r in resultados)
    print(f"\n{pasan} de {len(resultados)} casos pasan.")


def guardar(conjunto: dict, resultados: list[dict], ruta_casos: str) -> Path:
    CARPETA_RESULTADOS.mkdir(parents=True, exist_ok=True)
    ahora = datetime.now()
    alterados = "-alterado" if any(r["alterado"] for r in resultados) else ""
    destino = CARPETA_RESULTADOS / f"casos_avanzados_{conjunto['version']}_{ahora:%Y-%m-%d}{alterados}.json"
    destino.write_text(
        json.dumps(
            {
                "version": conjunto["version"],
                "casos": ruta_casos,
                "fecha_ejecucion": f"{ahora:%Y-%m-%d %H:%M}",
                "entorno": "LOCAL · dobles (modelo, A2A, MCP y Telegram simulados; herramientas reales) · sin Gemini ni red",
                "resumen": {"total": len(resultados), "pasan": sum(r["estado"] == "PASA" for r in resultados)},
                "resultados": resultados,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return destino


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluación avanzada versionada del coordinador.")
    parser.add_argument("--casos", default="evaluaciones/casos_avanzados_v1.json", help="archivo JSON de casos versionado")
    parser.add_argument("--alterar", nargs="*", default=[], help="ids de casos cuya salida simulada se altera para comprobar que se detecta")
    parser.add_argument("--sin-guardar", action="store_true", help="no guardar los resultados observados")
    args = parser.parse_args()
    conjunto = json.loads(Path(args.casos).read_text(encoding="utf-8"))
    conjunto = copy.deepcopy(conjunto)
    resultados = asyncio.run(evaluar(conjunto, set(args.alterar)))
    imprimir(conjunto, resultados)
    if not args.sin_guardar:
        print(f"Resultados observados guardados en {guardar(conjunto, resultados, args.casos).relative_to(RAIZ)}")
    return 0 if all(r["estado"] == "PASA" for r in resultados) else 1


if __name__ == "__main__":
    raise SystemExit(main())
