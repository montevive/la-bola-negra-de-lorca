"""Replaces a line in a voice reference: silences [from, to] of the mix and pastes the new audio there.
Useful when the animatic voice mispronounces a word (e.g. «azajar»): that line is regenerated with
seed_audio and the character's voice, spelling the word as it sounds («azaar»), and pasted in place without
moving the rest.

Usage: uv run --with numpy python sustituir_replica.py mezcla.mp3 nueva.mp3 salida.mp3 <from> <to>
"""
import sys, subprocess, numpy as np
mezcla, nueva, salida, desde, hasta = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
def leer(r):
    b = subprocess.run(["ffmpeg","-v","error","-i",r,"-f","f32le","-ac","1","-ar","44100","-"],capture_output=True,check=True).stdout
    return np.frombuffer(b, np.float32).copy()
a, n = leer(mezcla), leer(nueva)
i, j = int(desde*44100), int(hasta*44100)
a[i:j] = 0
fin = min(len(a), i+len(n)); a[i:fin] += n[:fin-i]
subprocess.run(["ffmpeg","-v","error","-y","-f","f32le","-ac","1","-ar","44100","-i","-","-c:a","libmp3lame","-q:a","3",salida],input=a.tobytes(),check=True)
