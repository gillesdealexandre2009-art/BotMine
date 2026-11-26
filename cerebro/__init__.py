"""Cérebro v2 da Kiza: lógica pura (sem Discord) em módulos pequenos e testáveis.

Hoje contém a camada de provedores (`provedores`): vários serviços de IA (Google, NVIDIA, Groq, OpenRouter, Vercel) atrás de uma
interface só, com cadeia de reserva, limite de requisições por minuto e disjuntor. O `cogs/cerebro.py` continua sendo a casca do Discord.
"""
