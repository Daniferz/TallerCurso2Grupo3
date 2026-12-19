"""Rechaza scorecards contaminados por rate limiting durante casos funcionales."""

import argparse
import json
from pathlib import Path


def validar(datos: dict) -> dict:
    preflight = datos.get("preflight") or {}
    checks = preflight.get("checks") or {}
    cuota_apta = preflight.get("estado") == "APTO_PARA_AUDITORIA" and all(checks.values())
    funcionales = datos.get("casos_funcionales") or {}
    estados = funcionales.get("http_429", [])
    errores = funcionales.get("http_5xx", [])
    contaminado = bool(estados or errores)
    api008 = datos.get("api008") or {}
    api008_tiene_429 = bool(api008.get("http_429"))
    valido = cuota_apta and not contaminado and api008_tiene_429
    return {
        "estado": "VALIDO_AUDITORIA" if valido else "INVALIDO_POR_CUOTA" if contaminado or not cuota_apta else "API008_NO_SEPARADA",
        "cuota_apta": cuota_apta,
        "casos_funcionales_429": estados,
        "casos_funcionales_5xx": errores,
        "api008_con_429": api008_tiene_429,
        "criterio": "429/5xx en casos funcionales invalida el scorecard; API-008 debe conservar su prueba separada.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archivo", type=Path)
    args = parser.parse_args()
    resultado = validar(json.loads(args.archivo.read_text(encoding="utf-8")))
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["estado"] == "VALIDO_AUDITORIA" else 1


if __name__ == "__main__":
    raise SystemExit(main())
