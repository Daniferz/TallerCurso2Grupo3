"""Observabilidad del coordinador (tarea final, t11).

Problema instrumentado: fallos y timeouts de las llamadas A2A a los especialistas. Por cada
solicitud se arma una traza con la ruta por el grafo, cada llamada A2A (agente, intentos,
duración y resultado) y la condición de terminación, y se emite en UNA línea:

    [traza] {"conversacion": "c-1a2b3c4d5e", "ruta": [...], "llamadas_a2a": [...], ...}

Además se acumulan métricas en memoria, que entrega GET /metricas (protegido con la clave
del coordinador).

Nunca se registran el texto de la pregunta o de la respuesta, el ID de la conversación
(se guarda un resumen de un solo sentido), claves, tokens, mensajes de error ni stack traces.
"""

import asyncio
import hashlib
import inspect
import json
import os
import time
from collections import Counter
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass, field

from src.comun.errores import categoria_error

from .cliente import AgenteSinConexion

# Reloj y espera reemplazables en las pruebas (reloj y fallo simulados).
reloj: Callable[[], float] = time.monotonic
dormir: Callable[[float], Awaitable[None]] = asyncio.sleep

# Reintento acotado: solo cuando el agente no conecta (falla rápida). Un timeout no se
# reintenta, para no duplicar una espera larga.
INTENTOS_A2A = max(1, int(os.getenv("INTENTOS_A2A", "2")))
ESPERA_REINTENTO_SEG = float(os.getenv("ESPERA_REINTENTO_A2A_SEG", "0.5"))

ETIQUETA = "[traza]"


def conversacion_segura(context_id: str) -> str:
    """Resumen de un solo sentido del ID de conversación (en Telegram es el ID del usuario)."""
    resumen = hashlib.sha256(str(context_id or "").encode("utf-8")).hexdigest()[:10]
    return f"c-{resumen}"


def _ms(segundos: float) -> int:
    return int(round(segundos * 1000))


@dataclass
class Traza:
    """Lo que se registra de una solicitud: sin textos, solo estructura y tiempos."""

    conversacion: str
    inicio: float
    ruta: list[str] = field(default_factory=list)
    llamadas_a2a: list[dict] = field(default_factory=list)


_traza_actual: ContextVar[Traza | None] = ContextVar("traza_coordinador", default=None)


def iniciar_traza(context_id: str):
    """Abre la traza de una solicitud; devuelve el token para cerrarla."""
    return _traza_actual.set(Traza(conversacion=conversacion_segura(context_id), inicio=reloj()))


def traza_actual() -> Traza | None:
    return _traza_actual.get()


def marcar_nodo(nombre: str) -> None:
    traza = traza_actual()
    if traza is not None:
        traza.ruta.append(nombre)


def nodo_observado(nombre: str, funcion: Callable) -> Callable:
    """Envuelve un nodo del grafo para anotar su paso en la ruta (respeta si recibe config)."""
    if "config" in inspect.signature(funcion).parameters:

        async def nodo_con_config(estado, config):
            marcar_nodo(nombre)
            resultado = funcion(estado, config)
            return await resultado if inspect.isawaitable(resultado) else resultado

        nodo_con_config.__name__ = funcion.__name__
        return nodo_con_config

    async def nodo(estado):
        marcar_nodo(nombre)
        resultado = funcion(estado)
        return await resultado if inspect.isawaitable(resultado) else resultado

    nodo.__name__ = funcion.__name__
    return nodo


# ---------------------------------------------------------------- métricas

_metricas: dict = {}


def reiniciar_metricas() -> None:
    _metricas.clear()
    _metricas.update(
        {
            "solicitudes": Counter(),
            "llamadas_a2a": Counter(),
            "intentos_a2a": 0,
            "reintentos_a2a": 0,
            "duracion_a2a_ms": {},
        }
    )


reiniciar_metricas()


def _registrar_llamada(agente: str, intentos: int, inicio: float, resultado: str) -> None:
    duracion = _ms(reloj() - inicio)
    llamada = {"agente": agente, "intentos": intentos, "duracion_ms": duracion, "resultado": resultado}
    traza = traza_actual()
    if traza is not None:
        traza.llamadas_a2a.append(llamada)
    _metricas["llamadas_a2a"][f"{agente} · {resultado}"] += 1
    _metricas["intentos_a2a"] += intentos
    _metricas["reintentos_a2a"] += intentos - 1
    tiempos = _metricas["duracion_a2a_ms"].setdefault(agente, {"llamadas": 0, "total": 0, "maxima": 0, "muestras": []})
    tiempos["llamadas"] += 1
    tiempos["total"] += duracion
    tiempos["maxima"] = max(tiempos["maxima"], duracion)
    tiempos["muestras"].append(duracion)


def metricas() -> dict:
    """Copia serializable de las métricas acumuladas desde que arrancó el proceso."""
    duraciones = {
        agente: {
            "llamadas": t["llamadas"],
            "total": t["total"],
            "maxima": t["maxima"],
            "promedio": int(t["total"] / t["llamadas"]) if t["llamadas"] else 0,
            "p95": sorted(t["muestras"])[max(0, int(len(t["muestras"]) * 0.95 + 0.9999) - 1)] if t["muestras"] else 0,
        }
        for agente, t in _metricas["duracion_a2a_ms"].items()
    }
    return {
        "solicitudes_por_terminacion": dict(_metricas["solicitudes"]),
        "llamadas_a2a_por_agente_y_resultado": dict(_metricas["llamadas_a2a"]),
        "intentos_a2a": _metricas["intentos_a2a"],
        "reintentos_a2a": _metricas["reintentos_a2a"],
        "duracion_a2a_ms": duraciones,
    }


# ---------------------------------------------------------------- llamadas y cierre

async def llamar_a2a(agente: str, llamada: Callable[[], Awaitable[str]]) -> str:
    """Llama a un especialista con reintento acotado y deja intentos, duración y resultado.

    Reintenta solo AgenteSinConexion, hasta INTENTOS_A2A. Cualquier otra falla (timeout,
    acceso rechazado, error del agente) se registra con su categoría y se propaga igual que
    antes, para que el grafo dé el aviso claro o el error de siempre.
    """
    inicio = reloj()
    intentos = 0
    while True:
        intentos += 1
        try:
            respuesta = await llamada()
        except AgenteSinConexion:
            if intentos < INTENTOS_A2A:
                await dormir(ESPERA_REINTENTO_SEG)
                continue
            _registrar_llamada(agente, intentos, inicio, "sin_conexion")
            raise
        except Exception as error:
            _registrar_llamada(agente, intentos, inicio, categoria_error(error))
            raise
        _registrar_llamada(agente, intentos, inicio, "ok")
        return respuesta


def terminar_traza(token, terminacion: str, flujo: str = "") -> dict:
    """Cierra la traza, la emite en una línea y la suma a las métricas."""
    traza = traza_actual()
    _traza_actual.reset(token)
    if traza is None:
        return {}
    registro = {
        "conversacion": traza.conversacion,
        "ruta": traza.ruta,
        "flujo": flujo or "desconocido",
        "llamadas_a2a": traza.llamadas_a2a,
        "duracion_ms": _ms(reloj() - traza.inicio),
        "terminacion": terminacion or "desconocida",
    }
    _metricas["solicitudes"][registro["terminacion"]] += 1
    print(f"{ETIQUETA} {json.dumps(registro, ensure_ascii=False)}", flush=True)
    return registro
