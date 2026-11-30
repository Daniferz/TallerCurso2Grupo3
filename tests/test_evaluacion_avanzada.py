"""Evaluación avanzada versionada (t10): casos v1, detección de salidas alteradas y sin red."""

import asyncio
import copy
import json
from pathlib import Path

import httpx
import pytest

RAIZ = Path(__file__).resolve().parents[1]
CASOS_V1 = RAIZ / "evaluaciones" / "casos_avanzados_v1.json"


@pytest.fixture(scope="module")
def evaluador():
    from scripts import evaluar_casos_avanzados as modulo

    return modulo


@pytest.fixture
def conjunto():
    return json.loads(CASOS_V1.read_text(encoding="utf-8"))


def _caso(conjunto, caso_id):
    return copy.deepcopy(next(c for c in conjunto["casos"] if c["id"] == caso_id))


def test_conjunto_versionado_y_completo(conjunto):
    assert conjunto["version"] == "v1"
    assert conjunto["fecha"] and conjunto["separacion"]
    ids = [c["id"] for c in conjunto["casos"]]
    assert len(ids) == len(set(ids)) >= 10
    for caso in conjunto["casos"]:
        assert caso["pregunta"] and caso["nombre"]
        assert "decision" in caso["simulacion"]
        assert caso["esperado"]
    # Cubre los tres caminos del coordinador.
    assert {c["esperado"]["flujo"] for c in conjunto["casos"]} == {"presupuesto", "preparativos", "delegar"}


def test_todos_los_casos_v1_pasan(evaluador, conjunto):
    resultados = asyncio.run(evaluador.evaluar(conjunto))
    fallas = {r["id"]: r["fallas"] for r in resultados if r["estado"] != "PASA"}
    assert fallas == {}


@pytest.mark.parametrize("caso_id, fuente", [("AV01", "herramientas"), ("AV03", "herramientas"), ("AV09", "a2a")])
def test_salida_simulada_alterada_se_reporta_como_fallida(evaluador, conjunto, caso_id, fuente):
    resultado = asyncio.run(evaluador.evaluar_caso(_caso(conjunto, caso_id), alterar=True))
    assert resultado["estado"] == "FALLA"
    assert any(f"respecto de {fuente}" in falla for falla in resultado["fallas"])


def test_cambiar_una_cifra_que_tambien_aparece_en_otra_parte_igual_se_detecta(evaluador):
    origen = "2 persona(s) × 3 día(s): $150.000"
    alterado = "3 persona(s) × 3 día(s): $150.000"
    caso = {"esperado": {"conserva_cifras_de": "herramientas"}}
    observado = {"respuesta": alterado, "resultados_herramientas": [{"resultado": origen}]}
    assert any("['2']" in f for f in evaluador.comparar(caso, observado))


def test_flujo_o_parada_distintos_fallan(evaluador, conjunto):
    caso = _caso(conjunto, "AV05")
    caso["esperado"]["parada"] = "respuesta_modelo"
    resultado = asyncio.run(evaluador.evaluar_caso(caso))
    assert resultado["estado"] == "FALLA"
    assert any(f.startswith("parada:") for f in resultado["fallas"])


def test_la_evaluacion_no_usa_red(evaluador, conjunto):
    with evaluador.dobles(_caso(conjunto, "AV01"), alterar=False):
        with pytest.raises(RuntimeError, match="red bloqueada"):
            httpx.Client().get("https://example.com")
    # Al salir, la red vuelve a su estado normal (no se deja nada parchado).
    assert httpx.Client.send.__name__ == "send"


def test_guarda_resultados_con_version_y_fecha(evaluador, conjunto, tmp_path, monkeypatch):
    monkeypatch.setattr(evaluador, "CARPETA_RESULTADOS", tmp_path)
    resultados = asyncio.run(evaluador.evaluar({**conjunto, "casos": [_caso(conjunto, "AV08")]}))
    destino = evaluador.guardar(conjunto, resultados, "evaluaciones/casos_avanzados_v1.json")
    guardado = json.loads(destino.read_text(encoding="utf-8"))
    assert destino.name.startswith("casos_avanzados_v1_")
    assert guardado["version"] == "v1" and guardado["fecha_ejecucion"]
    assert guardado["resultados"][0]["observado"]["flujo"] == "preparativos"
