import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "assets"))

import polyhaven  # noqa: E402

BLEND, TEX = b"BLENDER-v405", b"JPG"


def md5(b):
    return hashlib.md5(b).hexdigest()


def servidor(blend=BLEND):
    info = {"blend": {"1k": {"blend": {"url": "https://dl/silla_1k.blend", "md5": md5(BLEND), "include": {
        "textures/silla_diff_1k.jpg": {"url": "https://dl/silla_diff_1k.jpg", "md5": md5(TEX)}}}}}}
    contenido = {"https://api.polyhaven.com/files/silla": json.dumps(info).encode(),
                 "https://dl/silla_1k.blend": blend, "https://dl/silla_diff_1k.jpg": TEX}
    pedidas = []

    def leer(url):
        pedidas.append(url)
        return contenido[url]
    return leer, pedidas


def test_descarga_blend_y_texturas(tmp_path):
    leer, pedidas = servidor()
    ruta = polyhaven.descargar("silla", cache=tmp_path, leer=leer)
    assert ruta == tmp_path / "silla" / "1k" / "silla_1k.blend" and ruta.read_bytes() == BLEND
    assert (ruta.parent / "textures" / "silla_diff_1k.jpg").read_bytes() == TEX


def test_segunda_vez_no_descarga(tmp_path):
    leer, pedidas = servidor()
    polyhaven.descargar("silla", cache=tmp_path, leer=leer)
    n = len(pedidas)
    polyhaven.descargar("silla", cache=tmp_path, leer=leer)
    assert len(pedidas) == n


def test_md5_que_no_cuadra_no_deja_blend(tmp_path):
    leer, _ = servidor(blend=b"cortado")
    with pytest.raises(ValueError, match="md5"):
        polyhaven.descargar("silla", cache=tmp_path, leer=leer)
    assert not (tmp_path / "silla" / "1k" / "silla_1k.blend").exists()


def servidor_textura(diff=b"DIFF"):
    info = {m: {"1k": {"jpg": {"url": f"https://dl/tela_{m}_1k.jpg", "md5": md5(b"DIFF" if m == "Diffuse" else m.encode())}}}
            for m in ("Diffuse", "nor_gl", "Rough")}
    contenido = {"https://api.polyhaven.com/files/tela": json.dumps(info).encode(), "https://dl/tela_Diffuse_1k.jpg": diff,
                 "https://dl/tela_nor_gl_1k.jpg": b"nor_gl", "https://dl/tela_Rough_1k.jpg": b"Rough"}
    pedidas = []

    def leer(url):
        pedidas.append(url)
        return contenido[url]
    return leer, pedidas


def test_textura_tres_mapas_y_cache(tmp_path):
    leer, pedidas = servidor_textura()
    mapas = polyhaven.descargar_textura("tela", cache=tmp_path, leer=leer)
    assert set(mapas) == {"Diffuse", "nor_gl", "Rough"} and mapas["Diffuse"].read_bytes() == b"DIFF"
    n = len(pedidas)
    assert polyhaven.descargar_textura("tela", cache=tmp_path, leer=leer) == mapas and len(pedidas) == n


def test_textura_corrupta_no_queda_como_buena(tmp_path):
    leer, _ = servidor_textura(diff=b"cortado")
    with pytest.raises(ValueError, match="md5"):
        polyhaven.descargar_textura("tela", cache=tmp_path, leer=leer)
    assert not (tmp_path / "texturas" / "tela" / "1k" / "listo.json").exists()
