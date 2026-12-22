"""All the tools that transcribe use Whisper large-v3, the model that understands Spanish best."""

import re
from pathlib import Path

ANIMATICA = Path(__file__).resolve().parent.parent
# In the published copy, final/ is editing/, the skill scripts are in review/ and dialogo/ is not included
MONTAJE = next(d for d in (ANIMATICA.parent / "final", ANIMATICA.parent / "editing") if d.is_dir())
PALABRAS = (ANIMATICA / "../../../../.claude/skills/escena-seedance/scripts/palabras.py").resolve()
if not PALABRAS.is_file():
    PALABRAS = ANIMATICA.parent / "review" / "palabras.py"
DIALOGO = ANIMATICA.parent / "dialogo"
ARCHIVOS = [ANIMATICA / "animatica.py", MONTAJE / "cobertura.py", MONTAJE / "oir.py", MONTAJE / "recortes.py",
            *([DIALOGO / "comprobar.py"] if DIALOGO.is_dir() else []), PALABRAS]


def test_todas_usan_large_v3():
    modelos = {a.name: re.findall(r'WhisperModel\(\s*"([^"]+)"', a.read_text(encoding="utf-8")) for a in ARCHIVOS}
    assert all(modelos.values()), f"sin WhisperModel: {[n for n, m in modelos.items() if not m]}"
    otros = {n: m for n, m in modelos.items() if set(m) != {"large-v3"}}
    assert not otros, f"modelos que no son large-v3: {otros}"
