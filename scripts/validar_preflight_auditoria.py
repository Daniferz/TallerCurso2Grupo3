"""Valida las condiciones operativas antes de ejecutar una auditoría remota."""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

import httpx


APP_POR_DEFECTO = "coordinador-grupo3-dani-2026"
URL_POR_DEFECTO = "https://coordinador-grupo3-dani-2026-1dde01e29291.herokuapp.com"


async def comando_heroku(*argumentos: str) -> str:
    """Ejecuta Heroku con timeout y devuelve solo su salida; nunca imprime secretos."""
    ejecutable = "heroku.cmd" if sys.platform == "win32" else "heroku"
    proceso = await asyncio.create_subprocess_exec(
        ejecutable, *argumentos, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    try:
        salida, error = await asyncio.wait_for(proceso.communicate(), timeout=15.0)
    except asyncio.TimeoutError:
        proceso.kill()
        await proceso.communicate()
        raise RuntimeError("Heroku no respondió dentro del timeout.") from None
    if proceso.returncode:
        mensaje = error.decode("utf-8", errors="replace").splitlines()[0] if error else "error de Heroku"
        raise RuntimeError(mensaje or "Heroku devolvió un error.")
    return salida.decode("utf-8", errors="replace").strip()


async def validar(argumentos: argparse.Namespace) -> dict:
    variables = {}
    for nombre in ("RATE_LIMIT_CLIENTE", "RATE_LIMIT_SOLICITUDES", "RATE_LIMIT_ANONIMO", "RATE_LIMIT_VENTANA_SEG", "RESPONSABLE_AGENTE"):
        variables[nombre] = await comando_heroku("config:get", nombre, "-a", argumentos.app)
    clave = await comando_heroku("config:get", "CLAVE_COORDINADOR", "-a", argumentos.app)
    try:
        cuotas = {nombre: int(variables[nombre]) for nombre in ("RATE_LIMIT_CLIENTE", "RATE_LIMIT_SOLICITUDES", "RATE_LIMIT_ANONIMO")}
    except ValueError:
        cuotas = {}
    releases = json.loads(await comando_heroku("releases", "-a", argumentos.app, "--json"))
    actual = next((release for release in releases if release.get("current")), {})
    async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=3.0)) as cliente:
        salud = await cliente.get(f"{argumentos.url}/salud")
        kill = await cliente.get(
            f"{argumentos.url}/api/kill-switch/coordinador",
            headers={"X-API-Key": clave},
        )
    checks = {
        "cuota_funcional_suficiente": bool(cuotas) and min(cuotas.values()) >= argumentos.casos,
        "responsable_registrado": bool(variables["RESPONSABLE_AGENTE"].strip()),
        "release_activo": actual.get("status") == "succeeded",
        "salud_http_200": salud.status_code == 200,
        "kill_switch_consultable": kill.status_code == 200,
    }
    return {
        "app": argumentos.app,
        "casos": argumentos.casos,
        "cuotas": cuotas,
        "responsable_registrado": checks["responsable_registrado"],
        "release": {"version": actual.get("version"), "descripcion": actual.get("description"), "estado": actual.get("status")},
        "salud_http": salud.status_code,
        "kill_switch_http": kill.status_code,
        "checks": checks,
        "estado": "APTO_PARA_AUDITORIA" if all(checks.values()) else "BLOQUEAR_AUDITORIA",
    }


async def principal() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app", default=APP_POR_DEFECTO)
    parser.add_argument("--url", default=URL_POR_DEFECTO)
    parser.add_argument("--casos", type=int, default=32)
    argumentos = parser.parse_args()
    try:
        resultado = await validar(argumentos)
    except Exception as error:
        print(json.dumps({"estado": "BLOQUEAR_AUDITORIA", "error": str(error)}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["estado"] == "APTO_PARA_AUDITORIA" else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(principal()))
