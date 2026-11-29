"""Prueba aislada de una delegación A2A: encargo, respuesta y uso en una traza."""

import asyncio

from src.coordinador import catalogo


def test_traza_muestra_encargo_respuesta_a2a_y_uso_final(monkeypatch, capsys):
    """Una única ejecución debe relacionar la pregunta, el especialista y su respuesta."""
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")
    from src.coordinador import graph as coordinador

    especialista = catalogo.AgenteDescubierto(
        nombre="Agente de Maleta de Dani",
        descripcion="Prepara listas de equipaje.",
        cliente=object(),
        url="http://agente-prueba",
    )
    pregunta_para_especialista = "¿Qué llevo para Pucón 3 días en invierno?"
    respuesta_especialista = "4 × ropa interior y 3 × capas térmicas."
    solicitudes = []

    async def descubrir():
        return [especialista]

    class ModeloDecisionSimulado:
        async def ainvoke(self, mensajes):
            return coordinador.Decision(
                flujo="delegar",
                consultas=[
                    {
                        "agente": especialista.nombre,
                        "pregunta": pregunta_para_especialista,
                    }
                ],
                motivo="La consulta pide una lista de equipaje.",
            )

    async def preguntar(cliente, texto, context_id):
        solicitudes.append((cliente, texto, context_id))
        return respuesta_especialista

    monkeypatch.setattr(coordinador, "descubrir", descubrir)
    monkeypatch.setattr(coordinador, "modelo_decision", ModeloDecisionSimulado())
    monkeypatch.setattr(coordinador, "preguntar", preguntar)

    asyncio.run(coordinador.saltos(pregunta_para_especialista))

    salida = capsys.readouterr().out
    assert len(solicitudes) == 1
    assert solicitudes[0][0] is especialista.cliente
    assert solicitudes[0][1] == pregunta_para_especialista
    assert solicitudes[0][2]

    # Encargo emitido por el coordinador.
    assert f"{especialista.nombre} recibe: {pregunta_para_especialista}" in salida
    # Respuesta recibida por A2A e integrada a la salida final.
    assert "respuesta A2A recibida y usada en la salida final:" in salida
    assert respuesta_especialista in salida
    assert f"[{especialista.nombre}] {respuesta_especialista}" in salida
