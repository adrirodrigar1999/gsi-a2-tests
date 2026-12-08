#!/usr/bin/env python3
"""Revisa los bancos de preguntas de data/temas/ antes de publicarlos.

Uso:  python3 tools/revisar.py [tema ...]

Comprueba que cada pregunta tenga 4 opciones distintas y no repetidas en el banco, y mide
el sesgo de longitud. La longitud no debe delatar la respuesta: con 4 opciones, la correcta
debería ser la más larga (y la más corta) en torno al 25 % de las preguntas. Se exige:
  - correcta más larga en no más del 30 % ni menos del 15 % de las preguntas (si casi
    nunca lo es, descartar la más larga también se convierte en un truco);
  - correcta más corta en no más del 35 % (para no crear el sesgo contrario);
  - ninguna pregunta en la que la correcta sea claramente más larga (más de un 12 % y al menos 4
    caracteres más que la distractora más larga).
Con --lista se muestran los números de las preguntas en que la correcta es la más larga.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEG = re.compile(r"\bNO\b|INCORRECTA|FALSA")


LISTA = "--lista" in sys.argv


def mas_larga(o):
    """La correcta (posición 0) es estrictamente la más larga: un empate no delata nada."""
    return all(len(o[0]) > len(x) for x in o[1:])


def mas_corta(o):
    return all(len(o[0]) < len(x) for x in o[1:])


def main(temas):
    files = sorted(glob.glob(os.path.join(ROOT, "data", "temas", "*.json")))
    ok = True
    for f in files:
        d = json.load(open(f, encoding="utf-8"))
        t, P = d["tema"], d["preguntas"]
        if temas and t not in temas:
            continue
        vistos, problemas = set(), []
        for i, q in enumerate(P, 1):
            if len(q["o"]) != 4 or len(set(q["o"])) != 4:
                problemas.append("%d: opciones repetidas o no son 4" % i)
            if q["q"] in vistos:
                problemas.append("%d: enunciado repetido" % i)
            vistos.add(q["q"])
            if not q.get("e"):
                problemas.append("%d: sin explicación" % i)
        larga = sum(1 for q in P if mas_larga(q["o"]))
        corta = sum(1 for q in P if mas_corta(q["o"]))
        if LISTA:
            print("%-6s correcta más larga en: %s" % (t, [i for i, q in enumerate(P, 1) if mas_larga(q["o"])]))
        clara = [i for i, q in enumerate(P, 1) if len(q["o"][0]) > 1.12 * max(len(x) for x in q["o"][1:])
                 and len(q["o"][0]) - max(len(x) for x in q["o"][1:]) >= 4]
        neg = sum(1 for q in P if NEG.search(q["q"]))
        print("%-6s %3d preguntas · correcta más larga %3d %% · más corta %3d %% · claramente más larga: %s · negativas %d %%"
              % (t, len(P), round(larga * 100 / len(P)), round(corta * 100 / len(P)), clara or "ninguna", round(neg * 100 / len(P))))
        for p in problemas:
            print("   PROBLEMA " + p)
        sesgo = larga * 100 / len(P) > 30 or larga * 100 / len(P) < 15 or corta * 100 / len(P) > 35 or clara
        if sesgo:
            print("   SESGO DE LONGITUD: hay que reequilibrar las opciones")
        ok = ok and not problemas and not sesgo
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if not a.startswith("--")])
