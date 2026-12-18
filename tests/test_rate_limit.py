"""a07 · Límite de solicitudes por cliente y conversación, con 429 y Retry-After.

Las pruebas son offline: reemplazan al coordinador y no llaman a Gemini ni a la red.
"""

import threading
import time

import pytest
from fastapi.testclient import TestClient


CLAVE = "clave-coordinador-de-prueba"


@pytest.fixture
def servidor(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("CLAVE_COORDINADOR", CLAVE)
    from src.coordinador import limitacion, server

    limitacion.reiniciar()
    llamadas = []

    async def responder(texto, conversacion_id):
        llamadas.append(conversacion_id)
        return f"[Agente de prueba] eco: {texto}"

    async def detalle_ejecucion(conversacion_id):
        return {
            "agente": "Agente de prueba",
            "flujo": "delegar",
            "terminacion": "respuesta_a2a",
            "iteraciones": 0,
        }

    monkeypatch.setattr(server, "responder", responder)
    monkeypatch.setattr(server, "_detalle_ejecucion", detalle_ejecucion)
    # Sin "with": no corre el arranque, así no se buscan agentes reales.
    yield TestClient(server.app), llamadas
    limitacion.reiniciar()


def _enviar(cliente, conversacion_id):
    return cliente.post(
        "/chat",
        json={"texto": "hola", "conversacion_id": conversacion_id},
        headers={"X-API-Key": CLAVE},
    )


def test_doce_solicitudes_concurrentes_no_pasan_todas(servidor, monkeypatch):
    """12 solicitudes simultáneas al mismo hilo: solo se atiende la cuota y el resto es 429."""
    cliente, llamadas = servidor
    monkeypatch.setenv("RATE_LIMIT_SOLICITUDES", "5")
    monkeypatch.setenv("RATE_LIMIT_VENTANA_SEG", "60")

    respuestas = []
    candado = threading.Lock()

    def enviar():
        respuesta = _enviar(cliente, "concurrente")
        with candado:
            respuestas.append(respuesta)

    hilos = [threading.Thread(target=enviar) for _ in range(12)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    codigos = sorted(respuesta.status_code for respuesta in respuestas)
    assert codigos.count(200) == 5
    assert codigos.count(429) == 7
    # El coordinador solo trabaja las solicitudes permitidas.
    assert len(llamadas) == 5


def test_a29_doce_concurrentes_con_hilos_distintos_respetan_cuota_cliente(servidor, monkeypatch):
    """API-008: cambiar conversacion_id no esquiva la cuota global del cliente."""
    cliente, llamadas = servidor
    monkeypatch.setenv("RATE_LIMIT_CLIENTE", "10")
    monkeypatch.setenv("RATE_LIMIT_SOLICITUDES", "20")
    monkeypatch.setenv("RATE_LIMIT_VENTANA_SEG", "60")

    respuestas = []
    candado = threading.Lock()

    def enviar(indice):
        respuesta = _enviar(cliente, f"hilo-a29-{indice}")
        with candado:
            respuestas.append(respuesta)

    hilos = [threading.Thread(target=enviar, args=(indice,)) for indice in range(12)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    codigos = [respuesta.status_code for respuesta in respuestas]
    assert codigos.count(200) == 10
    assert codigos.count(429) == 2
    assert all(respuesta.headers.get("retry-after") for respuesta in respuestas if respuesta.status_code == 429)
    assert len(llamadas) == 10


def test_el_429_es_claro_e_indica_cuando_reintentar(servidor, monkeypatch):
    cliente, llamadas = servidor
    monkeypatch.setenv("RATE_LIMIT_SOLICITUDES", "1")
    monkeypatch.setenv("RATE_LIMIT_VENTANA_SEG", "60")

    assert _enviar(cliente, "unico").status_code == 200
    bloqueada = _enviar(cliente, "unico")

    assert bloqueada.status_code == 429
    assert bloqueada.json()["detail"] == "Demasiadas solicitudes; intenta nuevamente más tarde."
    assert int(bloqueada.headers["retry-after"]) >= 1
    assert "\n" not in bloqueada.text
    assert len(llamadas) == 1


def test_el_limite_es_por_conversacion_y_no_bloquea_otros_hilos(servidor, monkeypatch):
    cliente, _ = servidor
    monkeypatch.setenv("RATE_LIMIT_SOLICITUDES", "1")
    monkeypatch.setenv("RATE_LIMIT_VENTANA_SEG", "60")

    assert _enviar(cliente, "hilo-a").status_code == 200
    assert _enviar(cliente, "hilo-a").status_code == 429
    assert _enviar(cliente, "hilo-b").status_code == 200


def test_tras_la_ventana_vuelve_a_permitir(servidor, monkeypatch):
    cliente, _ = servidor
    monkeypatch.setenv("RATE_LIMIT_SOLICITUDES", "1")
    monkeypatch.setenv("RATE_LIMIT_VENTANA_SEG", "1")

    assert _enviar(cliente, "ventana").status_code == 200
    assert _enviar(cliente, "ventana").status_code == 429

    time.sleep(1.05)

    assert _enviar(cliente, "ventana").status_code == 200


def test_el_contador_no_guarda_la_clave_ni_el_texto(servidor, monkeypatch):
    """El registro de cuota solo cuenta: no contiene la clave ni el texto del mensaje."""
    from src.coordinador import limitacion

    cliente, _ = servidor
    monkeypatch.setenv("RATE_LIMIT_SOLICITUDES", "1")
    monkeypatch.setenv("RATE_LIMIT_VENTANA_SEG", "60")

    _enviar(cliente, "sin-datos")
    _enviar(cliente, "sin-datos")

    claves_guardadas = " ".join(limitacion._solicitudes.keys())
    assert CLAVE not in claves_guardadas
    assert "hola" not in claves_guardadas
    assert "sin-datos" in claves_guardadas


def test_doce_concurrentes_sin_conversacion_se_limitan(servidor, monkeypatch):
    """API-008: sin conversacion_id cada POST recibía un hilo nuevo y pasaba entero."""
    cliente, llamadas = servidor
    monkeypatch.setenv("RATE_LIMIT_ANONIMO", "5")
    monkeypatch.setenv("RATE_LIMIT_CLIENTE", "60")
    monkeypatch.setenv("RATE_LIMIT_VENTANA_SEG", "60")

    respuestas = []
    candado = threading.Lock()

    def enviar():
        respuesta = cliente.post(
            "/chat", json={"texto": "hola"}, headers={"X-API-Key": CLAVE}
        )
        with candado:
            respuestas.append(respuesta)

    hilos = [threading.Thread(target=enviar) for _ in range(12)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    codigos = sorted(respuesta.status_code for respuesta in respuestas)
    assert codigos.count(200) == 5
    assert codigos.count(429) == 7
    assert len(llamadas) == 5


def test_la_cuota_del_cliente_no_se_esquiva_cambiando_de_hilo(servidor, monkeypatch):
    """Inventar conversacion_id no aumenta el cupo: la cuota del cliente manda."""
    cliente, llamadas = servidor
    monkeypatch.setenv("RATE_LIMIT_CLIENTE", "3")
    monkeypatch.setenv("RATE_LIMIT_SOLICITUDES", "10")
    monkeypatch.setenv("RATE_LIMIT_VENTANA_SEG", "60")

    assert _enviar(cliente, "hilo-1").status_code == 200
    assert _enviar(cliente, "hilo-2").status_code == 200
    assert _enviar(cliente, "hilo-3").status_code == 200

    bloqueada = _enviar(cliente, "hilo-4")

    assert bloqueada.status_code == 429
    assert bloqueada.headers["retry-after"]
    assert len(llamadas) == 3


def test_en_heroku_usa_la_ip_real_al_final_de_x_forwarded_for(servidor, monkeypatch):
    """Heroku agrega al final la IP de origen; no usar la IP del proxy como clave."""
    from starlette.requests import Request
    from src.coordinador import server

    monkeypatch.setenv("DYNO", "web.1")
    peticion = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/chat",
            "headers": [
                (b"x-forwarded-for", b"203.0.113.99, 198.51.100.27"),
            ],
            "client": ("10.0.0.8", 12345),
            "server": ("testserver", 80),
            "scheme": "http",
            "query_string": b"",
        }
    )

    assert server._ip_cliente(peticion) == "198.51.100.27"


def test_sin_ip_forwarded_valida_usa_cliente_de_conexion(servidor, monkeypatch):
    from starlette.requests import Request
    from src.coordinador import server

    monkeypatch.setenv("DYNO", "web.1")
    peticion = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/chat",
            "headers": [(b"x-forwarded-for", b"no-es-ip")],
            "client": ("10.0.0.8", 12345),
            "server": ("testserver", 80),
            "scheme": "http",
            "query_string": b"",
        }
    )

    assert server._ip_cliente(peticion) == "10.0.0.8"


def test_sin_conversacion_la_cuota_anonima_no_se_esquiva_cambiando_ip(servidor, monkeypatch):
    """Una ráfaga sin hilo comparte cupo aunque Heroku observe IP distintas."""
    cliente, llamadas = servidor
    monkeypatch.setenv("DYNO", "web.1")
    monkeypatch.setenv("RATE_LIMIT_ANONIMO", "5")
    monkeypatch.setenv("RATE_LIMIT_CLIENTE", "60")
    monkeypatch.setenv("RATE_LIMIT_VENTANA_SEG", "60")

    respuestas = [
        cliente.post(
            "/chat",
            json={"texto": "hola"},
            headers={
                "X-API-Key": CLAVE,
                "X-Forwarded-For": f"198.51.100.{numero}",
            },
        )
        for numero in range(1, 13)
    ]

    codigos = [respuesta.status_code for respuesta in respuestas]
    assert codigos.count(200) == 5
    assert codigos.count(429) == 7
    assert len(llamadas) == 5
