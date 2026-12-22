"""Training test: Gemma 4 31B LoRA on the DGX Spark, in BF16 or 4-bit (QLoRA). Measures memory and speed; no real training."""

import os
import sys
import threading
import time

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

MODELO = sys.argv[1]
TEXTO = sys.argv[2]
SEQS = [int(s) for s in sys.argv[3].split(",")]
PASOS = int(sys.argv[4])
CUATRO_BITS = len(sys.argv) > 5 and sys.argv[5] == "4bit"
MIN_LIBRE_GB = 8


def meminfo() -> dict[str, float]:
    with open("/proc/meminfo") as f:
        return {l.split(":")[0]: int(l.split()[1]) / 1024**2 for l in f}


def libre_gb() -> float:
    return meminfo()["MemAvailable"]


def vigilante() -> None:
    minimo = 999.0
    ultimo = 0.0
    while True:
        m = meminfo()
        libre = m["MemAvailable"]
        if time.time() - ultimo > 10:
            ultimo = time.time()
            print(
                f"[mem] disponible {libre:.1f} libre {m['MemFree']:.1f} caché {m['Cached']:.1f} "
                f"torch {torch.cuda.memory_allocated() / 1024**3:.1f} GB",
                flush=True,
            )
        minimo = min(minimo, libre)
        vigilante.minimo = minimo
        if libre < MIN_LIBRE_GB:
            print(f"ABORTO: solo quedan {libre:.1f} GB libres", flush=True)
            os._exit(3)
        time.sleep(0.5)


vigilante.minimo = 999.0
threading.Thread(target=vigilante, daemon=True).start()
print(f"libre al empezar: {libre_gb():.1f} GB", flush=True)

t0 = time.time()
tok = AutoTokenizer.from_pretrained(MODELO)
cuant = (
    BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
        llm_int8_skip_modules=["vision_tower", "audio_tower", "embed_vision", "embed_audio", "lm_head"],
    )
    if CUATRO_BITS
    else None
)
modelo = AutoModelForCausalLM.from_pretrained(
    MODELO, dtype=torch.bfloat16, device_map="cuda", quantization_config=cuant
)
print(f"cargado {type(modelo).__name__} en {time.time() - t0:.0f} s; libre: {libre_gb():.1f} GB", flush=True)

modelo.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
modelo.enable_input_require_grads()
config = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.0,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    exclude_modules=r".*(vision|audio).*",
    task_type="CAUSAL_LM",
)
modelo = get_peft_model(modelo, config)
modelo.print_trainable_parameters()
opt = torch.optim.AdamW([p for p in modelo.parameters() if p.requires_grad], lr=1e-4)

ids = tok(open(TEXTO).read(), return_tensors="pt").input_ids[0]
print(f"texto: {len(ids)} tokens", flush=True)

modelo.train()
for seq in SEQS:
    trozo = ids[:seq].repeat((seq + len(ids) - 1) // len(ids))[:seq] if len(ids) < seq else ids[:seq]
    x = trozo.unsqueeze(0).cuda()
    torch.cuda.reset_peak_memory_stats()
    tiempos = []
    for paso in range(PASOS):
        torch.cuda.synchronize()
        t = time.time()
        perdida = modelo(input_ids=x, labels=x, mm_token_type_ids=torch.zeros_like(x)).loss
        perdida.backward()
        opt.step()
        opt.zero_grad(set_to_none=True)
        torch.cuda.synchronize()
        tiempos.append(time.time() - t)
        print(f"  seq {seq} paso {paso}: {tiempos[-1]:.1f} s, pérdida {perdida.item():.3f}", flush=True)
    medio = sum(tiempos[1:]) / max(1, len(tiempos) - 1)
    print(
        f"seq {seq}: {medio:.1f} s/paso, {seq / medio:.0f} tok/s, "
        f"pico torch {torch.cuda.max_memory_allocated() / 1024**3:.1f} GB, "
        f"mínimo libre en el sistema {vigilante.minimo:.1f} GB",
        flush=True,
    )
print("OK", flush=True)
