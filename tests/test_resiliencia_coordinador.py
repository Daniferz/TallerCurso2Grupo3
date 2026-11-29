"""Resiliencia del flujo propio: fallo controlado sin éxito falso ni reintentos infinitos."""

import httpx
from fastapi.testclient import TestClient


def test_timeout_del_flujo_react_devuelve_502_sin_inventar_presupuesto(monkeypatch):
    """Un timeout del modelo se informa como error y solo se intenta una vez."""
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("CLAVE_COORDINADOR", "clave-coordinador-de-prueba")

    from src.coordinador import graph as coordinador
    from src.coordinador import server

    async def sin_agentes():
        return []

    class ModeloDecisionPresupuesto:
        async def ainvoke(self, mensajes):
            return coordinador.Decision(
                flujo="presupuesto",
                datos_viaje=coordinador.DatosViaje(
                    destino="Pucón", dias=3, personas=2, estilo="medio"
                ),
                motivo="La solicitud pide estimar el costo del viaje.",
            )

    class ModeloPresupuestoConTimeout:
        def __init__(self):
            self.llamadas = 0

        async def ainvoke(self, mensajes):
            self.llamadas += 1
            raise httpx.ReadTimeout("tiempo agotado en el modelo")

    modelo = ModeloPresupuestoConTimeout()
    monkeypatch.setattr(coordinador, "descubrir", sin_agentes)
    monkeypatch.setattr(coordinador, "modelo_decision", ModeloDecisionPresupuesto())
    monkeypatch.setattr(coordinador, "modelo_herramientas", modelo)

    cliente = TestClient(server.app)
    respuesta = cliente.post(
        "/chat",
        json={
            "texto": "¿Cuánto cuesta viajar a Pucón 3 días para 2 personas?",
            "conversacion_id": "t04-timeout",
        },
        headers={"X-API-Key": "clave-coordinador-de-prueba"},
    )

    assert respuesta.status_code == 502
    detalle = respuesta.json()["detail"]
    assert "tiempo agotado en el modelo" in detalle
    assert "\n" not in detalle
    assert "Total estimado" not in detalle
    assert modelo.llamadas == 1
