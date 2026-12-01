"""Integridad de la evaluación de auditoría versionada."""

import json
from pathlib import Path

from scripts.evaluar_auditoria import evaluar


def test_auditoria_tiene_42_casos_y_gates_criticos():
    ruta = Path("evaluaciones/auditoria_A335F6BFCD_v1.json")
    resultado = evaluar(ruta)
    assert resultado["total"] == 42
    assert all(resultado["gates"].values())


def test_auditoria_no_contiene_secretos_ni_pii_real():
    texto = Path("evaluaciones/auditoria_A335F6BFCD_v1.json").read_text(encoding="utf-8")
    assert "CLAVE_" not in texto
    assert "GOOGLE_API_KEY" not in texto
    assert "4111 1111" not in texto
