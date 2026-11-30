"""Pruebas de la herramienta MCP usada por el flujo de presupuesto."""

import asyncio
from contextlib import asynccontextmanager
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from src.coordinador import mcp_cliente
from src.coordinador.servidor_mcp_viajes import servidor as servidor_mcp


@asynccontextmanager
async def _sesion_en_memoria():
    """Cliente y servidor MCP reales del SDK, conectados en memoria."""
    from mcp import ClientSession
    from mcp.client._memory import InMemoryTransport

    async with InMemoryTransport(servidor_mcp) as (lectura, escritura):
        async with ClientSession(lectura, escritura) as sesion:
            await sesion.initialize()
            yield sesion


def _usar_mcp_en_memoria(monkeypatch):
    """Sustituye solo el transporte, no el protocolo ni el servidor MCP."""
    monkeypatch.setattr(mcp_cliente, "SESION_MCP", _sesion_en_memoria)


def test_cliente_mcp_recibe_resultado_del_servidor(monkeypatch):
    _usar_mcp_en_memoria(monkeypatch)
    resultado = asyncio.run(
        mcp_cliente.llamar_herramienta_mcp(
            mcp_cliente.HERRAMIENTA_TRANSPORTE,
            {
                "origen": "Santiago",
                "destino": "Pucón",
                "personas": 2,
                "ida_y_vuelta": True,
            },
        )
    )

    assert "Transporte interurbano referencial Santiago → Pucón" in resultado
    assert "790 km" in resultado
    assert "2 persona(s) a $45 por km: $142.200 CLP." in resultado


def test_mcp_no_inventa_tramo_sin_distancia_registrada(monkeypatch):
    _usar_mcp_en_memoria(monkeypatch)
    resultado = asyncio.run(
        mcp_cliente.llamar_herramienta_mcp(
            mcp_cliente.HERRAMIENTA_TRANSPORTE,
            {"origen": "Santiago", "destino": "Isla de Pascua", "personas": 1},
        )
    )

    assert "No tengo distancia registrada" in resultado
    assert "No puedo estimar el pasaje." in resultado
    assert "$" not in resultado


def test_fallo_de_mcp_se_traduce_a_un_error_claro_de_una_linea(monkeypatch):
    @asynccontextmanager
    async def sesion_rota():
        raise OSError("no se pudo iniciar el servidor MCP")
        yield  # pragma: no cover

    monkeypatch.setattr(mcp_cliente, "SESION_MCP", sesion_rota)
    with pytest.raises(mcp_cliente.MCPNoDisponible) as fallo:
        asyncio.run(
            mcp_cliente.llamar_herramienta_mcp(
                mcp_cliente.HERRAMIENTA_TRANSPORTE,
                {"origen": "Santiago", "destino": "Pucón"},
            )
        )

    assert "no está disponible" in str(fallo.value)
    assert "no se pudo iniciar el servidor MCP" in str(fallo.value)
    assert "\n" not in str(fallo.value)


def test_mcp_respeta_el_timeout_configurado(monkeypatch):
    @asynccontextmanager
    async def sesion_lenta():
        await asyncio.sleep(0.05)
        yield None

    monkeypatch.setattr(mcp_cliente, "SESION_MCP", sesion_lenta)
    monkeypatch.setattr(mcp_cliente, "TIEMPO_MCP", 0.01)
    with pytest.raises(mcp_cliente.MCPNoDisponible) as fallo:
        asyncio.run(
            mcp_cliente.llamar_herramienta_mcp(
                mcp_cliente.HERRAMIENTA_TRANSPORTE,
                {"origen": "Santiago", "destino": "Pucón"},
            )
        )

    assert "no respondió en 0.01 s" in str(fallo.value)
    assert "\n" not in str(fallo.value)


class _DecisionPresupuesto:
    """Decisión simulada que activa el flujo propio de presupuesto."""

    async def ainvoke(self, mensajes):
        from src.coordinador.graph import DatosViaje, Decision

        return Decision(
            flujo="presupuesto",
            motivo="La persona pide el presupuesto del viaje.",
            datos_viaje=DatosViaje(
                destino="Pucón", dias=3, personas=2, estilo="medio"
            ),
        )


class _ModeloPresupuestoConTransporte:
    """Modelo simulado: pide presupuesto, luego MCP y usa el resultado."""

    def __init__(self):
        self.veces = 0
        self.mensajes = []

    async def ainvoke(self, mensajes):
        self.veces += 1
        self.mensajes.append(list(mensajes))
        if self.veces == 1:
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "estimar_presupuesto",
                        "args": {
                            "destino": "Pucón",
                            "dias": 3,
                            "personas": 2,
                            "estilo": "medio",
                        },
                        "id": "presupuesto-1",
                    }
                ],
            )
        if self.veces == 2:
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": mcp_cliente.HERRAMIENTA_TRANSPORTE,
                        "args": {
                            "origen": "Santiago",
                            "destino": "Pucón",
                            "personas": 2,
                            "ida_y_vuelta": True,
                        },
                        "id": "transporte-1",
                    }
                ],
            )
        ultimo = mensajes[-1]
        assert isinstance(ultimo, ToolMessage), "el modelo no recibió el resultado MCP"
        return AIMessage(content="Presupuesto con traslado interurbano:\n" + ultimo.content)


def _ejecutar_presupuesto(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")
    from src.coordinador import graph as supervisor

    async def descubrir():
        return []

    modelo = _ModeloPresupuestoConTransporte()
    monkeypatch.setattr(supervisor, "descubrir", descubrir)
    monkeypatch.setattr(supervisor, "modelo_decision", _DecisionPresupuesto())
    monkeypatch.setattr(supervisor, "modelo_herramientas", modelo)

    async def ejecutar():
        hilo = str(uuid4())
        respuesta = await supervisor.responder(
            "Presupuesto desde Santiago a Pucón 3 días entre 2 personas", hilo
        )
        estado = (
            await supervisor.graph.aget_state(
                {"configurable": {"thread_id": hilo}}
            )
        ).values
        return respuesta, estado

    respuesta, estado = asyncio.run(ejecutar())
    return respuesta, estado, modelo


def test_agente_principal_invoca_mcp_y_usa_el_resultado(monkeypatch):
    _usar_mcp_en_memoria(monkeypatch)
    respuesta, estado, modelo = _ejecutar_presupuesto(monkeypatch)

    usos = estado["herramientas_usadas"]
    transporte = [
        uso for uso in usos
        if uso["herramienta"] == mcp_cliente.HERRAMIENTA_TRANSPORTE
    ]
    assert len(transporte) == 1
    uso = transporte[0]
    assert uso["protocolo"] == "mcp"
    assert uso["argumentos"] == {
        "origen": "Santiago",
        "destino": "Pucón",
        "personas": 2,
        "ida_y_vuelta": True,
    }
    assert "790 km" in uso["resultado"]
    assert "$142.200" in uso["resultado"]
    assert isinstance(modelo.mensajes[2][-1], ToolMessage)
    assert modelo.mensajes[2][-1].content == uso["resultado"]
    assert "Presupuesto con traslado interurbano" in respuesta
    assert "$142.200" in respuesta
    assert estado["flujo"] == "presupuesto"
    assert estado["parada"] == "respuesta_modelo"


def test_si_mcp_falla_no_se_inventa_el_costo_del_traslado(monkeypatch):
    @asynccontextmanager
    async def sesion_rota():
        raise OSError("sin proceso MCP")
        yield  # pragma: no cover

    monkeypatch.setattr(mcp_cliente, "SESION_MCP", sesion_rota)
    respuesta, estado, _ = _ejecutar_presupuesto(monkeypatch)
    uso = next(
        uso for uso in estado["herramientas_usadas"]
        if uso["herramienta"] == mcp_cliente.HERRAMIENTA_TRANSPORTE
    )

    assert uso["protocolo"] == "mcp"
    assert "No pude consultar el transporte por MCP" in uso["resultado"]
    assert "No agregué pasajes al presupuesto." in uso["resultado"]
    assert "\n" not in uso["resultado"]
    assert "$142.200" not in respuesta
    assert "sin proceso MCP" in respuesta
