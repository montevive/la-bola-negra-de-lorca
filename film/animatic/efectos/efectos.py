"""MMAudio sound effects for the animatic, from text only (no video).

Runs on the GPU machine with the ~/lorca-audio environment:
  ~/lorca-audio/.venv/bin/python efectos.py <output folder> [name …]
Writes one <nombre>.wav (44.1 kHz) per effect in EFECTOS (or only for the named ones).
"""

import sys
from pathlib import Path

import soundfile
import torch
from mmaudio.eval_utils import ModelConfig, all_model_cfg, generate
from mmaudio.model.flow_matching import FlowMatching
from mmaudio.model.networks import MMAudio, get_my_mmaudio
from mmaudio.model.utils.features_utils import FeaturesUtils

NEGATIVO = "music, singing, speech, voices, talking, narration"
EFECTOS = {   # name: (description, seconds[, own negative prompt, if the general one excludes exactly what is wanted])
    "llamar-puerta": ("three soft knocks with the knuckles on a heavy wooden door, quiet room", 2.0),
    "puerta-cierra": ("a heavy wooden door closing softly, the latch clicks", 1.5),
    "pagina": ("a large newspaper page turned slowly, dry paper rustle", 1.5),
    "golpecitos": ("two light taps of a fingertip on the glass of an old barometer", 1.0),
    "timbre": ("a small brass hand bell rung once on a wooden desk", 1.5),
    "pasos-pasillo": ("quick footsteps walking away down a long wooden corridor, fading out", 3.0),
    "campanadas-3": ("an old pendulum wall clock striking three times, slow chimes, quiet room", 3.5),
    "campanadas-4": ("an old pendulum wall clock striking four times, slow chimes, quiet room", 4.5),
    "campanilla": ("a small bell on a garden gate rings downstairs, heard from inside a house", 1.5),
    "pasos-escalera": ("footsteps going up wooden stairs slowly inside a house, then fading", 3.0),
    "vals": ("an out of tune upright piano playing two bars of a slow waltz and stopping abruptly", 4.0, "speech, voices, singing"),
    "interruptor": ("an old porcelain light switch clicked off in a small room", 1.0),
    "motor-llega": ("an old car engine approaching on a street and stopping, idling, then turned off", 5.0),
    "motor-se-va": ("an old car engine starting and driving away down the street, fading out", 6.0),
    "bolas": ("wooden balls poured from a small drawer onto a felt table, rolling softly", 2.0),
    "risas": ("young people laughing and calling out far away outside in the snow", 4.0, "music, singing"),
    "ventana": ("a small wooden window opened in the cold night, creaking hinges", 1.5),
    "viento": ("cold mountain wind at night, light snow falling, very quiet", 6.0),
}


def main() -> None:
    salida = Path(sys.argv[1])
    salida.mkdir(parents=True, exist_ok=True)
    nombres = sys.argv[2:] or list(EFECTOS)
    modelo: ModelConfig = all_model_cfg["large_44k_v2"]
    modelo.download_if_needed()
    seq_cfg = modelo.seq_cfg
    disp, tipo = "cuda", torch.bfloat16
    net: MMAudio = get_my_mmaudio(modelo.model_name).to(disp, tipo).eval()
    net.load_weights(torch.load(modelo.model_path, map_location=disp, weights_only=True))
    fm = FlowMatching(min_sigma=0, inference_mode="euler", num_steps=25)
    utilidades = FeaturesUtils(tod_vae_ckpt=modelo.vae_path, synchformer_ckpt=modelo.synchformer_ckpt,
                               enable_conditions=True, mode=modelo.mode,
                               bigvgan_vocoder_ckpt=modelo.bigvgan_16k_path, need_vae_encoder=False).to(disp, tipo).eval()
    for nombre in nombres:
        texto, segundos, *resto = EFECTOS[nombre]
        negativo = resto[0] if resto else NEGATIVO
        seq_cfg.duration = segundos
        net.update_seq_lengths(seq_cfg.latent_seq_len, seq_cfg.clip_seq_len, seq_cfg.sync_seq_len)
        rng = torch.Generator(device=disp)
        rng.manual_seed(42)
        with torch.no_grad():
            audio = generate(None, None, [texto], negative_text=[negativo], feature_utils=utilidades, net=net, fm=fm,
                             rng=rng, cfg_strength=4.5)
        soundfile.write(salida / f"{nombre}.wav", audio.float().cpu()[0].numpy().T, seq_cfg.sampling_rate)
        print(f"{nombre} {segundos:.1f} s", flush=True)
    print("OK", flush=True)


if __name__ == "__main__":
    main()
