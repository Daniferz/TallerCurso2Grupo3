"""Control de pausa de emergencia del coordinador."""

import os
from urllib.parse import quote

import httpx


class ServicioPausado(RuntimeError):
    """El dueño pausó el servicio por un riesgo crítico."""


def estado_local(agente: str) -> bool:
    valor = os.getenv(f"KILL_SWITCH_{agente.upper().replace('-', '_')}", "") or os.getenv("KILL_SWITCH_ACTIVO", "false")
    return valor.strip().lower() in {"1", "true", "si", "sí", "on", "pausado", "paused"}


async def comprobar(agente: str) -> None:
    """Consulta un control externo si está configurado; de lo contrario usa env."""
    base = os.getenv("KILL_SWITCH_URL", "").strip().rstrip("/")
    if not base:
        if estado_local(agente):
            raise ServicioPausado("El servicio está pausado por el kill switch.")
        return
    try:
        respuesta = await httpx.AsyncClient(timeout=3.0).get(f"{base}/{quote(agente, safe='')}")
        respuesta.raise_for_status()
        datos = respuesta.json()
    except Exception:
        raise ServicioPausado("El control de seguridad no está disponible; el servicio permanece pausado.") from None
    if datos.get("pausado") or datos.get("activo"):
        raise ServicioPausado("El servicio está pausado por el kill switch.")
