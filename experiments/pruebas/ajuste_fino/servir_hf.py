"""Serves the LoRA with transformers (the training stack) behind an API compatible with that of llama.cpp.

llama.cpp breaks this LoRA on the Q4_K base («de la marfil y de laSares»), and transformers does not.
This way prueba_versos.py and `comparar` work unchanged. With a model name containing «base» it generates
without the LoRA, on the same stack, for a like-for-like comparison.

Runs in the Unsloth container (servir_hf.sh): python servir_hf.py <modelo> <adaptador> <puerto>
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

import torch
from peft import PeftModel
from unsloth import FastModel

modelo_dir, adaptador, puerto = sys.argv[1], sys.argv[2], int(sys.argv[3])
modelo, proc = FastModel.from_pretrained(model_name=modelo_dir, max_seq_length=8192, load_in_4bit=True, full_finetuning=False)
tok = getattr(proc, "tokenizer", proc)
modelo = PeftModel.from_pretrained(modelo, adaptador)
FastModel.for_inference(modelo)


def generar(p: dict) -> tuple[str, int]:
    prompt = tok.apply_chat_template(p["messages"], tokenize=False, add_generation_prompt=True,
                                     **p.get("chat_template_kwargs", {"enable_thinking": False}))
    ids = tok(prompt, add_special_tokens=False, return_tensors="pt").to("cuda")
    ids["mm_token_type_ids"] = torch.zeros_like(ids["input_ids"])
    torch.manual_seed(p.get("seed", 7))
    opciones = dict(max_new_tokens=p.get("max_tokens", 1500), do_sample=True,
                    temperature=p.get("temperature", 0.8), top_p=p.get("top_p", 0.95))
    if "base" in p.get("model", ""):
        with modelo.disable_adapter():
            out = modelo.generate(**ids, **opciones)
    else:
        out = modelo.generate(**ids, **opciones)
    nuevos = out[0, ids["input_ids"].shape[1]:]
    return tok.decode(nuevos, skip_special_tokens=True), len(nuevos)


class Manejador(BaseHTTPRequestHandler):
    def responder(self, cuerpo: dict) -> None:
        datos = json.dumps(cuerpo, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self) -> None:
        self.responder({"status": "ok"})

    def do_POST(self) -> None:
        p = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        texto, n = generar(p)
        self.responder({"choices": [{"message": {"role": "assistant", "content": texto}, "finish_reason": "stop"}],
                        "usage": {"completion_tokens": n}, "model": p.get("model", "")})


print(f"listo en el puerto {puerto}", flush=True)
HTTPServer(("0.0.0.0", puerto), Manejador).serve_forever()
