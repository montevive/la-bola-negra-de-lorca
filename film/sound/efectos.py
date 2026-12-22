"""Sound effects synced to each shot of the trailer, with MMAudio (video + text → audio).

Runs on the GPU machine with the ~/lorca-audio environment (torch + MMAudio):
  ~/lorca-audio/.venv/bin/python efectos.py <folder of NN.mp4 shots> <output folder>
Leaves one NN.wav (44.1 kHz, mono) per shot, with the same duration as the video.
"""

import sys
from pathlib import Path

import soundfile
import torch
from mmaudio.eval_utils import ModelConfig, all_model_cfg, generate, load_video
from mmaudio.model.flow_matching import FlowMatching
from mmaudio.model.networks import MMAudio, get_my_mmaudio
from mmaudio.model.utils.features_utils import FeaturesUtils

NEGATIVO = "music, singing, speech, voices, talking, narration"
# What is heard in each shot, taken from the stage directions of the play
EFECTOS = {
    "01": "quiet residential street in spring, distant birds, gentle breeze in orange trees, faint church bell far away",
    "02": "slow ticking of an old pendulum wall clock in a quiet room, distant street sounds through a balcony",
    "03": "rustle of flower branches being placed in a glass vase, quiet room, ticking clock",
    "04": "quiet room tone, very faint clock ticking, soft cloth rustle",
    "05": "fingers tapping once on a wooden desk, paper sliding, quiet study, distant clock",
    "06": "newspaper pages rustling and being folded, quiet study",
    "07": "two soft taps on the glass of a barometer, quiet study, distant clock",
    "08": "leather suitcase straps pulled tight, metal buckle clicking shut, quiet room at night",
    "09": "slow footsteps on a wooden floor in a dark corridor, night silence",
    "10": "large quiet room, wooden chairs being set down on a parquet floor, distant street",
    "11": "a small brass key placed on a felt table, quiet room",
    "12": "car engine idling on a quiet street, morning birds",
    "13": "wooden balls dropped onto a metal tray one by one, quiet room, rustling cloth",
    "14": "quiet large room, a newspaper page turning, distant street",
    "15": "a wooden ball rolling on felt and falling onto a wooden floor, quiet room",
    "16": "old car engine starting and driving away down the street, then silence",
    "17": "cold mountain wind over snow, distant crackling fire",
    "18": "quiet glazed gallery, cold wind outside, blanket rustle, a faint cough",
    "19": "muffled laughter outside, knuckles knocking on a window pane, footsteps in snow",
    "20": "wet laundry being hung on a line, steaming cauldron, cold wind over snow",
    "21": "night wind, stiff frozen fabric rustling, breathing in the cold",
    "22": "a wooden window opening and closing at night, wind",
    "23": "soft falling snow, quiet night wind",
    "24": "footsteps crunching in deep snow, howling night wind, heavy snowfall",
    "25": "silence of a snowy morning, very faint wind",
    "26": "paper being folded slowly, quiet room, faint wind outside",
    "27": "silence, faint wind, stiff fabric rustle",
}


def main() -> None:
    planos, salida = Path(sys.argv[1]), Path(sys.argv[2])
    salida.mkdir(parents=True, exist_ok=True)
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
    for num, texto in EFECTOS.items():
        video = planos / f"{num}.mp4"
        if not video.exists() or (salida / f"{num}.wav").exists():
            continue
        info = load_video(video, 8.0)
        seq_cfg.duration = info.duration_sec
        net.update_seq_lengths(seq_cfg.latent_seq_len, seq_cfg.clip_seq_len, seq_cfg.sync_seq_len)
        rng = torch.Generator(device=disp); rng.manual_seed(42)
        with torch.no_grad():
            audio = generate(info.clip_frames.unsqueeze(0), info.sync_frames.unsqueeze(0), [texto],
                             negative_text=[NEGATIVO], feature_utils=utilidades, net=net, fm=fm, rng=rng, cfg_strength=4.5)
        soundfile.write(salida / f"{num}.wav", audio.float().cpu()[0].numpy().T, seq_cfg.sampling_rate)
        print(f"{num} {info.duration_sec:.2f} s", flush=True)
    print("OK", flush=True)


if __name__ == "__main__":
    main()
