"""Pruebas de p95 y exactitud determinista de A09."""

import asyncio


def test_metricas_a2a_calculan_p95_sin_datos_sensibles(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")
    from src.coordinador import observabilidad as obs

    obs.reiniciar_metricas()
    reloj = iter([0.0, 0.010, 0.010, 0.030, 0.030, 0.050, 0.050, 0.070])
    monkeypatch.setattr(obs, "reloj", lambda: next(reloj))

    async def ok():
        return "respuesta"

    async def ejecutar():
        for _ in range(4):
            await obs.llamar_a2a("Especialista", ok)

    asyncio.run(ejecutar())
    metricas = obs.metricas()["duracion_a2a_ms"]["Especialista"]
    assert metricas["llamadas"] == 4
    assert metricas["p95"] >= metricas["promedio"]
    assert "respuesta" not in str(metricas)


def test_exactitud_aritmetica_es_determinista():
    from src.coordinador.graph import resolver_aritmetica

    assert resolver_aritmetica("¿Cuánto es 17 multiplicado por 23?") == "391"
