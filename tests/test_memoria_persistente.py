"""Prueba de memoria SQLite compartida entre dos procesos."""

import os
import subprocess
import sys


CODIGO_PROCESO = r'''
import sys
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from src.coordinador.memoria import crear_checkpointer

texto = sys.argv[1]

def registrar(estado):
    previos = [mensaje.content for mensaje in estado["messages"] if isinstance(mensaje, HumanMessage)]
    return {"messages": [AIMessage(content="historial=" + " | ".join(previos))]}

grafo = StateGraph(MessagesState)
grafo.add_node("registrar", registrar)
grafo.add_edge(START, "registrar")
grafo.add_edge("registrar", END)
ejecutable = grafo.compile(checkpointer=crear_checkpointer())
resultado = ejecutable.invoke(
    {"messages": [HumanMessage(content=texto)]},
    config={"configurable": {"thread_id": "hilo-t08"}},
)
print(resultado["messages"][-1].content)
'''


def test_memoria_sqlite_se_recupera_en_un_segundo_proceso(tmp_path):
    ruta = tmp_path / "memoria.sqlite"
    entorno = os.environ.copy()
    entorno["MEMORIA_COORDINADOR"] = "sqlite"
    entorno["RUTA_MEMORIA_COORDINADOR"] = str(ruta)

    primero = subprocess.run(
        [sys.executable, "-c", CODIGO_PROCESO, "primer mensaje"],
        env=entorno,
        capture_output=True,
        text=True,
        check=True,
    )
    segundo = subprocess.run(
        [sys.executable, "-c", CODIGO_PROCESO, "segundo mensaje"],
        env=entorno,
        capture_output=True,
        text=True,
        check=True,
    )

    assert "historial=primer mensaje" in primero.stdout
    assert "historial=primer mensaje | segundo mensaje" in segundo.stdout
