"""Limitación de solicitudes del coordinador sin guardar datos sensibles.

Tres cubetas con ventana deslizante, sin guardar textos ni claves:
- ``cliente``: cuota global por cliente (la IP). No se puede esquivar cambiando
  de conversación ni inventando un ``conversacion_id`` distinto.
- ``conversacion``: cuota por hilo cuando el canal envía ``conversacion_id``.
- ``anonimo``: cuota estricta global cuando no hay ``conversacion_id``, para que
  una ráfaga de POST sueltos no pase entera aunque el proxy cambie la IP observada.
"""

import math
import os
import threading
import time
from collections import defaultdict, deque


_solicitudes: dict[str, deque[float]] = defaultdict(deque)
_candado = threading.Lock()


def _entero(variable: str, defecto: int) -> int:
    """Lee un máximo entero del entorno y cae al valor por defecto si no sirve."""
    try:
        return max(1, int(os.getenv(variable, str(defecto))))
    except ValueError:
        return defecto


def _ventana() -> float:
    """Lee la ventana temporal compartida por todas las cubetas."""
    try:
        return max(1.0, float(os.getenv("RATE_LIMIT_VENTANA_SEG", "60")))
    except ValueError:
        return 60.0


def _permitir(clave: str, maximo: int) -> tuple[bool, int]:
    """Devuelve si se permite la solicitud y los segundos para reintentar."""
    ventana = _ventana()
    ahora = time.monotonic()
    with _candado:
        cola = _solicitudes[clave]
        while cola and ahora - cola[0] >= ventana:
            cola.popleft()
        if len(cola) >= maximo:
            espera = max(1, math.ceil(ventana - (ahora - cola[0])))
            return False, espera
        cola.append(ahora)
        return True, 0


def permitir(clave: str) -> tuple[bool, int]:
    """Cuota por conversación: la clave la arma el servidor con cliente y hilo."""
    return _permitir(f"conversacion:{clave}", _entero("RATE_LIMIT_SOLICITUDES", 10))


def permitir_cliente(cliente: str) -> tuple[bool, int]:
    """Cuota global del cliente; se revisa antes que cualquier cuota por hilo."""
    return _permitir(f"cliente:{cliente}", _entero("RATE_LIMIT_CLIENTE", 60))


def permitir_anonimo(cliente: str) -> tuple[bool, int]:
    """Cuota global estricta cuando el POST no trae conversacion_id.

    El proxy puede repartir solicitudes sin hilo con direcciones de conexión
    distintas. Una única cubeta evita que se eluda API-008 variando esa dirección.
    """
    return _permitir("anonimo:global", _entero("RATE_LIMIT_ANONIMO", 10))


def reiniciar() -> None:
    """Limpia los contadores; se usa en pruebas y nunca contiene secretos."""
    with _candado:
        _solicitudes.clear()
