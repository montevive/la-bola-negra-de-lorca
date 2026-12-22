"""Alternate-history profile: Lorca's profile with nothing after July 1936 and no technical references.

It is generated from analisis/perfil-federico-garcia-lorca.md with explicit rules, and checked so that no
forbidden expression remains. The model receives it as "what you know about yourself and your craft".
"""

import re
from pathlib import Path

PROHIBIDAS = [
    r"asesin", r"póstum", r"sublevac", r"\bguerra\b", r"1937", r"1945", r"1976", r"1984",
    r"Víznar", r"fusil", r"Ainadamar", r"(publicó|publicaron|estrenó|inédit[oa]s?) en vida",
    r"su muerte", r"[Aa]ntes de morir", r"[Aa]l morir", r"Ruiz Alonso", r"llenar de muertos",
    r"Gibson", r"scripts/", r"\bcorpus\b", r"Rapún muere",
]

SECCIONES_FUERA = ["## 6. Lorca y *La bola negra*", "## 8. Fuentes y método"]

SUSTITUCIONES = [
    (r"^Perfil basado en .*$", "Lo que sigue es lo que sabes de ti, de tu vida y de tu oficio hasta este verano de 1936, contado desde fuera."),
    (r"^# Federico García Lorca: perfil y estilo de escritura$", "# Federico García Lorca: vida, estilo y oficio"),
    (r"^\| \*\*Muerte\*\* \|.*\n", ""),
    (r", póstumo\)", ")"),
    (r"inédit(o|a|os|as) en vida", r"inédit\1"),
    (r"no se publicaron en vida", "inéditas"),
    (r"no se publicó en vida", "inédito"),
    (r"Firma manifiestos antifascistas\..*$", "Firma manifiestos antifascistas. En julio vuelve a Granada, a la Huerta de San Vicente, para pasar el verano con su familia."),
    (r" y en su muerte hubo saña homófoba \[Gibson 28, 35\]", " [Gibson 28]"),
    (r" Antes de morir quiso confesarse \[Gibson 35\]\.", ""),
    (r"^- Al morir dejó inédita .*\n", ""),
    (r"\*\*Lo que quedó inédito en vida:\*\*", "**Lo que tiene inédito en el verano de 1936:**"),
    (r"^\| \*Sonetos del amor oscuro\* \| 1935-1936 \| 1984 .*\n", ""),
    (r"^\| \*El público\* \| 1929-1930 \| dos cuadros .*\n", ""),
    (r"^\| \*Así que pasen cinco años\* \| agosto de 1931 .*\n", ""),
    (r"^\| \*La casa de Bernarda Alba\* \| mayo-junio de 1936 \| estreno: 1945.*\n", ""),
    (r"^\*Corpus:\*.*\n", ""),
    (r"Esta es su frecuencia en el corpus", "Esta es su frecuencia en sus textos"),
    (r"El corpus permite medirlo en dos obras de las que \*Teatro completo\* recoge dos versiones \(`scripts/versiones\.py`\):", "Se ve comparando las dos versiones que existen de dos de sus obras:"),
    (r"^## 7\. Claves para escribir a la manera de Lorca$", "## 7. Claves de su manera de escribir"),
    (r"^Un resumen práctico de lo anterior, útil si .*\n", ""),
    (r"\s*\[Gibson[^\]]*\]", ""),
    (r"\bSegún Gibson\b", "Según quien mejor lo ha estudiado"),
    (r"\bsegún Gibson\b", "según quien mejor lo ha estudiado"),
    (r"\bGibson\b", "quien mejor lo ha estudiado"),
]


def _quitar_secciones(texto: str) -> str:
    for encabezado in SECCIONES_FUERA:
        inicio = texto.find(encabezado)
        if inicio == -1:
            continue
        siguiente = texto.find("\n## ", inicio + len(encabezado))
        texto = texto[:inicio] + (texto[siguiente + 1 :] if siguiente != -1 else "")
    return texto


def _mayusculas_tras_punto(texto: str) -> str:
    return re.sub(r"(^|[.!?]\s+|\*\*\s?|- )quien mejor", lambda m: m.group(1) + "Quien mejor", texto, flags=re.M)


def sanear(texto: str) -> str:
    texto = _quitar_secciones(texto)
    for patron, reemplazo in SUSTITUCIONES:
        texto = re.sub(patron, reemplazo, texto, flags=re.M)
    texto = _mayusculas_tras_punto(texto)
    texto = re.sub(r"\n---\n\s*\n---\n", "\n---\n", texto)
    return re.sub(r"\n{3,}", "\n\n", texto).strip() + "\n"


def anacronismos(texto: str) -> list[str]:
    problemas = []
    for n, linea in enumerate(texto.splitlines(), start=1):
        for patron in PROHIBIDAS:
            if re.search(patron, linea):
                problemas.append(f"línea {n} ({patron}): {linea[:160]}")
    return problemas


def generar(origen: Path, destino: Path) -> list[str]:
    saneado = sanear(origen.read_text())
    problemas = anacronismos(saneado)
    if not problemas:
        destino.write_text(saneado)
    return problemas


def cargar(ruta: Path) -> str:
    texto = ruta.read_text()
    if problemas := anacronismos(texto):
        raise RuntimeError("El perfil ucrónico tiene anacronismos:\n" + "\n".join(problemas))
    return texto
