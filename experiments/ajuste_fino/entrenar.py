"""Trains the Gemma 4 31B LoRA with Unsloth (QLoRA). Runs inside unsloth/unsloth:dgxspark-latest; see scripts/ajuste_fino/entrenar.sh."""

from unsloth import FastModel  # before transformers

import argparse
import json
import math
import os
import sys
import threading
import time
from pathlib import Path

import torch
from transformers import EarlyStoppingCallback, Trainer, TrainingArguments

sys.path.insert(0, "/repo")
from ajuste_fino.conjunto import enmascarar, leer_jsonl  # noqa: E402

MIN_LIBRE_GB = 8


def vigilante() -> None:
    while True:
        with open("/proc/meminfo") as f:
            libre = next(int(l.split()[1]) for l in f if l.startswith("MemAvailable:")) / 1024**2
        if libre < MIN_LIBRE_GB:
            print(f"ABORTO: solo quedan {libre:.1f} GB libres", flush=True)
            os._exit(3)
        time.sleep(1)


def tokenizar(registros: list[dict], tok, max_tokens: int) -> tuple[list[dict], int]:
    ejemplos, descartados = [], 0
    for r in registros:
        if r["tipo"] == "texto":
            ids = tok(r["texto"], add_special_tokens=True).input_ids + [tok.eos_token_id]
            input_ids, labels = ids, list(ids)
        else:
            prompt = tok.apply_chat_template(
                [{"role": "system", "content": r["sistema"]}, {"role": "user", "content": r["encargo"]}],
                tokenize=False, add_generation_prompt=True,
            )
            input_ids, labels = enmascarar(
                tok(prompt, add_special_tokens=False).input_ids,
                tok(r["respuesta"] + "<turn|>\n", add_special_tokens=False).input_ids,
            )
        if len(input_ids) > max_tokens:
            descartados += 1
            continue
        ejemplos.append({"input_ids": input_ids, "labels": labels})
    return ejemplos, descartados


def colacionar(lote: list[dict], pad_id: int) -> dict:
    n = max(len(e["input_ids"]) for e in lote)
    ids = torch.full((len(lote), n), pad_id)
    labels = torch.full((len(lote), n), -100)
    atencion = torch.zeros((len(lote), n), dtype=torch.long)
    for i, e in enumerate(lote):
        k = len(e["input_ids"])
        ids[i, :k] = torch.tensor(e["input_ids"])
        labels[i, :k] = torch.tensor(e["labels"])
        atencion[i, :k] = 1
    return {"input_ids": ids, "labels": labels, "attention_mask": atencion, "mm_token_type_ids": torch.zeros_like(ids)}


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--modelo", required=True)
    a.add_argument("--datos", required=True)
    a.add_argument("--salida", required=True)
    a.add_argument("--max-tokens", type=int, default=4096)
    a.add_argument("--pasadas", type=float, default=2)
    a.add_argument("--max-pasos", type=int, default=-1)
    a.add_argument("--cada", type=int, default=50, help="steps between evaluations and checkpoints")
    args = a.parse_args()
    threading.Thread(target=vigilante, daemon=True).start()
    salida = Path(args.salida)

    modelo, proc = FastModel.from_pretrained(model_name=args.modelo, max_seq_length=args.max_tokens, load_in_4bit=True, full_finetuning=False)
    tok = getattr(proc, "tokenizer", proc)
    modelo = FastModel.get_peft_model(
        modelo, finetune_vision_layers=False, finetune_language_layers=True, finetune_attention_modules=True,
        finetune_mlp_modules=True, r=16, lora_alpha=32, lora_dropout=0, bias="none",
        use_gradient_checkpointing="unsloth", random_state=3407,
    )

    entrenamiento, desc_e = tokenizar(leer_jsonl(Path(args.datos) / "entrenamiento.jsonl"), tok, args.max_tokens)
    evaluacion, desc_v = tokenizar(leer_jsonl(Path(args.datos) / "evaluacion.jsonl"), tok, args.max_tokens)
    tokens = sum(len(e["input_ids"]) for e in entrenamiento)
    print(f"{len(entrenamiento)} ejemplos ({tokens} tokens), {len(evaluacion)} de evaluación, {desc_e + desc_v} descartados", flush=True)

    pasos_totales = math.ceil(len(entrenamiento) / 8 * args.pasadas) if args.max_pasos < 0 else args.max_pasos
    entrenador = Trainer(
        model=modelo,
        args=TrainingArguments(
            output_dir=str(salida / "checkpoints"), per_device_train_batch_size=1, per_device_eval_batch_size=1,
            gradient_accumulation_steps=8, learning_rate=2e-4, lr_scheduler_type="cosine",
            warmup_steps=max(1, int(0.03 * pasos_totales)), num_train_epochs=args.pasadas, max_steps=args.max_pasos,
            logging_steps=5, eval_strategy="steps", eval_steps=args.cada, save_strategy="steps", save_steps=args.cada,
            save_total_limit=2, load_best_model_at_end=True, metric_for_best_model="eval_loss", greater_is_better=False,
            bf16=True, optim="adamw_8bit", remove_unused_columns=False, report_to="none", seed=3407,
        ),
        train_dataset=entrenamiento,
        eval_dataset=evaluacion,
        data_collator=lambda lote: colacionar(lote, tok.pad_token_id),
        callbacks=[EarlyStoppingCallback(early_stopping_patience=2)],
    )
    eval_base = entrenador.evaluate()
    print(f"pérdida en las reservadas antes de entrenar: {eval_base['eval_loss']:.4f}", flush=True)
    entrenador.train()
    entrenador.save_model(str(salida / "adaptador"))
    (salida / "metricas.json").write_text(json.dumps(
        {"eval_base": eval_base, "historial": entrenador.state.log_history, "descartados": desc_e + desc_v, "tokens": tokens}, indent=1))
    print("OK", flush=True)


if __name__ == "__main__":
    main()
