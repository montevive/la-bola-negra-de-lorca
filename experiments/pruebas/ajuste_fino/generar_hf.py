"""Generates with the LoRA in transformers (the training stack) to compare it with the llama.cpp output.

Runs in the Unsloth container (generar_hf.sh): python generar_hf.py <modelo> <adaptador> <encargos.json> <salida.json>
encargos.json is a list of {"sistema", "encargo"}. Generates each prompt with and without the LoRA, same seed.
"""

import json
import sys
import time

import torch
from peft import PeftModel
from unsloth import FastModel


def main() -> None:
    modelo_dir, adaptador, encargos, salida = sys.argv[1:5]
    modelo, proc = FastModel.from_pretrained(model_name=modelo_dir, max_seq_length=4096, load_in_4bit=True, full_finetuning=False)
    tok = getattr(proc, "tokenizer", proc)
    modelo = PeftModel.from_pretrained(modelo, adaptador)
    FastModel.for_inference(modelo)
    resultados = []
    for e in json.load(open(encargos)):
        prompt = tok.apply_chat_template([{"role": "system", "content": e["sistema"]}, {"role": "user", "content": e["encargo"]}],
                                         tokenize=False, add_generation_prompt=True)
        ids = tok(prompt, add_special_tokens=False, return_tensors="pt").to("cuda")
        ids["mm_token_type_ids"] = torch.zeros_like(ids["input_ids"])
        for con_lora in (True, False):
            torch.manual_seed(7)
            inicio = time.time()
            if con_lora:
                out = modelo.generate(**ids, max_new_tokens=400, do_sample=True, temperature=0.8, top_p=0.95)
            else:
                with modelo.disable_adapter():
                    out = modelo.generate(**ids, max_new_tokens=400, do_sample=True, temperature=0.8, top_p=0.95)
            texto = tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True)
            resultados.append({"encargo": e["encargo"], "lora": con_lora, "texto": texto, "segundos": round(time.time() - inicio, 1)})
            print(json.dumps(resultados[-1], ensure_ascii=False), flush=True)
    json.dump(resultados, open(salida, "w"), ensure_ascii=False, indent=1)
    print("OK", flush=True)


if __name__ == "__main__":
    main()
