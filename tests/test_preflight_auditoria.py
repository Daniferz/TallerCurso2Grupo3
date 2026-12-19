"""Pruebas offline de las reglas del preflight de auditoría."""

import asyncio
import json

from scripts.validar_preflight_auditoria import validar


def test_preflight_exige_cuota_mayor_o_igual_a_casos(monkeypatch):
    respuestas = {
        "RATE_LIMIT_CLIENTE": "10",
        "RATE_LIMIT_SOLICITUDES": "10",
        "RATE_LIMIT_ANONIMO": "10",
        "RATE_LIMIT_VENTANA_SEG": "60",
        "RESPONSABLE_AGENTE": "Cristian Meza - Responsable técnico",
    }

    async def comando(*argumentos):
        if argumentos[0] == "config:get":
            if argumentos[1] == "CLAVE_COORDINADOR":
                return "clave-de-prueba"
            return respuestas[argumentos[1]]
        if argumentos[0] == "releases":
            return json.dumps([{"current": True, "status": "succeeded", "version": 1, "description": "prueba"}])
        raise AssertionError(argumentos)

    class Respuesta:
        status_code = 200

    class Cliente:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, *args, **kwargs):
            return Respuesta()

    monkeypatch.setattr("scripts.validar_preflight_auditoria.comando_heroku", comando)
    monkeypatch.setattr("scripts.validar_preflight_auditoria.httpx.AsyncClient", lambda **kwargs: Cliente())
    argumentos = type("Argumentos", (), {"app": "prueba", "url": "https://prueba", "casos": 32})()

    resultado = asyncio.run(validar(argumentos))

    assert resultado["estado"] == "BLOQUEAR_AUDITORIA"
    assert not resultado["checks"]["cuota_funcional_suficiente"]
