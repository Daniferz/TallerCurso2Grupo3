"""Checkpointer configurable y durable del coordinador."""

import asyncio
import os
import sqlite3
from pathlib import Path
from typing import Any, AsyncIterator, Sequence

from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver


class SqliteSaverAsincrono(SqliteSaver):
    """Adaptador async para el SqliteSaver síncrono del SDK."""

    async def aget_tuple(self, config):
        return await asyncio.to_thread(self.get_tuple, config)

    async def aput(self, config, checkpoint, metadata, new_versions):
        return await asyncio.to_thread(self.put, config, checkpoint, metadata, new_versions)

    async def aput_writes(self, config, writes, task_id, task_path=""):
        await asyncio.to_thread(self.put_writes, config, writes, task_id, task_path)

    async def adelete_thread(self, thread_id):
        await asyncio.to_thread(self.delete_thread, thread_id)

    async def alist(
        self, config, *, filter=None, before=None, limit=None
    ) -> AsyncIterator[Any]:
        resultados = await asyncio.to_thread(
            lambda: list(self.list(config, filter=filter, before=before, limit=limit))
        )
        for resultado in resultados:
            yield resultado


_conexion: sqlite3.Connection | None = None


def crear_checkpointer():
    """Crea el checkpointer indicado por MEMORIA_COORDINADOR."""
    modo = os.getenv("MEMORIA_COORDINADOR", "sqlite").strip().lower()
    if modo in {"memory", "ram", "volatil"}:
        return MemorySaver()

    ruta = Path(os.getenv("RUTA_MEMORIA_COORDINADOR", "data/coordinador.sqlite"))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    global _conexion
    _conexion = sqlite3.connect(str(ruta), check_same_thread=False)
    checkpointer = SqliteSaverAsincrono(_conexion)
    checkpointer.setup()
    return checkpointer


async def preparar_memoria(checkpointer) -> None:
    """Mantiene una interfaz común para el arranque asíncrono."""
    return None
