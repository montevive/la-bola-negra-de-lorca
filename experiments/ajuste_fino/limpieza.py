"""Leaves the text as Lorca wrote it: no conversion marks and no editors' notes."""

import re

ADORNO = re.compile(r"^[.… ]*o+O+[oO ]*o+[.… ]*$\n?", re.M)   # the «…oooOOOooo…» that separates poems


def sin_adornos(texto: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", ADORNO.sub("", texto))


def limpiar(texto: str) -> str:
    t = re.sub(r"<!--.*?-->", "", texto, flags=re.S)
    t = re.sub(r"^\[\^[^\]]+\]:.*(?:\n(?:    |\t).*)*", "", t, flags=re.M)
    t = re.sub(r"\[\^[^\]]+\]", "", t)
    t = re.sub(r"\[([^\]]+)\]\((?:#[^)]*)\)", r"\1", t)
    t = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", t)
    t = re.sub(r"\[\d+\]", "", t)
    t = re.sub(r"^\|[-:| ]+\|$\n?", "", t, flags=re.M)
    t = re.sub(r"^\|(.*)\|$", lambda m: "\n".join(c.strip() for c in m.group(1).split("|") if c.strip()), t, flags=re.M)
    t = re.sub(r"\\$", "", t, flags=re.M)
    t = re.sub(r"\\([*_#`])", r"\1", t)
    t = re.sub(r"[ \t]+$", "", t, flags=re.M)
    t = ADORNO.sub("", t)   # at the end, once the line has no trailing slashes or spaces
    return re.sub(r"\n{3,}", "\n\n", t).strip() + "\n"
