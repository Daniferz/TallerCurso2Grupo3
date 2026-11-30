"""Convierte cualquier error en una línea corta y entendible.

Los tres agentes comparten esta función: la consola, el servidor A2A y la
terminal muestran el mismo texto cuando algo falla.
"""

MAX_CARACTERES = 280


def en_una_linea(error: Exception) -> str:
    """Deja el error en un solo renglón, sin stack trace y sin el JSON del proveedor."""
    texto = " ".join(str(error).split())
    if not texto:
        return error.__class__.__name__

    bajo = texto.lower()

    # Gemini devuelve un JSON enorme cuando se acaba la cuota gratuita.
    if "resource_exhausted" in bajo or "quota" in bajo or "429" in bajo:
        return (
            "el modelo se quedó sin cuota (429). Revisa tu plan de Gemini "
            "o espera a que se renueve."
        )

    if (
        "api key" in bajo
        or "api_key" in bajo
        or "unauthenticated" in bajo
        or "permission" in bajo
    ):
        return "la clave de Gemini no es válida o no tiene permiso para este modelo."

    if len(texto) > MAX_CARACTERES:
        return texto[:MAX_CARACTERES].rstrip() + "..."

    return texto


def categoria_error(error: Exception) -> str:
    """Categoría corta y no sensible de un error, para trazas y métricas.

    Nunca devuelve el mensaje: solo una etiqueta (timeout, sin_conexion, acceso_rechazado,
    cuota_modelo, clave_modelo, no_disponible o error).
    """
    propia = getattr(error, "categoria", None)
    if isinstance(propia, str) and propia:
        return propia
    bajo = " ".join(str(error).split()).lower()
    if "no respondió en" in bajo or "no terminó en" in bajo or "timeout" in bajo or "timed out" in bajo:
        return "timeout"
    if "no se pudo conectar" in bajo:
        return "sin_conexion"
    if "rechazó el acceso" in bajo or "http 401" in bajo or "http 503" in bajo:
        return "acceso_rechazado"
    if "resource_exhausted" in bajo or "quota" in bajo or "429" in bajo or "sin cuota" in bajo:
        return "cuota_modelo"
    if "api key" in bajo or "api_key" in bajo or "clave de gemini" in bajo:
        return "clave_modelo"
    return "error"
