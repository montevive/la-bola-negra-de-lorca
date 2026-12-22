from obra import hablado, replicas

OBRA = """# La bola negra
## Personajes
CARLOS (20 años)
## Acto primero
#### Cuadro primero
*Gabinete de familia burguesa.*
HERMANA. *(Entrando.)* ¿No ibas a salir?
CARLOS. No.
#### Cuadro segundo
PADRE. Tú no subes nunca. *(Pausa.)* Hay que mandar a alguien al tejado.
## Acto segundo
JOSÉ MANUEL. Ya está.
## Acto tercero
#### Cuadro segundo
VOZ DE LORENZO. *(Dentro, desde la cama.)* Cierra, que entra frío.
"""


def test_hablado():
    assert hablado("*(Casi riendo.)* ¿Para qué?  ") == "¿Para qué?"
    assert hablado("Uno. *(Pausa.)* Dos...  ¡Tres!") == "Uno. Dos... ¡Tres!"


def test_replicas_por_cuadro(tmp_path):
    ruta = tmp_path / "obra.md"
    ruta.write_text(OBRA, encoding="utf-8")
    r = replicas(ruta)
    assert r["I-1"] == {("HERMANA", "¿No ibas a salir?"), ("CARLOS", "No.")}
    assert r["I-2"] == {("PADRE", "Tú no subes nunca. Hay que mandar a alguien al tejado.")}
    assert r["II"] == {("JOSÉ MANUEL", "Ya está.")}
    assert r["III-2"] == {("VOZ DE LORENZO", "Cierra, que entra frío.")}
    assert set(r) == {"I-1", "I-2", "II", "III-2"}
