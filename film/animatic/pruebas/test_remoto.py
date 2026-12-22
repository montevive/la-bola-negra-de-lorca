import os
import subprocess
import sys
from pathlib import Path

import pytest

import labios
import remoto

AQUI = Path(__file__).resolve().parent.parent


def test_potencia_ok_con_una_gpu_vale_cualquier_limite():
    assert remoto.potencia_ok("300.00\n300.00\n")             # only GPU 0 is used
    assert remoto.potencia_ok("200.00")
    assert not remoto.potencia_ok("")                       # no response from nvidia-smi


def test_potencia_ok_con_las_dos_gpu_hace_falta_200_w():
    assert remoto.potencia_ok("200.00\n200.00\n", gpus=2)
    assert remoto.potencia_ok("180.00\n200.00", gpus=2)
    assert not remoto.potencia_ok("300.00\n200.00", gpus=2)
    assert not remoto.potencia_ok("200.00", gpus=2)         # both GPUs are expected


def _sin_red(*args, **kwargs):
    raise AssertionError(f"no se llama a ninguna orden: {args}")


def test_sin_animatica_host_se_usa_esta_maquina_y_se_dice_por_que(monkeypatch, capsys):
    monkeypatch.setattr(remoto, "HOST", "")
    monkeypatch.setattr(remoto.subprocess, "run", _sin_red)
    assert not remoto.disponible()
    assert labios.transcriptor().__module__ == "labios"       # the local one
    aviso = capsys.readouterr().out
    assert "ANIMATICA_HOST no está definida" in aviso and "en esta máquina" in aviso
    assert "no responde" not in aviso
    with pytest.raises(RuntimeError, match="ANIMATICA_HOST no está definida"):
        remoto.transcribir([])


def test_con_animatica_host_que_no_responde_se_dice_que_no_responde(monkeypatch, capsys):
    def sin_respuesta(orden, **kwargs):
        assert orden[0] == "ssh" and "gpu.invalid" in orden
        return subprocess.CompletedProcess(orden, 255, "", "")
    monkeypatch.setattr(remoto, "HOST", "gpu.invalid")
    monkeypatch.setattr(remoto.subprocess, "run", sin_respuesta)
    assert labios.transcriptor().__module__ == "labios"
    aviso = capsys.readouterr().out
    assert "gpu.invalid no responde" in aviso and "ANIMATICA_HOST" not in aviso
    with pytest.raises(RuntimeError, match="gpu.invalid no responde: no se lanza allí"):
        remoto.transcribir([])


def test_el_nombre_de_la_maquina_sale_de_animatica_host():
    for entorno, esperado in (({"ANIMATICA_HOST": "gpu.invalid"}, "gpu.invalid"), ({}, "")):
        limpio = {k: v for k, v in os.environ.items() if k != "ANIMATICA_HOST"} | entorno
        r = subprocess.run([sys.executable, "-c", "import remoto; print(remoto.HOST)"], env=limpio, cwd=AQUI,
                           capture_output=True, text=True, check=True)
        assert r.stdout.strip() == esperado
