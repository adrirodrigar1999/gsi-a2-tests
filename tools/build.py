#!/usr/bin/env python3
"""Genera app/src/main/assets/index.html a partir de web/app.html y de las preguntas de data/.

Uso:  python3 tools/build.py

- data/temario.json         bloques, temas, grupos, áreas transversales y tamaños de los tests
- data/temas/<tema>.json    banco de preguntas de cada tema (la opción correcta va siempre la primera)
- data/oficiales/<id>.json  exámenes oficiales con la respuesta de la plantilla
- data/oficiales/temas.json tema del temario de cada pregunta oficial (tools/clasificar_oficiales.py)
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKUP_KEY = "T37odKe22Qru-H7CO9jzmhe5PWLqHiJw"  # la misma que en Code.gs


def version():
    txt = open(os.path.join(ROOT, "app", "build.gradle"), encoding="utf-8").read()
    m = re.search(r"versionName\s+'([^']+)'", txt)
    return m.group(1) if m else "?"


def fail(msg):
    print("ERROR: " + msg)
    sys.exit(1)


def main():
    cfg = json.load(open(os.path.join(ROOT, "data", "temario.json"), encoding="utf-8"))
    temas = {t["id"] for t in cfg["temas"]}
    Q, bancos = {}, {}

    for f in sorted(glob.glob(os.path.join(ROOT, "data", "temas", "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        t = d["tema"]
        if t not in temas:
            fail("%s: tema desconocido %s" % (f, t))
        ids = []
        for i, p in enumerate(d["preguntas"], 1):
            if len(p["o"]) != 4 or len(set(p["o"])) != 4:
                fail("%s pregunta %d: necesita 4 opciones distintas" % (t, i))
            qid = "%s:%03d" % (t, i)
            Q[qid] = {"t": t, "q": p["q"], "o": p["o"], "a": 0, "e": p.get("e", "")}
            ids.append(qid)
        bancos[t] = ids

    oficiales = []
    TT = json.load(open(os.path.join(ROOT, "data", "oficiales", "temas.json"), encoding="utf-8"))
    for qid, t in TT.items():
        if t not in temas:
            fail("data/oficiales/temas.json: %s tiene un tema desconocido %s" % (qid, t))
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "oficiales", "[0-9]*.json"))):
        e = json.load(open(f, encoding="utf-8"))
        anio, turno = e["id"][:4], ("libre" if e["id"][5] == "L" else "promoción interna")
        ids = []
        for parte in e["partes"]:
            for p in parte["preguntas"]:
                etiqueta = "Examen GSI %s · %s%s · pregunta %d" % (
                    anio, turno, "" if parte["nombre"] == "Única" else " · " + parte["nombre"].lower(), p["n"])
                Q[p["id"]] = {"t": None, "q": p["q"], "o": p["o"], "a": p["a"], "x": etiqueta, "tt": TT.get(p["id"])}
                ids.append(p["id"])
        res = []
        for p in e["reserva"]:
            Q[p["id"]] = {"t": None, "q": p["q"], "o": p["o"], "a": p["a"], "tt": TT.get(p["id"]),
                          "x": "Examen GSI %s · %s · reserva %d" % (anio, turno, p["n"])}
            res.append(p["id"])
        oficiales.append({"id": e["id"], "nombre": e["nombre"], "variante": e["variante"],
                          "pen": e["penalizacion"], "minutos": e["minutos"], "ids": ids, "reserva": res})
    # más recientes primero
    oficiales.sort(key=lambda x: (-int(x["id"][:4]), x["id"][5] != "L", x["id"]))

    data = {"version": version(), "backupKey": BACKUP_KEY, "cfg": cfg, "Q": Q,
            "bancos": bancos, "oficiales": oficiales}
    js = "const DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";"
    tpl = open(os.path.join(ROOT, "web", "app.html"), encoding="utf-8").read()
    if "/*__DATA__*/" not in tpl:
        fail("web/app.html no tiene el marcador /*__DATA__*/")
    out = tpl.replace("/*__DATA__*/", js.replace("</", "<\\/"))
    dest = os.path.join(ROOT, "app", "src", "main", "assets", "index.html")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, "w", encoding="utf-8").write(out)

    nb = sum(len(v) for v in bancos.values())
    print("index.html generado: versión %s · %d temas con banco · %d preguntas de banco · %d oficiales · %d KB"
          % (data["version"], len(bancos), nb, len(Q) - nb, len(out.encode("utf-8")) // 1024))


if __name__ == "__main__":
    main()
