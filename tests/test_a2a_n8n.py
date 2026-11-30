"""Pruebas aisladas de descubrimiento, encargo y uso del especialista n8n."""

import asyncio
from types import SimpleNamespace

from langchain_core.messages import HumanMessage


def test_catalogo_incluye_especialista_n8n_sin_alterar_los_tres_agentes(monkeypatch):
    from src.coordinador import catalogo

    monkeypatch.setenv("URLS_AGENTES", "http://dani,http://pato,http://cristian")
    monkeypatch.setenv("URL_N8N_ESPECIALISTA", "https://n8n.example/webhook/a2a")

    assert catalogo._urls_a_descubrir() == [
        "http://dani",
        "http://pato",
        "http://cristian",
        "https://n8n.example/webhook/a2a",
    ]


def test_especialista_n8n_recibe_encargo_y_su_respuesta_se_usa(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("URL_N8N_ESPECIALISTA", "https://n8n.example/webhook/a2a")
    monkeypatch.setenv("CLAVE_N8N_ESPECIALISTA", "clave-n8n-de-prueba")
    from src.coordinador import graph as supervisor

    especialista = SimpleNamespace(
        nombre="Especialista n8n de Itinerarios",
        descripcion="Genera itinerarios económicos de viaje.",
        cliente=object(),
        url="https://n8n.example/webhook/a2a",
    )

    async def descubrir():
        return [especialista]

    async def preguntar(cliente, texto, context_id):
        assert "itinerario" in texto.lower()
        return "Itinerario n8n: Día 1, Paseo 21 de Mayo; Día 2, Ascensor Artillería."

    monkeypatch.setattr(supervisor, "descubrir", descubrir)
    monkeypatch.setattr(supervisor, "preguntar", preguntar)
    estado = {
        "messages": [HumanMessage(content="Necesito un itinerario económico en Valparaíso")],
        "consultas": [{
            "agente": "Especialista n8n de Itinerarios",
            "pregunta": "Genera un itinerario económico de 2 días en Valparaíso.",
        }],
        "agente": "Especialista n8n de Itinerarios",
        "motivo": "La persona solicita un itinerario adicional.",
    }

    resultado = asyncio.run(
        supervisor.agente_remoto(estado, {"configurable": {"thread_id": "t07-n8n"}})
    )

    texto = resultado["messages"][0].content
    assert "[Especialista n8n de Itinerarios]" in texto
    assert "Paseo 21 de Mayo" in texto
