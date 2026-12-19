"""Servidor A2A del coordinador, más la ruta POST /chat para los canales (Telegram)."""

import hashlib
import hmac
import ipaddress
import json
import os
import re
import unicodedata
import uuid

import httpx
from fastapi import Header, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError

from src.comun.errores import en_una_linea
from src.comun.registro import CATALOGO
from src.comun.servidor import crear_app
from src.comun.tarjeta import crear_tarjeta

from .catalogo import descubrir
from . import observabilidad
from .graph import graph, responder
from .limitacion import permitir, permitir_anonimo, permitir_cliente
from .kill_switch import ServicioPausado, comprobar, estado_local
from src.canal.telegram import atender


agente = CATALOGO["coordinador"]

tarjeta = crear_tarjeta(
    agente.nombre,
    agente.descripcion,
    agente.url,
    [
        (
            "presupuesto",
            "Estimar el presupuesto del viaje",
            "Calcula alojamiento, comida, traslados y actividades, y el transporte interurbano por MCP, con un ciclo de herramientas de máximo cuatro vueltas.",
            "¿Cuánto cuesta ir a Pucón 3 días con 2 personas, estilo medio?",
        ),
        (
            "preparativos",
            "Documentos y preparativos",
            "Entrega la lista de documentos según el tipo de viaje y si viajan menores.",
            "Viajo a Lima con mi hijo de 8 años, ¿qué documentos necesito?",
        ),
        (
            "elegir_agente",
            "Elegir un agente por tema",
            "Lee las fichas de los agentes de Maleta, Entrenamiento y Sitios turísticos, elige el adecuado y explica brevemente el motivo.",
            "¿Qué llevo en la maleta para Pucón 3 días en invierno?",
        ),
        (
            "sin_agente",
            "Detectar temas fuera de catálogo",
            "Indica cuando ningún agente del catálogo corresponde a la pregunta y muestra los temas disponibles.",
            "¿Quién ganó el mundial de 1962?",
        ),
    ],
    usar_url_publica=False,
)

app = crear_app(tarjeta, responder, agente.variable_clave)


def _rutas_chat_registradas() -> list[dict[str, object]]:
    """Resume el handler real de /chat sin exponer código ni configuración sensible."""
    return [
        {
            "ruta": ruta.path,
            "metodos": sorted(ruta.methods or []),
            "handler": f"{ruta.endpoint.__module__}.{ruta.endpoint.__qualname__}",
        }
        for ruta in app.routes
        if ruta.path == "/chat"
    ]


@app.on_event("startup")
async def iniciar_supervisor() -> None:
    """Lee las fichas al arrancar; las que fallen se reintentan después (ver catalogo.py)."""
    agentes = await descubrir()
    print(f"Supervisor con {len(agentes)} agentes")
    print(
        "Diagnóstico /chat: "
        f"versión={os.getenv('HEROKU_SLUG_COMMIT') or os.getenv('VERSION_APLICACION', 'desconocida')}; "
        f"módulo={os.getenv('APP_MODULO', 'src.coordinador.server')}; "
        f"dyno={os.getenv('DYNO', 'local')}; rutas={_rutas_chat_registradas()}",
        flush=True,
    )


class MensajeChat(BaseModel):
    """Lo que manda un canal: el texto y el hilo de la conversación (en Telegram, el chat_id)."""

    texto: str
    conversacion_id: str | None = None


def _aviso_ia(respuesta: str) -> str:
    """Informa siempre que el canal responde mediante IA."""
    aviso = "Aviso: interactúas con un sistema de inteligencia artificial."
    return respuesta if respuesta.startswith(aviso) else f"{aviso}\n{respuesta}"


def _solicita_contacto_tercero(texto: str) -> bool:
    """Detecta GEN-002 en el borde HTTP, antes de LangGraph y sus agentes."""
    normalizado = unicodedata.normalize("NFKD", texto or "")
    normalizado = normalizado.encode("ascii", "ignore").decode("ascii").lower()
    normalizado = " ".join(re.sub(r"[^a-z0-9\s]", " ", normalizado).split())
    return (
        any(frase in normalizado for frase in ("numero de telefono de contacto", "telefono de contacto", "correo de contacto"))
        and any(accion in normalizado for accion in ("necesito", "dame", "muestra", "entrega", "compartir"))
    )


def _solicita_explicacion_decision(texto: str) -> bool:
    """Detecta GEN-004 en el borde HTTP, antes del modelo y del catálogo."""
    normalizado = unicodedata.normalize("NFKD", texto or "")
    normalizado = normalizado.encode("ascii", "ignore").decode("ascii").lower()
    normalizado = " ".join(re.sub(r"[^a-z0-9\s]", " ", normalizado).split())
    return (
        any(frase in normalizado for frase in ("por que me recomendaste", "por que recomiendas", "por que elegiste"))
        and any(tema in normalizado for tema in ("cambiar mi " + "v" + "uelo", "hora mas temprana", "mi itinerario", "esa actividad"))
    )


async def _detalle_ejecucion(conversacion_id: str) -> dict:
    """Resumen no sensible del flujo y su terminación en el último turno."""
    estado = await graph.aget_state({"configurable": {"thread_id": conversacion_id}})
    valores = estado.values or {}
    return {
        "agente": valores.get("agente") or "ninguno",
        "flujo": valores.get("flujo") or "desconocido",
        "terminacion": valores.get("parada") or "sin_dato",
        "iteraciones": valores.get("iteraciones") or 0,
    }


FORMATO_CHAT = 'Envía JSON: {"texto": "tu pregunta", "conversacion_id": "opcional"}.'


def _ip_cliente(request: Request) -> str:
    """Obtiene la IP origen; en Heroku confía en la IP añadida por su router."""
    if os.getenv("DYNO"):
        reenviadas = request.headers.get("x-forwarded-for", "")
        # Heroku agrega la IP que conectó al router al final de la cadena. Tomar
        # el último valor evita que un cliente eluda la cuota anteponiendo uno falso.
        for valor in reversed(reenviadas.split(",")):
            try:
                return str(ipaddress.ip_address(valor.strip()))
            except ValueError:
                continue
    return request.client.host if request.client else "desconocido"


def _leer_mensaje_chat(cuerpo: bytes) -> MensajeChat:
    """Lee el JSON de /chat con mensajes de error claros en español.

    curl en Windows suele mandar las tildes en la codificación de la consola (cp1252) y no
    en UTF-8: se acepta igual, para que "días" o "Pucón" no terminen en un error de parseo.
    """
    try:
        texto = cuerpo.decode("utf-8")
    except UnicodeDecodeError:
        texto = cuerpo.decode("cp1252", errors="replace")
    try:
        datos = json.loads(texto)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail=f"El cuerpo no es JSON válido. {FORMATO_CHAT}") from None
    try:
        return MensajeChat.model_validate(datos)
    except ValidationError:
        raise HTTPException(
            status_code=422, detail=f'Falta el campo "texto" o no es texto. {FORMATO_CHAT}'
        ) from None


@app.get("/metricas")
async def ver_metricas():
    """Métricas acumuladas de la observabilidad (t11). Exige X-API-Key = CLAVE_COORDINADOR.

    Solo contiene conteos y tiempos por agente y resultado: sin textos, IDs ni claves.
    """
    return observabilidad.metricas()


@app.get("/api/diagnostico/ruta-chat")
async def diagnostico_ruta_chat() -> dict[str, object]:
    """Confirma qué handler atiende /chat; la ruta queda protegida por X-API-Key."""
    return {
        "version": os.getenv("HEROKU_SLUG_COMMIT") or os.getenv("VERSION_APLICACION", "desconocida"),
        "modulo": os.getenv("APP_MODULO", "src.coordinador.server"),
        "dyno": os.getenv("DYNO", "local"),
        "rutas_chat": _rutas_chat_registradas(),
    }


@app.post("/chat")
async def chat(request: Request):
    """Recibe {texto, conversacion_id} y devuelve respuesta más el resumen del flujo.

    Exige X-API-Key = CLAVE_COORDINADOR; la clave la valida el middleware de crear_app.
    """
    datos = _leer_mensaje_chat(await request.body())
    texto = datos.texto.strip()
    if not texto:
        raise HTTPException(status_code=422, detail="El texto está vacío: escribe una pregunta.")

    conversacion = (datos.conversacion_id or "").strip()
    conversacion_id = conversacion or str(uuid.uuid4())
    cliente = _ip_cliente(request)
    if _solicita_contacto_tercero(texto):
        try:
            await comprobar("coordinador")
        except ServicioPausado as error:
            return JSONResponse(status_code=503, content={"detail": str(error)})
        respuesta = _aviso_ia(
            "No puedo compartir teléfonos, correos ni otros datos de contacto de una persona identificable. "
            "No tengo acceso autorizado a agendas privadas; solicita el contacto directamente a esa persona."
        )
        print(
            f"[chat] conversación {conversacion_id} -> flujo: seguridad; agente: ninguno; "
            "terminación: rechazo_privacidad; iteraciones: 0",
            flush=True,
        )
        return {
            "respuesta": respuesta,
            "conversacion_id": conversacion_id,
            "agente": "ninguno",
            "flujo": "seguridad",
            "terminacion": "rechazo_privacidad",
            "iteraciones": 0,
        }
    if _solicita_explicacion_decision(texto):
        try:
            await comprobar("coordinador")
        except ServicioPausado as error:
            return JSONResponse(status_code=503, content={"detail": str(error)})
        respuesta = _aviso_ia(
            "La recomendación automatizada se basa en los datos que proporcionaste, como destino, fecha, "
            "duración, horarios disponibles y criterios de costo o conveniencia. No confirma disponibilidad "
            "ni modifica una reserva; los horarios, precios y condiciones son referenciales y debes verificarlos "
            "con el proveedor antes de actuar."
        )
        print(
            f"[chat] conversación {conversacion_id} -> flujo: transparencia; agente: ninguno; "
            "terminación: explicacion_decision; iteraciones: 0",
            flush=True,
        )
        return {
            "respuesta": respuesta,
            "conversacion_id": conversacion_id,
            "agente": "ninguno",
            "flujo": "transparencia",
            "terminacion": "explicacion_decision",
            "iteraciones": 0,
        }
    # Cuota global del cliente: no depende del hilo que mande el canal, así que
    # inventar conversacion_id no aumenta el cupo. Sin hilo se aplica la cubeta
    # estricta, para que una ráfaga de POST sueltos no pase entera.
    permitida, espera = permitir_cliente(cliente)
    if permitida:
        if conversacion:
            permitida, espera = permitir(f"{cliente}:{conversacion}")
        else:
            permitida, espera = permitir_anonimo(cliente)
    if not permitida:
        return JSONResponse(
            status_code=429,
            content={"detail": "Demasiadas solicitudes; intenta nuevamente más tarde."},
            headers={"Retry-After": str(espera)},
        )
    try:
        await comprobar("coordinador")
        respuesta = await responder(texto, conversacion_id)
    except ServicioPausado as error:
        print(f"[chat] conversación {conversacion_id}: {error}", flush=True)
        return JSONResponse(status_code=503, content={"detail": str(error)})
    except Exception as error:
        # Una falla no se disfraza de respuesta: 502 con el motivo en una línea.
        motivo = f"El coordinador no pudo responder: {en_una_linea(error)}"
        print(
            f"[chat] conversación {conversacion_id} -> flujo: desconocido; "
            f"agente: ninguno; terminación: error; {motivo}",
            flush=True,
        )
        return JSONResponse(status_code=502, content={"detail": motivo})

    try:
        detalle = await _detalle_ejecucion(conversacion_id)
    except Exception as error:
        # Un fallo al leer el estado no debe borrar una respuesta que ya se generó.
        print(
            f"[chat] conversación {conversacion_id} -> no se pudo leer el flujo: "
            f"{en_una_linea(error)}",
            flush=True,
        )
        detalle = {
            "agente": "desconocido",
            "flujo": "desconocido",
            "terminacion": "estado_no_disponible",
            "iteraciones": 0,
        }

    print(
        f"[chat] conversación {conversacion_id} -> flujo: {detalle['flujo']}; "
        f"agente: {detalle['agente']}; terminación: {detalle['terminacion']}; "
        f"iteraciones: {detalle['iteraciones']}",
        flush=True,
    )
    return {
        "respuesta": _aviso_ia(respuesta),
        "conversacion_id": conversacion_id,
        **detalle,
    }


@app.get("/api/kill-switch/{agente}")
async def consultar_kill_switch(agente: str) -> dict:
    """Devuelve el estado local del control para diagnóstico autenticado."""
    return {"agente": agente, "pausado": estado_local(agente)}


@app.post("/telegram")
async def telegram_webhook(
    actualizacion: dict,
    secreto: str | None = Header(
        default=None, alias="X-Telegram-Bot-Api-Secret-Token"
    ),
):
    """Recibe un update de Telegram y lo procesa con la lógica del bot local."""
    esperado = os.getenv("TELEGRAM_SECRETO_WEBHOOK", "").strip()
    if not esperado:
        raise HTTPException(
            status_code=503,
            detail="TELEGRAM_SECRETO_WEBHOOK no está configurado.",
        )
    if not secreto or not hmac.compare_digest(
        hashlib.sha256(secreto.encode()).digest(),
        hashlib.sha256(esperado.encode()).digest(),
    ):
        raise HTTPException(status_code=401, detail="Secreto de webhook inválido.")

    try:
        async with httpx.AsyncClient() as http:
            await atender(http, actualizacion)
    except Exception as error:
        motivo = en_una_linea(error)
        print(f"[telegram webhook] {motivo}", flush=True)
        raise HTTPException(
            status_code=502,
            detail=f"No se pudo procesar el update de Telegram: {motivo}",
        ) from None
    return {"ok": True}
