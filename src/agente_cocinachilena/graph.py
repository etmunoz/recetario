# --8<-- encabezado-grupo
# Archivo: src/agente_cocinachilena/graph.py
# Objetivo: Agente de cocina chilena · expuesto por A2A NATIVO (molde de viajes/Ezequiel).
# Grupo del curso: Fabio Durán - Gustavo Reyes - Ezequiel Muñoz
# Creación: 20261110 2013
# Última modificación: 20261111 2049
# --8<-- fin-encabezado-grupo

"""Agente de cocina chilena · expuesto por A2A NATIVO (molde de viajes/Ezequiel)."""
import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware, ToolCallLimitMiddleware
from langchain_google_genai import ChatGoogleGenerativeAI

from src.agente_cocinachilena.herramientas import HERRAMIENTAS
from src.agente_cocinachilena.prompts import SYSTEM_COCINA

load_dotenv()

from src.config import bootstrap  # noqa: F401,E402  (ajustes web -> entorno; .env gana)
modelo = ChatGoogleGenerativeAI(model=os.environ.get("MODELO", "gemini-3.5-flash-lite"))

# DOC-G11 · el tope de pasos del agente, que es el grafo que SÍ itera.
#
# `create_agent` es un bucle modelo -> herramienta -> modelo, y cada vuelta es una llamada al modelo
# que se paga. Hasta el 2026-12-02 su unico techo era el de LangGraph por omision: el limite propio
# del proyecto se habia puesto en el grafo del COORDINADOR, que es aciclico y no podia iterar nunca.
#
# Va como MIDDLEWARE y no como `recursion_limit` por un motivo concreto: a este agente lo invoca
# `langgraph dev` por A2A, y el `config` de esa invocacion es suyo, no nuestro. Un middleware se
# aplica adentro del agente y no depende de quien lo llame.
#
# exit_behavior="end": al tope se llega por una consulta enredada, no por un ataque. Es mejor
# devolver lo que se tenga que lanzar una excepcion que el usuario lee como una caida.
from src.api.limites import MAX_LLAMADAS_A_HERRAMIENTAS, MAX_LLAMADAS_AL_MODELO  # noqa: E402

graph = create_agent(
    model=modelo,
    tools=HERRAMIENTAS,
    system_prompt=SYSTEM_COCINA,
    name="agente_cocinachilena",
    middleware=[
        ModelCallLimitMiddleware(run_limit=MAX_LLAMADAS_AL_MODELO, exit_behavior="end"),
        ToolCallLimitMiddleware(run_limit=MAX_LLAMADAS_A_HERRAMIENTAS, exit_behavior="end"),
    ],
)
