"""Loss of Gemma 4 31B (instruct, 4-bit) on the same Lorca texts, raw and inside its chat format.

Runs inside the Unsloth container, like prueba_unsloth.sh: python perdida_formato.py <modelo> <evaluacion.jsonl> [n]
Raw, the loss is that of the whole text. In chat, the text is split in half: the first half goes in the user
turn («Continúa este texto tuyo») and the loss is only that of the second half, in the model turn.
"""

from unsloth import FastModel  # before transformers

import json
import sys

import torch

SISTEMA = ("Eres Federico García Lorca en el verano de 1936, en la Huerta de San Vicente. Escribes versos tuyos, con tu voz: "
           "imágenes concretas de la Vega, de Granada y de la casa, metáforas sorprendentes, nada de explicaciones. "
           "Devuelve solo el poema, con su título, sin comentarios.")


def perdida(modelo, ids: list[int], desde: int) -> float:
    x = torch.tensor([ids]).cuda()
    etiquetas = x.clone()
    etiquetas[0, :desde] = -100
    with torch.no_grad():
        return modelo(input_ids=x, labels=etiquetas, mm_token_type_ids=torch.zeros_like(x)).loss.item()


def main() -> None:
    ruta_modelo, ruta_eval = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    modelo, proc = FastModel.from_pretrained(model_name=ruta_modelo, max_seq_length=4096, load_in_4bit=True)
    tok = getattr(proc, "tokenizer", proc)
    FastModel.for_inference(modelo)
    textos = [r["texto"] for r in map(json.loads, open(ruta_eval)) if r["tipo"] == "texto"][:n]
    filas = []
    for t in textos:
        parrafos = t.split("\n\n")
        mitad = max(1, len(parrafos) // 2)
        inicio, resto = "\n\n".join(parrafos[:mitad]), "\n\n".join(parrafos[mitad:])
        crudo = tok(t, add_special_tokens=True).input_ids
        prompt = tok.apply_chat_template(
            [{"role": "system", "content": SISTEMA}, {"role": "user", "content": f"Continúa este texto tuyo:\n\n{inicio}"}],
            tokenize=False, add_generation_prompt=True)
        p = tok(prompt, add_special_tokens=False).input_ids
        r = tok(resto + "<turn|>\n", add_special_tokens=False).input_ids
        crudo_resto = tok(inicio + "\n\n" + resto, add_special_tokens=True).input_ids
        desde_resto = len(tok(inicio + "\n\n", add_special_tokens=True).input_ids)
        filas.append((perdida(modelo, crudo, 1), perdida(modelo, crudo_resto, desde_resto), perdida(modelo, p + r, len(p))))
        print(f"crudo todo {filas[-1][0]:.3f} | crudo 2.ª mitad {filas[-1][1]:.3f} | chat 2.ª mitad {filas[-1][2]:.3f}", flush=True)
    medias = [sum(f[i] for f in filas) / len(filas) for i in range(3)]
    print(f"MEDIA crudo todo {medias[0]:.3f} | crudo 2.ª mitad {medias[1]:.3f} | chat 2.ª mitad {medias[2]:.3f}", flush=True)


if __name__ == "__main__":
    main()
