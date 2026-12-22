"""A character model's «boca <x>» (mouth) shape keys do what their names say (measured on the lip vertices).

PERSONA=<path to personas/<clave>.blend> (default personas/madre.blend; with no generated character models, does nothing)."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy  # noqa: E402

import personas  # noqa: E402

ruta = Path(os.environ.get("PERSONA", Path(__file__).resolve().parents[2] / "personas" / "madre.blend"))
if not ruta.exists():
    print(f"sin {ruta}: nada que probar")
    sys.exit(0)
coleccion = bpy.data.collections.new("Prueba")
bpy.context.scene.collection.children.link(coleccion)
arm, _ = personas.crear("Prueba", {"modelo": str(ruta)}, coleccion, rotulo=False)
fallos = []


def comprobar(nombre, condicion):
    if not condicion:
        fallos.append(nombre)


cuerpo = next(o for o in coleccion.objects if o.type == "MESH" and "lip.T.L" in o.vertex_groups)
claves = cuerpo.data.shape_keys.key_blocks if cuerpo.data.shape_keys else {}
faltan = [f"boca {b}" for b in ("a", "e", "i", "o", "u", "mbp", "f", "cons") if f"boca {b}" not in claves]
comprobar(f"formas que faltan en la cara: {faltan}", not faltan)
if faltan:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)


def vertices(prefijo: str) -> list:
    grupos = {g.index for g in cuerpo.vertex_groups if g.name.startswith(prefijo)}
    return [v.index for v in cuerpo.data.vertices if any(e.group in grupos and e.weight > 0.5 for e in v.groups)]


superior, inferior = vertices("lip.T"), vertices("lip.B")


def medir(boca: str) -> dict:
    datos = claves["Basis"].data if boca == "reposo" else claves[f"boca {boca}"].data
    sup = [datos[i].co for i in superior]
    inf = [datos[i].co for i in inferior]
    centro = lambda puntos: [p for p in puntos if abs(p.x) < 0.008] or puntos   # noqa: E731
    z = lambda puntos: sum(p.z for p in puntos) / len(puntos)                    # noqa: E731
    return {"abertura": z(centro(sup)) - z(centro(inf)), "ancho": max(p.x for p in sup + inf) - min(p.x for p in sup + inf),
            "inferior": z(inf)}


m = {b: medir(b) for b in ("reposo", "a", "e", "i", "o", "u", "mbp", "f", "cons")}
print({b: {k: round(v, 4) for k, v in d.items()} for b, d in m.items()})
comprobar("«a» abre la boca (≥ 12 mm más que en reposo)", m["a"]["abertura"] >= m["reposo"]["abertura"] + 0.012)
comprobar("«a» abre más que «e» y que «cons»", m["a"]["abertura"] > m["e"]["abertura"] and m["a"]["abertura"] > m["cons"]["abertura"])
comprobar("«cons» entreabre", m["reposo"]["abertura"] < m["cons"]["abertura"] < m["a"]["abertura"])
comprobar("«mbp» cierra los labios", m["mbp"]["abertura"] <= m["reposo"]["abertura"] + 0.001)
comprobar("«e» estira las comisuras (≥ 3 mm)", m["e"]["ancho"] >= m["reposo"]["ancho"] + 0.003)
comprobar("«i» estira más que «e»", m["i"]["ancho"] >= m["e"]["ancho"])
comprobar("«o» junta las comisuras (≥ 3 mm)", m["o"]["ancho"] <= m["reposo"]["ancho"] - 0.003)
comprobar("«u» junta más que «o»", m["u"]["ancho"] <= m["o"]["ancho"])
comprobar("«o» abre más que «u»", m["o"]["abertura"] > m["u"]["abertura"])
comprobar("«f» sube el labio inferior respecto a «a»", m["f"]["inferior"] > m["a"]["inferior"] + 0.008)
dientes = next((o for o in coleccion.objects if o.type == "MESH" and "teeth" in o.name.lower()), None)
comprobar("tiene dientes", dientes is not None)
if dientes is not None and dientes.data.shape_keys:
    k = dientes.data.shape_keys.key_blocks
    abajo = dientes.vertex_groups["teeth.B"].index
    de_abajo = [v.index for v in dientes.data.vertices if any(e.group == abajo and e.weight > 0.5 for e in v.groups)]
    bajada = (sum(k["Basis"].data[i].co.z for i in de_abajo) - sum(k["boca a"].data[i].co.z for i in de_abajo)) / len(de_abajo)
    comprobar(f"con «a» bajan los dientes de abajo ({bajada * 1000:.1f} mm)", bajada > 0.008)
comprobar("tiene lengua", any(o.type == "MESH" and "tongue" in o.name.lower() for o in coleccion.objects))
comprobar("texturas empaquetadas", all(i.packed_file or i.source != "FILE" for i in bpy.data.images))

if fallos:
    print("FALLOS:\n  " + "\n  ".join(fallos))
    sys.exit(1)
print("bocas correctas")
