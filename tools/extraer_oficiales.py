import re, json, sys, os, unicodedata

TXT = '/home/claude/txt'

EXAMS = [
    # id, file, convocatoria, turno, answer key file, key format
    ('2010-L', 'OCR_2010_GSI-L.txt', 2010, 'L', 'b2330285-gsi_2010_plantilla_definitiva.txt', 'bloques'),
    ('2011-L', '8c122f7e-GSI-LI_2011.txt', 2011, 'L', 'Plantilla_definitiva GSI-L 2011.txt', 'bloques'),
    ('2013-L', '1266f154-GSI_LIBRE_2013.txt', 2013, 'L', 'Plantilla_definitiva GSI-L 2013.txt', 'bloques'),
    ('2018-L', 'OCR_2018_GSI-L.txt', 2018, 'L', '90cb9066-03-Plantilla_provisionalGSI-LPrimerejercicio2018_154AB89SD658.txt', 'unica'),
    ('2019-L', 'b7ed6b25-cues_1er_ejer_gsi-li_oep19_154AB89SD658.txt', 2019, 'L', 'e13b8a69-plant_prov_1er_ejer_gsi-li_oep19_154AB89SD658.txt', 'unica'),
    ('2019-P', 'c28c9be4-cuest_1er_ejer_GSI-P_oep19_154AB89SD658.txt', 2019, 'P', '64a7b82d-plant_1er_ejer_GSI-P_oep19_154AB89SD658.txt', 'unica'),
    ('2022-L', 'c20899c7-Cuestionario_GSI-L_INAP.txt', 2022, 'L', '3841def4-Plantilla_PROV_respuestas_GSI-L_INAP.txt', 'unica'),
    ('2022-P', '54be409f-Cuestionario_GSI-PI_INAP.txt', 2022, 'P', '2f56641c-Plantilla_PROV_respuestas_GSI-P_INAP.txt', 'unica'),
    ('2024-L', 'a2b37b36-Cuestionario_GSI-L_vimprenta_NDPDSFW8UX_154AB89SD658.txt', 2024, 'L', 'key_2024L.txt', 'unica'),
    ('2024-P', '6eedbae2-Cuestionario_GSI-PI_vimprenta_QKNGSXGFRZ_154AB89SD658.txt', 2024, 'P', 'key_2024P.txt', 'unica'),
    ('2025-L', '71284db3-Cuestionario-GSI-L_1ej.txt', 2025, 'L', 'key_2025L.txt', 'unica'),
]

def norm_letter(s):
    s = s.strip().lower()
    return s if s in 'abcd' and s else None

def parse_key(path, fmt):
    lines = open(path, encoding='utf-8', errors='ignore').read().splitlines()
    out = {}
    if fmt == 'bloques':
        hdr = next(i for i, ln in enumerate(lines) if re.search(r'BLOQUE', ln, re.I))
        h = lines[hdr]
        starts = [m.start() for m in re.finditer(r'BLOQUES?\s', h, re.I)]
        names = ['I-II', 'III', 'IV']
        reserva = False
        for ln in lines[hdr + 1:]:
            if 'RESERVA' in ln.upper():
                reserva = True
            for ci, st in enumerate(starts):
                a = max(0, st - 6)
                b = starts[ci + 1] - 6 if ci + 1 < len(starts) else len(ln)
                seg = ln[a:b]
                for n, ans in re.findall(r'(\d+)\.\s*([A-D]|ANULADA)\b', seg):
                    key = names[ci] + ('-R' if reserva else '')
                    out.setdefault(key, {})[int(n)] = ans.lower() if ans != 'ANULADA' else 'ANULADA'
        return out
    reserva = False
    for ln in lines:
        if re.search(r'reserva', ln, re.I):
            reserva = True
            continue
        for n, a in re.findall(r'(\d+)\.\s*([A-Da-d]|ANULADA)\b', ln):
            n = int(n)
            sec = 'R' if (reserva) else 'U'
            out.setdefault(sec, {})[n] = a.lower() if a.upper() != 'ANULADA' else 'ANULADA'
    return out

FOOTER = re.compile(r'(P[áa]gina \d+ de \d+|^\s*\d{4} - GSI|\bGSI-?L?\s*$)', re.I)
Q_RE = re.compile(r'^\s{0,8}(\d{1,3})[\.\)]\s+(\S.*)$')
OPT_RE = re.compile(r'^\s*([a-dA-D])\s?\)\s*(.*)$')
INLINE_OPT = re.compile(r'\s{2,}([b-d])\)\s+')

def clean(s):
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def parse_text_exam(path, bloques=False):
    lines = open(path, encoding='utf-8', errors='ignore').read().splitlines()
    # skip instructions: start at first line that is question 1 after header ÚNICA/BLOQUE or plain
    start = 0
    for i, ln in enumerate(lines):
        if re.match(r'^\s*(ÚNICA|BLOQUES? I)', ln.strip()) or re.match(r'^\s{0,8}1\.\s+(¿|[A-ZÁÉÍÓÚ])', ln) and not re.search(r'No abra', ln):
            start = i
            break
    sections = []
    cur_sec = {'name': 'I-II' if bloques else 'U', 'qs': []}
    sections.append(cur_sec)
    q = None
    last_n = 0
    def push():
        nonlocal q
        if q:
            cur_sec['qs'].append(q)
        q = None
    for ln in lines[start:]:
        s = ln.strip()
        if not s or FOOTER.search(ln):
            continue
        if re.fullmatch(r'BLOQUE III', s):
            push(); cur_sec = {'name': 'III', 'qs': []}; sections.append(cur_sec); last_n = 0; continue
        if re.fullmatch(r'BLOQUE IV', s):
            push(); cur_sec = {'name': 'IV', 'qs': []}; sections.append(cur_sec); last_n = 0; continue
        if re.fullmatch(r'(ÚNICA|BLOQUES? I [Yy] II)', s):
            continue
        if re.search(r'preguntas? (adicionales )?de reserva', s, re.I) and len(s) < 60:
            push(); cur_sec = {'name': cur_sec['name'].split('-')[0] + '-R', 'qs': []}; sections.append(cur_sec); last_n = 0; continue
        m = Q_RE.match(ln)
        om = OPT_RE.match(ln)
        if m and not om:
            n = int(m.group(1))
            if q is None or (n == last_n + 1) or (n == 1 and last_n >= 3):
                if n == 1 and last_n >= 3 and q is not None:
                    push()
                    base = cur_sec['name'].split('-')[0]
                    cur_sec = {'name': base + '-R', 'qs': []}
                    sections.append(cur_sec)
                push()
                q = {'n': n, 'stem': m.group(2), 'opts': {}}
                last_n = n
                continue
        if om and q is not None:
            letter = om.group(1).lower()
            rest = om.group(2)
            parts = INLINE_OPT.split(rest)
            q['opts'][letter] = parts[0]
            q['_last'] = letter
            for j in range(1, len(parts), 2):
                q['opts'][parts[j]] = parts[j + 1]
                q['_last'] = parts[j]
            continue
        if q is not None:
            if q['opts']:
                q['opts'][q['_last']] += ' ' + s
            else:
                q['stem'] += ' ' + s
    push()
    for sec in sections:
        for qq in sec['qs']:
            qq['stem'] = clean(qq['stem'])
            qq['opts'] = {k: clean(v) for k, v in sorted(qq['opts'].items())}
            qq.pop('_last', None)
    return [s for s in sections if s['qs']]

def main():
    allq = []
    report = []
    for eid, f, year, turno, keyf, fmt in EXAMS:
        bloques = year in (2010, 2011, 2013)
        secs = parse_text_exam(os.path.join(TXT, f), bloques=bloques)
        key = parse_key(os.path.join(TXT, keyf), fmt) if keyf else {}
        for sec in secs:
            name = sec['name']
            kname = name if fmt == 'bloques' else ('R' if name.endswith('-R') else 'U')
            k = key.get(kname, {})
            for qq in sec['qs']:
                ans = k.get(qq['n'])
                allq.append({
                    'id': f"{eid}-{name}-{qq['n']}",
                    'exam': eid, 'year': year, 'turno': turno, 'section': name,
                    'n': qq['n'], 'stem': qq['stem'], 'options': qq['opts'],
                    'answer': ans,
                })
            report.append((eid, name, len(sec['qs']), sum(1 for qq in sec['qs'] if len(qq['opts']) == 4), len(k)))
    json.dump(allq, open('/home/claude/data/past_questions.json', 'w'), ensure_ascii=False, indent=1)
    for r in report:
        print(r)
    print('total', len(allq), 'with answer', sum(1 for q in allq if q['answer']))

if __name__ == '__main__':
    main()
