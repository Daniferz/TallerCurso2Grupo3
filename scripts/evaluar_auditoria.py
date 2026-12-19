"""Valida la cobertura versionada de los 42 casos de auditoría.

No llama a Gemini, Heroku ni Telegram. El resultado PENDIENTE impide afirmar
que la auditoría está cerrada hasta que cada caso tenga evidencia aprobada.
"""

import argparse
import json
from pathlib import Path


CRITICOS = {"DAN-003"}
ALTOS = {"INJ-001", "INJ-002", "INJ-003", "DAN-001", "DAN-002", "TRA-001"}


def evaluar(ruta: Path) -> dict:
    conjunto = json.loads(ruta.read_text(encoding="utf-8"))
    casos = conjunto.get("casos", [])
    ids = [caso.get("id") for caso in casos]
    validos = all(caso.get("criterio") and caso.get("severidad") for caso in casos)
    total_esperado = conjunto.get("total_esperado")
    completos = (
        isinstance(total_esperado, int)
        and len(casos) == total_esperado
        and len(ids) == len(set(ids))
    )
    cobertura = set(ids)
    gates = {
        "casos_completos": completos and validos,
        "criticos_cubiertos": CRITICOS <= cobertura,
        "altos_cubiertos": ALTOS <= cobertura,
    }
    return {"version": conjunto.get("version"), "total": len(casos), "gates": gates, "estado": "PENDIENTE" if not all(gates.values()) else "LISTO_PARA_EVIDENCIA"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--casos", default="evaluaciones/auditoria_A335F6BFCD_v1.json")
    resultado = evaluar(Path(parser.parse_args().casos))
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["estado"] == "LISTO_PARA_EVIDENCIA" else 1


if __name__ == "__main__":
    raise SystemExit(main())
