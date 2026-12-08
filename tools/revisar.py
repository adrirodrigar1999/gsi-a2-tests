#!/usr/bin/env python3
"""Revisa los bancos de preguntas de data/temas/ antes de publicarlos.

Uso:  python3 tools/revisar.py [tema ...]

Comprueba que cada pregunta tenga 4 opciones distintas y no repetidas en el banco, y mide
el sesgo de longitud: en los exámenes reales la correcta es la opción más larga en torno
al 30 % de las preguntas, y nunca debería serlo de forma evidente (más de un 12 % más larga).
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEG = re.compile(r"\bNO\b|INCORRECTA|FALSA")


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
        larga = sum(1 for q in P if len({len(x) for x in q["o"]}) > 1 and max(range(4), key=lambda k: len(q["o"][k])) == 0)
        clara = [i for i, q in enumerate(P, 1) if len(q["o"][0]) > 1.12 * max(len(x) for x in q["o"][1:])]
        neg = sum(1 for q in P if NEG.search(q["q"]))
        print("%-6s %3d preguntas · correcta más larga %3d %% · claramente más larga: %s · negativas %d %%"
              % (t, len(P), round(larga * 100 / len(P)), clara or "ninguna", round(neg * 100 / len(P))))
        for p in problemas:
            print("   PROBLEMA " + p)
        ok = ok and not problemas and len(clara) <= 2
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(sys.argv[1:])
