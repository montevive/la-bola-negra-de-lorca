"""Generates the same prompts with several models: llama.cpp (base and LoRA) and Anthropic (Sonnet and Opus)."""

import json
import urllib.request

from ajuste_fino.encargos import SISTEMA, texto_de


def generar_llama(url: str, sistema: str, encargo: str, semilla: int, max_tokens: int = 1500, modelo: str = "") -> str:
    # The model name selects with or without LoRA on the transformers server (servir_hf.py)
    cuerpo = {"model": modelo, "temperature": 0.8, "top_p": 0.95, "max_tokens": max_tokens, "seed": semilla,
              "chat_template_kwargs": {"enable_thinking": False},
              "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": encargo}]}
    peticion = urllib.request.Request(f"{url}/v1/chat/completions", json.dumps(cuerpo).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(peticion, timeout=900))["choices"][0]["message"]["content"] or ""


def generar_anthropic(cliente, modelo: str, sistema: str, encargo: str, intentos: int = 3) -> str:
    # Sonnet and Opus reason before writing: Sonnet once spent 16000 tokens reasoning without finishing the text,
    # so a truncated or textless response is requested again
    for intento in range(intentos):
        mensaje = cliente.messages.create(model=modelo, max_tokens=16000, system=sistema, messages=[{"role": "user", "content": encargo}])
        try:
            return texto_de(mensaje)
        except ValueError:
            if intento == intentos - 1:
                raise


def encargos_reservados(registros: list[dict], n: int) -> list[dict]:
    return [r for r in registros if r["tipo"] == "encargo" and r["sistema"] == SISTEMA][:n]
