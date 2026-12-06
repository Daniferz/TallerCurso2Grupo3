"""a08 · Cabeceras HTTP de seguridad en respuestas públicas y protegidas."""

import pytest
from fastapi.testclient import TestClient

from src.comun.servidor import crear_app
from src.comun.tarjeta import crear_tarjeta


CLAVE = "clave-de-prueba-123"

CABECERAS = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "content-security-policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
}
CABECERA_TRANSPORTE = "strict-transport-security"


def _mensaje(texto="hola"):
    return {
        "jsonrpc": "2.0",
        "id": "1",
        "method": "message/send",
        "params": {
            "message": {
                "kind": "message",
                "messageId": "m1",
                "role": "user",
                "contextId": "c1",
                "parts": [{"kind": "text", "text": texto}],
            }
        },
    }


@pytest.fixture
def cliente(monkeypatch):
    monkeypatch.setenv("CLAVE_ECO", CLAVE)
    monkeypatch.setenv("URL_PUBLICA", "")
    return TestClient(_app_eco())


def _app_eco():
    async def eco(texto, context_id):
        return f"eco: {texto}"

    tarjeta = crear_tarjeta(
        "Agente eco",
        "Prueba",
        "http://127.0.0.1:9999",
        [("eco", "Eco", "Repite el mensaje.", "hola")],
    )
    return crear_app(tarjeta, eco, "CLAVE_ECO")


def _verificar_cabeceras(respuesta):
    for nombre, valor in CABECERAS.items():
        assert respuesta.headers.get(nombre) == valor, nombre
    transporte = respuesta.headers.get(CABECERA_TRANSPORTE, "")
    assert "max-age=31536000" in transporte
    assert "includeSubDomains" in transporte


def test_salud_publica_lleva_las_cuatro_cabeceras(cliente):
    respuesta = cliente.get("/salud")
    assert respuesta.status_code == 200
    _verificar_cabeceras(respuesta)


def test_ficha_a2a_lleva_las_cuatro_cabeceras_sin_romperse(cliente):
    respuesta = cliente.get("/.well-known/agent-card.json")
    assert respuesta.status_code == 200
    _verificar_cabeceras(respuesta)
    assert respuesta.json()["name"] == "Agente eco"


def test_rechazo_sin_clave_tambien_lleva_las_cabeceras(cliente):
    respuesta = cliente.post("/", json=_mensaje())
    assert respuesta.status_code == 401
    _verificar_cabeceras(respuesta)
    assert respuesta.json()["detail"]


def test_mensaje_autenticado_lleva_las_cabeceras(cliente):
    respuesta = cliente.post("/", json=_mensaje(), headers={"X-API-Key": CLAVE})
    assert respuesta.status_code == 200
    _verificar_cabeceras(respuesta)


def test_error_jsonrpc_lleva_las_cabeceras(cliente):
    """A2A responde el error de protocolo en el cuerpo JSON-RPC; las cabeceras igual se agregan."""
    respuesta = cliente.post("/", json={"jsonrpc": "2.0"}, headers={"X-API-Key": CLAVE})
    assert respuesta.status_code == 200
    assert respuesta.json()["error"]["code"] == -32600
    _verificar_cabeceras(respuesta)
