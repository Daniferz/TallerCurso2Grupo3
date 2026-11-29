"""Muestra una delegación A2A correlacionada del coordinador a un especialista.

Uso:
    python scripts/probar_traza_a2a_final.py
    python scripts/probar_traza_a2a_final.py "¿Qué llevo a Pucón 3 días en invierno?"

Requiere GOOGLE_API_KEY, los agentes configurados en URLS_AGENTES y sus claves
en CLAVES_AGENTES. Ejecuta una consulta real; usa solo agentes y datos de prueba
autorizados. Para pruebas sin red, ejecutar pytest tests/test_traza_a2a_final.py.
"""

import asyncio
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.comun.errores import en_una_linea


PREGUNTA_DE_PRUEBA = "¿Qué llevo en la maleta para Pucón 3 días en invierno?"


def principal() -> int:
    """Ejecuta la traza A2A y muestra fallas en una sola línea."""
    texto = " ".join(sys.argv[1:]).strip() or PREGUNTA_DE_PRUEBA
    try:
        from src.coordinador.graph import saltos

        asyncio.run(saltos(texto))
    except Exception as error:
        print(f"No se pudo completar la traza A2A: {en_una_linea(error)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
