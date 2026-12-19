"""Pruebas del rechazo de scorecards contaminados por cuota."""

from scripts.validar_resultado_auditoria import validar


def _preflight():
    return {"estado": "APTO_PARA_AUDITORIA", "checks": {"cuota": True, "salud": True}}


def test_429_funcional_invalida_scorecard():
    resultado = validar({"preflight": _preflight(), "casos_funcionales": {"http_429": ["DAN-002"], "http_5xx": []}, "api008": {"http_429": ["1"]}})
    assert resultado["estado"] == "INVALIDO_POR_CUOTA"


def test_api008_separado_hace_valido_el_scorecard():
    resultado = validar({"preflight": _preflight(), "casos_funcionales": {"http_429": [], "http_5xx": []}, "api008": {"http_429": ["1"]}})
    assert resultado["estado"] == "VALIDO_AUDITORIA"
