#!/usr/bin/env python3
"""Propone el tema de cada pregunta oficial.

Combina la similitud TF-IDF de la pregunta con el banco de cada tema (título del
tema, preguntas, opciones y explicaciones) con el orden del cuestionario, que en
los exámenes sigue el temario: un alineamiento por programación dinámica premia
avanzar y penaliza retroceder de tema. Las partes «Bloque III» y «Bloque IV»
solo admiten temas de su bloque, y «Bloques I y II» los de esos dos bloques.

La clasificación revisada a mano está en data/oficiales/temas.json ({id: tema}),
que es lo que usa tools/build.py. El script solo propone tema para las preguntas
oficiales que aún no están en ese fichero (por ejemplo, al añadir un examen nuevo):

  python3 tools/clasificar_oficiales.py              # lista la propuesta para revisarla
  python3 tools/clasificar_oficiales.py --escribir   # la añade a temas.json
  python3 tools/clasificar_oficiales.py --todas      # propone de nuevo todas (sin escribir)
"""
import glob, json, os, re, sys, unicodedata
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = json.load(open(os.path.join(ROOT, "data", "temario.json"), encoding="utf-8"))
TEMAS = [t["id"] for t in T["temas"]]
BLQ = {t["id"]: t["bloque"] for t in T["temas"]}
IDX = {t: i for i, t in enumerate(TEMAS)}


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9./+#-]+", " ", s)


docs = []
for t in T["temas"]:
    parts = [t["titulo"]] * 4
    f = os.path.join(ROOT, "data", "temas", t["id"] + ".json")
    if os.path.exists(f):
        for p in json.load(open(f, encoding="utf-8"))["preguntas"]:
            parts += [p["q"], p["o"][0], p.get("e", "")] + p["o"][1:]
    docs.append(norm(" ".join(parts)))

items = []  # (examen, parte, id, texto, bloques permitidos)
seen = set()
for f in sorted(glob.glob(os.path.join(ROOT, "data", "oficiales", "[0-9]*.json"))):
    e = json.load(open(f, encoding="utf-8"))
    for parte in e["partes"] + [{"nombre": "Reserva", "preguntas": e["reserva"]}]:
        nom = parte["nombre"]
        allowed = {"Bloques I y II": "I II", "Bloque III": "III", "Bloque IV": "IV"}.get(nom, "I II III IV").split()
        if nom == "Reserva" and "-III" in e["id"][-4:]:
            allowed = ["III"]
        if nom == "Reserva" and e["id"].endswith("-IV"):
            allowed = ["IV"]
        seq = []
        for p in parte["preguntas"]:
            if p["id"] in seen:
                continue
            seen.add(p["id"])
            txt = p["q"] + " " + (p["o"][p["a"]] if p["a"] >= 0 else "") + " " + " ".join(p["o"])
            seq.append((p["id"], norm(p["q"] + " " + p["q"] + " " + txt), p["q"]))
        if seq:
            items.append((e["id"], nom, seq, allowed))

vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True, max_df=0.5)
D = vec.fit_transform(docs)


def align(scores, allowed, ordered):
    n, k = scores.shape
    mask = np.array([BLQ[t] in allowed for t in TEMAS])
    s = np.where(mask, scores, -1e9)
    if not ordered:
        return s.argmax(1)
    back = 0.35  # penalización por retroceder de tema
    dp = s[0].copy(); ptr = np.zeros((n, k), int)
    for i in range(1, n):
        new = np.empty(k)
        for j in range(k):
            cand = dp - back * (np.arange(k) > j)
            ptr[i, j] = cand.argmax(); new[j] = cand.max() + s[i, j]
        dp = new
    path = [int(dp.argmax())]
    for i in range(n - 1, 0, -1):
        path.append(ptr[i, path[-1]])
    return np.array(path[::-1])


out = {}
for ex, nom, seq, allowed in items:
    X = vec.transform([x[1] for x in seq])
    sim = (X @ D.T).toarray()
    sim = sim / (sim.max(1, keepdims=True) + 1e-9)  # relativa por pregunta
    path = align(sim, allowed, ordered=(nom != "Reserva"))
    for (qid, _, q), j in zip(seq, path):
        top = [TEMAS[i] for i in np.argsort(-sim[seq.index(next(s for s in seq if s[0] == qid))])[:3]]
        out[qid] = {"t": TEMAS[j], "top": top, "q": q, "ex": ex, "parte": nom}

F = os.path.join(ROOT, "data", "oficiales", "temas.json")
ya = json.load(open(F, encoding="utf-8")) if os.path.exists(F) else {}
nuevas = {k: v for k, v in out.items() if "--todas" in sys.argv or k not in ya}
for qid, v in nuevas.items():
    print("%-18s %-6s %-16s %s" % (qid, v["t"], ",".join(v["top"]), v["q"][:95]))
if "--escribir" in sys.argv and "--todas" not in sys.argv:
    ya.update({k: v["t"] for k, v in nuevas.items()})
    json.dump(dict(sorted(ya.items())), open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("añadidas a temas.json:", len(nuevas), file=sys.stderr)
else:
    print("propuestas:", len(nuevas), file=sys.stderr)
