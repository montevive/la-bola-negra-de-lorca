"""Cost in dollars of a response from its `usage` (prices per million tokens)."""

PRECIOS = {
    "claude-sonnet-5-5": {"entrada": 2.0, "salida": 10.0, "cache_lectura": 0.10, "cache_5m": 2.50, "cache_1h": 4.0},
    "claude-sonnet-5": {"entrada": 2.0, "salida": 10.0, "cache_lectura": 0.20, "cache_5m": 2.50, "cache_1h": 4.0},
    "claude-opus-5-5": {"entrada": 4.0, "salida": 20.0, "cache_lectura": 0.20, "cache_5m": 5.0, "cache_1h": 8.0},
    "claude-haiku-4-5": {"entrada": 1.0, "salida": 5.0, "cache_lectura": 0.10, "cache_5m": 1.25, "cache_1h": 2.0},
}


def _tokens(usage: dict) -> dict:
    creacion = usage.get("cache_creation") or {}
    total_creacion = usage.get("cache_creation_input_tokens") or 0
    c1h = creacion.get("ephemeral_1h_input_tokens") or 0
    c5m = creacion.get("ephemeral_5m_input_tokens")
    if c5m is None:
        c5m = max(0, total_creacion - c1h)
    return {
        "entrada": usage.get("input_tokens") or 0,
        "salida": usage.get("output_tokens") or 0,
        "cache_lectura": usage.get("cache_read_input_tokens") or 0,
        "cache_5m": c5m,
        "cache_1h": c1h,
    }


def coste(usage: dict, modelo: str) -> tuple[float, dict]:
    """Returns (usd, tokens). If there were several iterations (fallback), adds up each one at its own price."""
    iteraciones = usage.get("iterations") or []
    partes = [(it, it.get("model") or modelo) for it in iteraciones] or [(usage, modelo)]
    usd, totales = 0.0, {k: 0 for k in ("entrada", "salida", "cache_lectura", "cache_5m", "cache_1h")}
    for parte, mod in partes:
        precio = PRECIOS.get(mod, PRECIOS["claude-sonnet-5-5"])
        tokens = _tokens(parte)
        usd += sum(tokens[k] * precio[k] for k in tokens) / 1_000_000
        for k in totales:
            totales[k] += tokens[k]
    return round(usd, 6), totales
