"""Observabilidad del coordinador (t11): trazas y métricas con reloj y fallos simulados."""

import asyncio
import json
from types import SimpleNamespace

import pytest

CLAVE = "clave-coordinador-de-prueba"
PREGUNTA = "Rutina de pecho para fuerza, 5 días, soy Juan Pérez"
CONVERSACION = "987654321"  # en Telegram sería el ID del usuario: no debe aparecer en la traza


class Reloj:
    """Reloj simulado: cada lectura avanza `paso` segundos."""

    def __init__(self, paso=0.25):
        self.ahora, self.paso = 1000.0, paso

    def __call__(self):
        self.ahora += self.paso
        return self.ahora


@pytest.fixture
def obs(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")
    from src.coordinador import observabilidad

    observabilidad.reiniciar_metricas()
    esperas = []

    async def dormir(segundos):
        esperas.append(segundos)

    monkeypatch.setattr(observabilidad, "reloj", Reloj())
    monkeypatch.setattr(observabilidad, "dormir", dormir)
    monkeypatch.setattr(observabilidad, "INTENTOS_A2A", 2)
    observabilidad.esperas = esperas
    return observabilidad


def _con_traza(obs, corrutina, terminacion="respuesta_a2a"):
    async def correr():
        token = obs.iniciar_traza(CONVERSACION)
        try:
            return await corrutina()
        finally:
            obs.registro = obs.terminar_traza(token, terminacion, "delegar")

    return correr


def test_reintenta_cuando_no_conecta_y_registra_intentos(obs, capsys):
    from src.coordinador.cliente import AgenteSinConexion

    llamadas = []

    async def llamada():
        llamadas.append(1)
        if len(llamadas) == 1:
            raise AgenteSinConexion("No se pudo conectar con el agente.")
        return "rutina"

    respuesta = asyncio.run(_con_traza(obs, lambda: obs.llamar_a2a("Entrenamiento", llamada))())

    assert respuesta == "rutina"
    assert obs.esperas == [obs.ESPERA_REINTENTO_SEG]
    [registro] = obs.registro["llamadas_a2a"]
    assert registro == {"agente": "Entrenamiento", "intentos": 2, "duracion_ms": 250, "resultado": "ok"}
    assert obs.metricas()["reintentos_a2a"] == 1


def test_timeout_no_se_reintenta_y_queda_con_su_duracion(obs, monkeypatch):
    from src.coordinador.cliente import AgenteSinRespuesta

    monkeypatch.setattr(obs, "reloj", Reloj(paso=120.0))  # el agente tarda 120 s

    async def llamada():
        raise AgenteSinRespuesta("El agente no respondió en 120 segundos.")

    with pytest.raises(AgenteSinRespuesta):
        asyncio.run(_con_traza(obs, lambda: obs.llamar_a2a("Sitios", llamada))())

    [registro] = obs.registro["llamadas_a2a"]
    assert registro["intentos"] == 1 and registro["resultado"] == "timeout"
    assert registro["duracion_ms"] == 120000
    assert obs.esperas == []


def test_sin_conexion_persistente_agota_los_intentos(obs):
    from src.coordinador.cliente import AgenteSinConexion

    async def llamada():
        raise AgenteSinConexion("No se pudo conectar con el agente.")

    with pytest.raises(AgenteSinConexion):
        asyncio.run(_con_traza(obs, lambda: obs.llamar_a2a("Maleta", llamada))())

    [registro] = obs.registro["llamadas_a2a"]
    assert registro["intentos"] == 2 and registro["resultado"] == "sin_conexion"
    assert obs.metricas()["llamadas_a2a_por_agente_y_resultado"] == {"Maleta · sin_conexion": 1}


def _preparar_grafo(monkeypatch, decision, preguntar):
    from src.coordinador import graph as coordinador

    agente = SimpleNamespace(nombre="Agente de Entrenamiento de Pato", descripcion="Rutinas.", cliente="pato", url="x")

    async def descubrir():
        return [agente]

    class Modelo:
        async def ainvoke(self, mensajes):
            if isinstance(decision, Exception):
                raise decision
            return coordinador.Decision.model_validate(decision)

    async def avisar(*args):
        return False

    monkeypatch.setattr(coordinador, "descubrir", descubrir)
    monkeypatch.setattr(coordinador, "modelo_decision", Modelo())
    monkeypatch.setattr(coordinador, "preguntar", preguntar)
    monkeypatch.setattr(coordinador, "avisar_chat", avisar)
    return coordinador


def _linea_traza(capsys):
    lineas = [l for l in capsys.readouterr().out.splitlines() if l.startswith("[traza] ")]
    assert len(lineas) == 1
    return lineas[0], json.loads(lineas[0][len("[traza] "):])


DECISION_PATO = {
    "flujo": "delegar",
    "consultas": [{"agente": "Agente de Entrenamiento de Pato", "pregunta": PREGUNTA}],
    "motivo": "Pide una rutina.",
}


def test_traza_completa_del_timeout_sin_datos_sensibles(obs, monkeypatch, capsys):
    from src.coordinador.cliente import AgenteSinRespuesta

    async def preguntar(cliente, texto, context_id):
        raise AgenteSinRespuesta("El agente no respondió en 120 segundos.")

    coordinador = _preparar_grafo(monkeypatch, DECISION_PATO, preguntar)
    respuesta = asyncio.run(coordinador.responder(PREGUNTA, CONVERSACION))

    assert "no está disponible" in respuesta
    linea, traza = _linea_traza(capsys)
    assert traza["ruta"] == ["supervisor", "agente_remoto"]
    assert traza["terminacion"] == "agente_no_disponible"
    assert traza["llamadas_a2a"][0]["resultado"] == "timeout"
    assert traza["llamadas_a2a"][0]["intentos"] == 1
    assert isinstance(traza["duracion_ms"], int) and traza["duracion_ms"] > 0
    assert traza["conversacion"].startswith("c-")
    for prohibido in (CONVERSACION, "Juan Pérez", "Rutina de pecho", "Traceback", "clave", "no respondió en"):
        assert prohibido not in linea


def test_error_del_modelo_queda_en_una_linea_con_su_categoria(obs, monkeypatch, capsys):
    async def preguntar(*args):
        return "no se usa"

    error = RuntimeError("429 RESOURCE_EXHAUSTED: quota exceeded\n  File 'x.py', line 1")
    coordinador = _preparar_grafo(monkeypatch, error, preguntar)

    with pytest.raises(RuntimeError):
        asyncio.run(coordinador.responder(PREGUNTA, CONVERSACION))

    linea, traza = _linea_traza(capsys)
    assert traza["terminacion"] == "error:cuota_modelo"
    assert traza["ruta"] == ["supervisor"]
    assert "File 'x.py'" not in linea and "\n" not in linea


def test_saludo_despues_de_una_pregunta_no_hereda_la_terminacion(obs, monkeypatch, capsys):
    async def preguntar(*args):
        return "Rutina: 3 × 8-12."

    coordinador = _preparar_grafo(monkeypatch, DECISION_PATO, preguntar)
    asyncio.run(coordinador.responder(PREGUNTA, "hilo-saludo"))
    capsys.readouterr()
    asyncio.run(coordinador.responder("hola", "hilo-saludo"))

    _, traza = _linea_traza(capsys)
    assert traza["ruta"] == ["saludo"] and traza["terminacion"] == "saludo"


def test_metricas_exigen_la_clave_del_coordinador(obs, monkeypatch):
    from fastapi.testclient import TestClient

    monkeypatch.setenv("CLAVE_COORDINADOR", CLAVE)
    from src.coordinador import server

    cliente = TestClient(server.app)
    assert cliente.get("/metricas").status_code == 401
    respuesta = cliente.get("/metricas", headers={"X-API-Key": CLAVE})
    assert respuesta.status_code == 200
    assert set(respuesta.json()) == {
        "solicitudes_por_terminacion",
        "llamadas_a2a_por_agente_y_resultado",
        "intentos_a2a",
        "reintentos_a2a",
        "duracion_a2a_ms",
    }
