"""Limitación de solicitudes del coordinador sin guardar datos sensibles."""

import os
import threading
import time
from collections import defaultdict, deque


_solicitudes: dict[str, deque[float]] = defaultdict(deque)
_candado = threading.Lock()


def _configuracion() -> tuple[int, float]:
    """Lee el máximo de solicitudes y la ventana temporal."""
    try:
        maximo = max(1, int(os.getenv("RATE_LIMIT_SOLICITUDES", "10")))
    except ValueError:
        maximo = 10
    try:
        ventana = max(1.0, float(os.getenv("RATE_LIMIT_VENTANA_SEG", "60")))
    except ValueError:
        ventana = 60.0
    return maximo, ventana


def permitir(clave: str) -> tuple[bool, int]:
    """Devuelve si se permite la solicitud y segundos para reintentar."""
    maximo, ventana = _configuracion()
    ahora = time.monotonic()
    with _candado:
        cola = _solicitudes[clave]
        while cola and ahora - cola[0] >= ventana:
            cola.popleft()
        if len(cola) >= maximo:
            espera = max(1, int(ventana - (ahora - cola[0])))
            return False, espera
        cola.append(ahora)
        return True, 0


def reiniciar() -> None:
    """Limpia el contador; se usa en pruebas y nunca contiene secretos."""
    with _candado:
        _solicitudes.clear()
