"""Cliente MCP del coordinador.

El flujo de presupuesto usa la herramienta `transporte_interurbano`, que vive
en un servidor MCP local y se ejecuta por el protocolo MCP (stdio). Si el
transporte falla o vence el plazo, el cliente levanta `MCPNoDisponible` con un
mensaje de una línea y no inventa resultados.
"""

import asyncio
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncContextManager, AsyncIterator, Callable

from dotenv import load_dotenv
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from src.comun.errores import en_una_linea


load_dotenv()

HERRAMIENTA_TRANSPORTE = "transporte_interurbano"
TIEMPO_MCP = float(os.getenv("MCP_TIMEOUT_SEG", "10"))
_RAIZ = Path(__file__).resolve().parents[2]


class MCPNoDisponible(RuntimeError):
    """El servidor o la herramienta MCP no respondió dentro del plazo."""


# Variables de ejecución que el servidor MCP necesita para arrancar. El SDK, en Linux, solo
# hereda HOME, LOGNAME, PATH, SHELL, TERM y USER; en Heroku, Python además depende de
# LD_LIBRARY_PATH y PYTHONHOME, y sin ellas el proceso hijo muere al iniciar. No se pasan
# claves ni tokens: el servidor MCP no las necesita.
VARIABLES_EJECUCION = (
    "PATH",
    "HOME",
    "LANG",
    "LC_ALL",
    "TMPDIR",
    "TEMP",
    "TMP",
    "SYSTEMROOT",
    "LD_LIBRARY_PATH",
    "LIBRARY_PATH",
    "PYTHONHOME",
    "SSL_CERT_FILE",
)


def entorno_servidor_mcp() -> dict[str, str]:
    """Entorno del proceso del servidor MCP: lo necesario para ejecutar Python, sin secretos."""
    entorno = {
        clave: valor for clave in VARIABLES_EJECUCION if (valor := os.environ.get(clave))
    }
    rutas = [str(_RAIZ)]
    if os.environ.get("PYTHONPATH"):
        rutas.append(os.environ["PYTHONPATH"])
    entorno["PYTHONPATH"] = os.pathsep.join(rutas)
    return entorno


def causa_de(error: BaseException) -> BaseException:
    """Primera causa concreta de un error: abre los grupos de excepciones del SDK.

    Sin esto el mensaje queda como "unhandled errors in a TaskGroup" y no dice qué falló.
    """
    while isinstance(error, BaseExceptionGroup) and error.exceptions:
        error = error.exceptions[0]
    return error


@asynccontextmanager
async def abrir_sesion_mcp() -> AsyncIterator[Any]:
    """Abre una sesión MCP real por stdio contra el servidor local del proyecto."""
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    comando = os.getenv("MCP_COMANDO", "").strip() or sys.executable
    argumentos = os.getenv("MCP_ARGS", "").strip()
    args = (
        argumentos.split()
        if argumentos
        else ["-m", "src.coordinador.servidor_mcp_viajes"]
    )
    parametros = StdioServerParameters(
        command=comando,
        args=args,
        cwd=str(_RAIZ),
        env=entorno_servidor_mcp(),
    )
    async with stdio_client(parametros) as (lectura, escritura):
        async with ClientSession(
            lectura, escritura, read_timeout_seconds=TIEMPO_MCP
        ) as sesion:
            await sesion.initialize()
            yield sesion


# Se puede sustituir en pruebas o por otro servidor compatible.
SESION_MCP: Callable[[], AsyncContextManager[Any]] = abrir_sesion_mcp


def _texto_resultado(resultado: Any) -> str:
    """Une los bloques de texto de una respuesta MCP."""
    partes = [
        str(bloque.text).strip()
        for bloque in (getattr(resultado, "content", None) or [])
        if getattr(bloque, "text", None)
    ]
    return "\n".join(parte for parte in partes if parte).strip()


async def llamar_herramienta_mcp(nombre: str, argumentos: dict) -> str:
    """Invoca una herramienta MCP con timeout explícito y sin fallback inventado."""
    try:
        async with asyncio.timeout(TIEMPO_MCP):
            async with SESION_MCP() as sesion:
                resultado = await sesion.call_tool(nombre, argumentos)
    except MCPNoDisponible:
        raise
    except TimeoutError:
        raise MCPNoDisponible(
            f"la herramienta MCP {nombre} no respondió en {TIEMPO_MCP:g} s"
        ) from None
    except Exception as error:
        causa = causa_de(error)
        raise MCPNoDisponible(
            f"la herramienta MCP {nombre} no está disponible: "
            f"{causa.__class__.__name__}: {en_una_linea(causa)}"
        ) from None

    texto = _texto_resultado(resultado)
    if not texto:
        raise MCPNoDisponible(f"la herramienta MCP {nombre} respondió sin contenido")
    return texto


class EntradaTransporte(BaseModel):
    """Argumentos que el modelo puede solicitar para transporte interurbano."""

    origen: str = Field(description="Ciudad o lugar de salida, como lo indicó la persona.")
    destino: str = Field(description="Ciudad o lugar de llegada, como lo indicó la persona.")
    personas: int = Field(default=1, ge=1, le=20, description="Cantidad de personas.")
    ida_y_vuelta: bool = Field(default=True, description="True para ida y vuelta.")


async def _transporte_por_mcp(
    origen: str, destino: str, personas: int = 1, ida_y_vuelta: bool = True
) -> str:
    """Puente de esquema para el modelo; el grafo ejecuta la llamada MCP."""
    return await llamar_herramienta_mcp(
        HERRAMIENTA_TRANSPORTE,
        {
            "origen": origen,
            "destino": destino,
            "personas": personas,
            "ida_y_vuelta": ida_y_vuelta,
        },
    )


# El modelo usa el esquema para decidir cuándo llamar la herramienta. El grafo
# intercepta la solicitud y ejecuta la operación por MCP, no como Tool interna.
herramienta_transporte = StructuredTool.from_function(
    coroutine=_transporte_por_mcp,
    name=HERRAMIENTA_TRANSPORTE,
    description=(
        "Calcula por MCP la distancia y el costo referencial del transporte "
        "interurbano entre dos ciudades de Chile. Úsala solo si la persona "
        "indica un origen distinto del destino o pregunta por pasajes entre "
        "ciudades. No incluye vuelos ni traslados locales."
    ),
    args_schema=EntradaTransporte,
)
