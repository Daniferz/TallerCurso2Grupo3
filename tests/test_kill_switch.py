"""Pruebas del kill switch local sin red."""

import asyncio

import pytest


def test_kill_switch_activo_pausa(monkeypatch):
    monkeypatch.setenv("KILL_SWITCH_ACTIVO", "true")
    from src.coordinador.kill_switch import ServicioPausado, comprobar

    with pytest.raises(ServicioPausado, match="pausado"):
        asyncio.run(comprobar("coordinador"))


def test_kill_switch_inactivo_permite(monkeypatch):
    monkeypatch.setenv("KILL_SWITCH_ACTIVO", "false")
    monkeypatch.delenv("KILL_SWITCH_URL", raising=False)
    from src.coordinador.kill_switch import comprobar

    asyncio.run(comprobar("coordinador"))
