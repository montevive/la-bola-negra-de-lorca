"""Smoke test with Unsloth: QLoRA of Gemma 4 31B on the DGX Spark. Same loop and measurements as prueba_lora.py."""

from unsloth import FastModel  # before transformers

import os
import sys
import threading
import time

import torch

MODELO = sys.argv[1]
TEXTO = sys.argv[2]
SEQS = [int(s) for s in sys.argv[3].split(",")]
PASOS = int(sys.argv[4])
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
modelo, proc = FastModel.from_pretrained(
    model_name=MODELO, max_seq_length=max(SEQS), load_in_4bit=True, full_finetuning=False
)
tok = getattr(proc, "tokenizer", proc)
print(f"cargado {type(modelo).__name__} en {time.time() - t0:.0f} s; libre: {libre_gb():.1f} GB", flush=True)

modelo = FastModel.get_peft_model(
    modelo,
    finetune_vision_layers=False,
    finetune_language_layers=True,
    finetune_attention_modules=True,
    finetune_mlp_modules=True,
    r=16,
    lora_alpha=32,
    lora_dropout=0,
    bias="none",
    use_gradient_checkpointing="unsloth",
)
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
        try:
            perdida = modelo(input_ids=x, labels=x, mm_token_type_ids=torch.zeros_like(x)).loss
        except TypeError:
            perdida = modelo(input_ids=x, labels=x).loss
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
