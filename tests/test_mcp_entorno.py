"""El servidor MCP arranca con el entorno que necesita Python, sin secretos (falla vista en Heroku)."""

import asyncio
import os
from contextlib import asynccontextmanager

import pytest

from src.coordinador import mcp_cliente


def test_entorno_lleva_variables_de_ejecucion_y_no_secretos(monkeypatch):
    monkeypatch.setenv("LD_LIBRARY_PATH", "/app/.heroku/python/lib")
    monkeypatch.setenv("PYTHONHOME", "/app/.heroku/python")
    monkeypatch.setenv("GOOGLE_API_KEY", "secreto-gemini")
    monkeypatch.setenv("CLAVE_COORDINADOR", "secreto-coordinador")
    monkeypatch.setenv("TELEGRAM_TOKEN", "secreto-telegram")

    entorno = mcp_cliente.entorno_servidor_mcp()

    # Lo que el Python de Heroku necesita para arrancar el proceso hijo.
    assert entorno["LD_LIBRARY_PATH"] == "/app/.heroku/python/lib"
    assert entorno["PYTHONHOME"] == "/app/.heroku/python"
    assert entorno["PYTHONPATH"].split(os.pathsep)[0] == str(mcp_cliente._RAIZ)
    # Ninguna clave ni token llega al servidor MCP.
    for valor in entorno.values():
        assert "secreto" not in valor
    assert not {"GOOGLE_API_KEY", "CLAVE_COORDINADOR", "TELEGRAM_TOKEN"} & set(entorno)


def test_el_error_del_sdk_muestra_su_causa_real(monkeypatch):
    @asynccontextmanager
    async def sesion_que_falla_en_grupo():
        raise ExceptionGroup(
            "unhandled errors in a TaskGroup",
            [FileNotFoundError("libpython3.12.so.1.0: no such file")],
        )
        yield  # pragma: no cover

    monkeypatch.setattr(mcp_cliente, "SESION_MCP", sesion_que_falla_en_grupo)
    with pytest.raises(mcp_cliente.MCPNoDisponible) as fallo:
        asyncio.run(
            mcp_cliente.llamar_herramienta_mcp(
                mcp_cliente.HERRAMIENTA_TRANSPORTE, {"origen": "Santiago", "destino": "Pucón"}
            )
        )

    mensaje = str(fallo.value)
    assert "FileNotFoundError" in mensaje and "libpython3.12" in mensaje
    assert "TaskGroup" not in mensaje and "\n" not in mensaje


def test_servidor_real_por_stdio_responde_con_el_entorno_minimo(monkeypatch):
    """Proceso real del servidor MCP por stdio, sin .env ni claves en el entorno."""
    for clave in ("GOOGLE_API_KEY", "CLAVE_COORDINADOR", "TELEGRAM_TOKEN"):
        monkeypatch.delenv(clave, raising=False)
    monkeypatch.setattr(mcp_cliente, "SESION_MCP", mcp_cliente.abrir_sesion_mcp)
    monkeypatch.setattr(mcp_cliente, "TIEMPO_MCP", 60.0)

    texto = asyncio.run(
        mcp_cliente.llamar_herramienta_mcp(
            mcp_cliente.HERRAMIENTA_TRANSPORTE,
            {"origen": "Santiago", "destino": "Pucón", "personas": 2, "ida_y_vuelta": True},
        )
    )

    assert "$142.200" in texto
