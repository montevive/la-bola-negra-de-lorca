"""What the environment knows during a day: date, circumstances, word quota and readings held."""

from dataclasses import dataclass, field
from datetime import date

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def fecha_larga(f: date) -> str:
    return f"{DIAS[f.weekday()]} {f.day} de {MESES[f.month - 1]} de {f.year}"


class ErrorMundo(Exception):
    pass


@dataclass
class ContextoDia:
    dia: int
    fecha: date
    circunstancias: dict
    cupo: int
    escritorio: bool
    ultimo_dia: bool
    max_lecturas: int
    palabras_hoy: int = 0
    lecturas_hoy: int = 0
    cierre: dict | None = None
    fin_obra: dict | None = None
    presentes: list[str] = field(default_factory=list)

    @property
    def lugar(self) -> str:
        return self.circunstancias.get("lugar", "")

    def exigir_escritorio(self) -> None:
        if not self.escritorio:
            raise ErrorMundo("Hoy no estás en tu mesa de trabajo: lo que se te ocurra, apúntalo en el cuaderno y escríbelo otro día.")

    def gastar_palabras(self, n: int) -> None:
        self.exigir_escritorio()
        if self.palabras_hoy + n > self.cupo:
            libres = max(0, self.cupo - self.palabras_hoy)
            raise ErrorMundo(
                "Se te ha ido el día: hoy no da para escribir tanto"
                + (f" (como mucho unas {libres} palabras más)." if libres else ".")
                + " Deja anotado en el cuaderno lo que falta y sigue otro día."
            )
        self.palabras_hoy += n
