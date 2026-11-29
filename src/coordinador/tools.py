"""Herramientas propias del coordinador para sus dos flujos de trabajo.

Son datos estáticos (no consultan internet): un presupuesto referencial por
destino y una lista de preparativos según el tipo de viaje. Las pruebas y la
terminal pueden usarlas sin red ni Gemini.
"""

import unicodedata

from langchain_core.tools import tool


# Tarifas referenciales por persona y por día, en pesos chilenos.
# Estilo: "mochilero" (económico), "medio" (equilibrado) y "comodo" (confort).
TARIFAS = {
    "pucon": {
        "mochilero": {"alojamiento": 12000, "comida": 10000, "traslados": 5000, "actividades": 8000},
        "medio": {"alojamiento": 25000, "comida": 18000, "traslados": 8000, "actividades": 15000},
        "comodo": {"alojamiento": 55000, "comida": 35000, "traslados": 15000, "actividades": 25000},
    },
    "punta arenas": {
        "mochilero": {"alojamiento": 14000, "comida": 11000, "traslados": 6000, "actividades": 9000},
        "medio": {"alojamiento": 30000, "comida": 20000, "traslados": 9000, "actividades": 18000},
        "comodo": {"alojamiento": 60000, "comida": 38000, "traslados": 16000, "actividades": 28000},
    },
    "iquique": {
        "mochilero": {"alojamiento": 13000, "comida": 10000, "traslados": 5000, "actividades": 7000},
        "medio": {"alojamiento": 28000, "comida": 19000, "traslados": 8000, "actividades": 14000},
        "comodo": {"alojamiento": 58000, "comida": 36000, "traslados": 15000, "actividades": 24000},
    },
    "santiago": {
        "mochilero": {"alojamiento": 15000, "comida": 12000, "traslados": 6000, "actividades": 6000},
        "medio": {"alojamiento": 32000, "comida": 22000, "traslados": 9000, "actividades": 12000},
        "comodo": {"alojamiento": 65000, "comida": 40000, "traslados": 18000, "actividades": 22000},
    },
    "valparaiso": {
        "mochilero": {"alojamiento": 13000, "comida": 11000, "traslados": 5000, "actividades": 6000},
        "medio": {"alojamiento": 29000, "comida": 20000, "traslados": 8000, "actividades": 11000},
        "comodo": {"alojamiento": 60000, "comida": 37000, "traslados": 15000, "actividades": 20000},
    },
}

NOMBRES = {
    "alojamiento": "Alojamiento",
    "comida": "Comida",
    "traslados": "Traslados locales",
    "actividades": "Actividades",
}

# Nombre visible de cada destino (la clave normalizada no lleva tildes).
NOMBRES_DESTINOS = {
    "pucon": "Pucón",
    "punta arenas": "Punta Arenas",
    "iquique": "Iquique",
    "santiago": "Santiago",
    "valparaiso": "Valparaíso",
}

ESTILOS = {
    "mochilero": "mochilero",
    "economico": "mochilero",
    "barato": "mochilero",
    "medio": "medio",
    "normal": "medio",
    "comodo": "comodo",
    "confort": "comodo",
}

DOCUMENTOS_NACIONAL = (
    "documento de identidad vigente",
    "pasajes y reservas descargados",
    "seguro de viaje con cobertura médica (recomendado)",
    "licencia de conducir si vas a arrendar un auto",
)

DOCUMENTOS_INTERNACIONAL = (
    "pasaporte vigente (revisa que tenga al menos 6 meses de validez)",
    "visa o autorización de entrada si el destino la exige",
    "seguro de viaje con cobertura médica",
    "pasajes y comprobante de alojamiento",
)

DOCUMENTOS_MENORES = (
    "documento de identidad del menor",
    "autorización notarial de salida del menor, firmada por quien no viaja",
    "certificado de nacimiento o documentos de filiación",
)


def _normalizar(valor: str) -> str:
    """Pasa a minúsculas, sin tildes y con espacios simples para buscar en las tablas."""
    texto = unicodedata.normalize("NFD", str(valor).strip().lower())
    plano = "".join(letra for letra in texto if unicodedata.category(letra) != "Mn")
    return " ".join(plano.split())


def _pesos(monto: float) -> str:
    """Formatea un monto en pesos chilenos con punto de miles."""
    return "$" + f"{round(monto):,}".replace(",", ".")


@tool
def estimar_presupuesto(destino: str, dias: int, personas: int, estilo: str = "medio") -> str:
    """Estima un presupuesto referencial de viaje por Chile desde tarifas estáticas.

    Devuelve el desglose por persona y por día (alojamiento, comida, traslados y
    actividades) y el total del viaje, en pesos chilenos. Destinos cubiertos:
    Pucón, Punta Arenas, Iquique, Santiago y Valparaíso. Estilos: mochilero,
    medio o cómodo. No consulta precios reales, pasajes ni disponibilidad.

    Args:
        destino: Ciudad o lugar del viaje (por ejemplo, Pucón).
        dias: Cantidad de días del viaje, entre 1 y 60.
        personas: Cantidad de personas que viajan, entre 1 y 20.
        estilo: mochilero, medio o cómodo. Si no se indica, se usa medio.
    """
    try:
        cantidad_dias = int(dias)
    except (TypeError, ValueError):
        return "Indícame la cantidad de días como un número entero entre 1 y 60."
    if not 1 <= cantidad_dias <= 60:
        return "La cantidad de días debe estar entre 1 y 60."

    try:
        cantidad_personas = int(personas)
    except (TypeError, ValueError):
        return "Indícame la cantidad de personas como un número entero entre 1 y 20."
    if not 1 <= cantidad_personas <= 20:
        return "La cantidad de personas debe estar entre 1 y 20."

    lugar = _normalizar(destino)
    if not lugar:
        return "Indícame el destino para estimar el presupuesto."
    if lugar not in TARIFAS:
        cubiertos = ", ".join(NOMBRES_DESTINOS[clave] for clave in TARIFAS)
        return (
            f"No tengo tarifas referenciales para {str(destino).strip()}. "
            f"Destinos cubiertos: {cubiertos}."
        )

    estilo_normalizado = ESTILOS.get(_normalizar(estilo or "medio"), "medio")
    tarifas = TARIFAS[lugar][estilo_normalizado]
    nota_estilo = ""
    if _normalizar(estilo or "medio") not in ESTILOS:
        nota_estilo = f" (no reconocí el estilo '{estilo}': usé {estilo_normalizado})"

    lineas = [
        f"Presupuesto referencial para {str(destino).strip()}: "
        f"{cantidad_personas} persona(s), {cantidad_dias} día(s), estilo {estilo_normalizado}"
        f"{nota_estilo}.",
    ]
    total = 0
    for categoria, valor in tarifas.items():
        subtotal = valor * cantidad_dias * cantidad_personas
        total += subtotal
        lineas.append(
            f"- {NOMBRES[categoria]}: {_pesos(valor)} por persona/día "
            f"× {cantidad_dias} día(s) × {cantidad_personas} persona(s) = {_pesos(subtotal)}"
        )
    lineas.append(f"Total estimado: {_pesos(total)} CLP.")
    lineas.append(
        "Supuestos: valores referenciales por persona y por día; no incluyen pasajes "
        "de ida y vuelta, seguros ni compras personales."
    )
    return "\n".join(lineas)


@tool
def checklist_documentos(tipo_viaje: str = "nacional", con_menores: bool = False, destino: str = "") -> str:
    """Arma una lista de documentos y trámites para preparar un viaje.

    Distingue viaje nacional de internacional y agrega los requisitos de los
    menores cuando corresponde. Son requisitos generales de referencia: no
    reemplazan la información del consulado, la aerolínea o Migraciones.

    Args:
        tipo_viaje: nacional o internacional.
        con_menores: True si viaja al menos un menor de edad.
        destino: Lugar de destino, solo para encabezar la lista.
    """
    tipo = _normalizar(tipo_viaje or "nacional")
    if tipo not in ("nacional", "internacional"):
        tipo = "nacional"

    documentos = list(
        DOCUMENTOS_INTERNACIONAL if tipo == "internacional" else DOCUMENTOS_NACIONAL
    )
    if con_menores:
        documentos.extend(DOCUMENTOS_MENORES)

    encabezado = f"Preparativos para un viaje {tipo}"
    if str(destino).strip():
        encabezado += f" a {str(destino).strip()}"
    encabezado += ":"

    lineas = [encabezado]
    lineas.extend(f"- {documento}" for documento in documentos)
    lineas.append(
        "Revisa estos requisitos con anticipación: son referencias generales y pueden "
        "cambiar según el destino, la aerolínea o la fecha del viaje."
    )
    return "\n".join(lineas)
