"""Servidor MCP local con datos estáticos de transporte interurbano por Chile.

El coordinador lo inicia por stdio cuando el flujo de presupuesto necesita
sumar el traslado entre ciudades. No consulta internet: las distancias y la
tarifa son referenciales y se declaran en la respuesta.
"""

import unicodedata

from mcp.server.mcpserver import MCPServer


servidor = MCPServer("transporte-viajes")

# Distancias aproximadas por carretera, en kilómetros.
DISTANCIAS = {
    ("santiago", "valparaiso"): 115,
    ("santiago", "pucon"): 790,
    ("santiago", "punta arenas"): 3090,
    ("santiago", "iquique"): 1780,
    ("valparaiso", "pucon"): 900,
    ("valparaiso", "punta arenas"): 3170,
    ("valparaiso", "iquique"): 1850,
    ("pucon", "punta arenas"): 2280,
    ("pucon", "iquique"): 2570,
    ("punta arenas", "iquique"): 4800,
}

# Tarifa referencial de bus interurbano por persona y por kilómetro, en CLP.
TARIFA_POR_KM = 45

NOMBRES = {
    "santiago": "Santiago",
    "valparaiso": "Valparaíso",
    "pucon": "Pucón",
    "punta arenas": "Punta Arenas",
    "iquique": "Iquique",
}


def _normalizar(valor: str) -> str:
    """Pasa a minúsculas, sin tildes y con espacios simples."""
    texto = unicodedata.normalize("NFD", str(valor).strip().lower())
    plano = "".join(letra for letra in texto if unicodedata.category(letra) != "Mn")
    return " ".join(plano.split())


def _pesos(monto: float) -> str:
    """Formatea un monto en pesos chilenos con punto de miles."""
    return "$" + f"{round(monto):,}".replace(",", ".")


def _distancia(origen: str, destino: str) -> int | None:
    """Busca una distancia registrada sin importar el orden de los lugares."""
    clave = (_normalizar(origen), _normalizar(destino))
    if clave in DISTANCIAS:
        return DISTANCIAS[clave]
    return DISTANCIAS.get((clave[1], clave[0]))


def _lugares_cubiertos() -> str:
    """Lista los lugares con distancias registradas."""
    return ", ".join(NOMBRES[clave] for clave in NOMBRES)


@servidor.tool()
def transporte_interurbano(
    origen: str,
    destino: str,
    personas: int = 1,
    ida_y_vuelta: bool = True,
) -> str:
    """Calcula distancia y costo referencial de bus interurbano entre ciudades.

    Usa una tabla estática de distancias aproximadas y una tarifa referencial.
    No consulta pasajes reales, disponibilidad, horarios ni vuelos.

    Args:
        origen: Ciudad o lugar de salida (por ejemplo, Santiago).
        destino: Ciudad o lugar de llegada (por ejemplo, Pucón).
        personas: Cantidad de personas que viajan, entre 1 y 20.
        ida_y_vuelta: True para ida y vuelta; False para solo ida.
    """
    try:
        cantidad = int(personas)
    except (TypeError, ValueError):
        return "Indícame la cantidad de personas como un número entero entre 1 y 20."
    if not 1 <= cantidad <= 20:
        return "La cantidad de personas debe ser entre 1 y 20."

    salida = str(origen or "").strip()
    llegada = str(destino or "").strip()
    if not salida or not llegada:
        return "Indícame el origen y el destino para estimar el transporte interurbano."
    if _normalizar(salida) == _normalizar(llegada):
        return "El origen y el destino son iguales: no hay traslado interurbano que sumar."

    kilometros = _distancia(salida, llegada)
    if kilometros is None:
        return (
            f"No tengo distancia registrada entre {salida} y {llegada}. "
            f"Tramos cubiertos: {_lugares_cubiertos()}. No puedo estimar el pasaje."
        )

    recorrido_total = kilometros * 2 if ida_y_vuelta else kilometros
    costo = recorrido_total * TARIFA_POR_KM * cantidad
    recorrido = "ida y vuelta" if ida_y_vuelta else "solo ida"
    nombre_origen = NOMBRES.get(_normalizar(salida), salida)
    nombre_destino = NOMBRES.get(_normalizar(llegada), llegada)

    return "\n".join(
        [
            f"Transporte interurbano referencial {nombre_origen} → {nombre_destino}:",
            f"- Distancia aproximada: {kilometros:,} km ({recorrido}).".replace(",", "."),
            f"- Recorrido total: {recorrido_total:,} km.".replace(",", "."),
            f"- {cantidad} persona(s) a {_pesos(TARIFA_POR_KM)} por km: {_pesos(costo)} CLP.",
            "Referencia de bus interurbano; no incluye vuelos, peajes ni traslados locales.",
        ]
    )


if __name__ == "__main__":
    servidor.run()
