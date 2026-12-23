"""The mark that says, inside each file, that an AI generated it and with which model.

Encoding a file again for the web loses the credentials of the original, and they are not copied because they
carry job identifiers. Instead, each generator puts this mark in what it writes:

    texto = procedencia.marca("lupa")                      # every model the demo declares in the registry…
    texto = procedencia.marca("despacho", "Seed Audio")    # …or only those of this file
    imagen.save("x.webp", xmp=procedencia.xmp(texto))      # WebP, with Pillow
    ffmpeg … -map_metadata -1 … *procedencia.metadatos(texto) x.mp4    # MP4 and M4A, after -map_metadata

What does not come from a generative model, such as the captures of our 3D set, does not have it.
"""

import json
import subprocess
from xml.sax.saxutils import escape

import rutas

TIPO = "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
# The models are in the registry of the page, which is also where the visible label comes from.
CONSULTA = """
const [prueba, registro, rotulos] = process.argv.slice(1);
const { PRUEBAS } = await import(registro), { nombreDe } = await import(rotulos);
const { generado } = PRUEBAS.find(p => p.id === prueba);
console.log(JSON.stringify((generado ?? []).map(g => [g.modelo, nombreDe(g)])));
"""


def marca(prueba: str, *modelos: str) -> str:
    """«AI-generated · Seedance 2.5 (ByteDance)», with every model of the demo or only the ones asked for."""
    modulos = [(rutas.MODULOS / m).as_uri() for m in ("registro.mjs", "rotulos.mjs")]
    r = subprocess.run(["node", "--input-type=module", "-e", CONSULTA, prueba, *modulos], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise RuntimeError(f"node no ha podido leer en el registro los modelos de «{prueba}»:\n{r.stderr}")
    declarados = dict(json.loads(r.stdout))
    faltan = [m for m in modelos if m not in declarados]
    if faltan or not declarados:
        raise ValueError(f"el registro no declara en «{prueba}» {', '.join(faltan) or 'ningún modelo'}")
    return "AI-generated · " + ", ".join(declarados[m] for m in modelos or declarados)


def xmp(texto: str) -> bytes:
    """The XMP packet of a picture: the IPTC source type, the models and the same sentence the videos have."""
    modelos = escape(texto.partition(" · ")[2])
    return (f'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
            f'<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/">'
            f'<Iptc4xmpExt:DigitalSourceType>{TIPO}</Iptc4xmpExt:DigitalSourceType>'
            f'<Iptc4xmpExt:AISystemUsed>{modelos}</Iptc4xmpExt:AISystemUsed>'
            f'<dc:description><rdf:Alt><rdf:li xml:lang="x-default">{escape(texto)}</rdf:li></rdf:Alt></dc:description>'
            f'</rdf:Description></rdf:RDF></x:xmpmeta>').encode()


def metadatos(texto: str) -> list[str]:
    """The ffmpeg arguments that put the mark in an MP4 or an M4A."""
    return ["-metadata", f"comment={texto}", "-metadata", f"description={texto}"]
