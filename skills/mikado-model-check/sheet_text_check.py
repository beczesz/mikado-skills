#!/usr/bin/env python3
"""Compare the text of the exported sheet PDFs with each other: title block, address, cadastral number, placeholders, gaps.

python3 -B sheet_text_check.py <folder with PDFs> --out <folder outside this repository>

The title block is typed by hand on every sheet, so one sheet can carry an old address or another plot's number.
The program only reads. It needs pdftotext (poppler). A scanned sheet has no text and is listed as unread.
"""
import argparse, collections, os, re, subprocess, sys, unicodedata

LAW_SCALES = {"incadrare": {25000, 10000, 5000, 2000, 1000}, "situatie": {2000, 1000, 500, 200, 100}}  # Law 169/2026, Annex 2, point 1
PLACEHOLDERS = ("#Keynote", "(Missing)", "<Undefined>", "Strength Grade", "#Error")
OFFICE = "tompa"  # the office's own address stands on every sheet
FIELDS = {"cad": "Kataszteri szám", "address": "Cím", "project": "Projektszám", "phase": "Fázis", "zero": "A ±0,00 abszolút szintje"}


def plain(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c)).lower()).strip()


def parse(name, text):
    """Facts of one sheet. `name` is the file name without its extension."""
    n = re.search(r"A\s*-\s*(\d+)", name)
    own = "\n".join(l for l in text.splitlines() if OFFICE not in plain(l))
    title = re.search(r"DENUMIREA PROIECTULUI:(.*?)BENEFICIAR", own, re.S)
    scale = re.search(r"SCARA:?\s*1\s*:\s*([\d.]+)", own)
    phase = re.search(r"FAZA:\s*(\S.*?)(?:\s*\d{1,2}[/.]\d{1,2}[/.]\d{4}|\s{2,}|\s*NR\.\s*PROIECT)", own)
    return {"name": name, "number": int(n[1]) if n else None, "read": len(text.strip()) > 40,
            "printed": {int(x) for x in re.findall(r"^.*?\bA\s*-\s*(\d+)\s*$", own, re.M)},
            "cad": {x for x in re.findall(r"nr\.?\s*cad\.?:?\s*(\d{4,7})", own, re.I)},
            "address": {f"{plain(a)} {b}" for a, b in re.findall(r"([^\W\d_]{3,}),?\s*nr\.\s*(\d+)", own) if "jud" not in plain(a)},
            "project": set(re.findall(r"NR\.\s*PROIECT:?\s*(\S*\d\S*)", own)),
            "phase": {plain(phase[1])} if phase else set(),
            "zero": {x.replace(",", ".") for x in re.findall(r"(\d{3}[.,]\d{2,3})\s*=\s*[+±]?\s*0[.,]00", own)},
            "scale": int(float(scale[1].replace(".", ""))) if scale and scale[1].replace(".", "").isdigit() else None,
            "title": set(re.findall(r"\b[A-ZĂÂÎȘȚŞŢ]{4,}\b", title[1])) - {"ADRESA", "IMOBILULUI"} if title else set(),
            "placeholders": [p for p in PLACEHOLDERS if p in text]}


def compare(sheets):
    """Hungarian lines, grouped by topic. Only differences are listed; which value is right is a question."""
    out, read = collections.OrderedDict(), [s for s in sheets if s["read"]]
    ref = lambda ss: ", ".join(f"A-{s['number']:02}" if s["number"] else s["name"] for s in ss)
    for key, label in FIELDS.items():
        g = collections.defaultdict(list)
        for s in read:
            for v in s[key]:
                g[v].append(s)
        if len(g) > 1:
            out[label] = [f"{v}: {len(ss)} lap ({ref(ss)})" for v, ss in sorted(g.items(), key=lambda x: -len(x[1]))]
    g = collections.defaultdict(list)
    for s in read:
        if s["title"]:
            g[frozenset(s["title"])].append(s)
    if len(g) > 1:
        main = max(g, key=lambda k: len(g[k]))
        out["Projektcím"] = [f"{ref(ss)}: " + "; ".join(filter(None, ["többlet: " + ", ".join(sorted(k - main)) if k - main else "",
                                                                      "hiányzik: " + ", ".join(sorted(main - k)) if main - k else ""]))
                             for k, ss in g.items() if k != main]
    bad = [f"{s['name']}: a lapon A-{', A-'.join(f'{x:02}' for x in sorted(s['printed']))}" for s in read if s["number"] and s["printed"] and s["number"] not in s["printed"]]
    if bad:
        out["Lapszám a fájlnévben és a lapon"] = bad
    have = {s["number"] for s in sheets if s["number"]}
    gaps = [f"A-{i:02}" for i in range(1, max(have, default=0)) if i not in have]
    if gaps:
        out["Hiányzó lapszám a mappában"] = [", ".join(gaps) + " (lehet üres vagy nem exportált lap: nézd meg a tervkönyvben)"]
    scale = [f"{s['name']}: 1:{s['scale']}" for s in read for k, ok in LAW_SCALES.items() if k in plain(s["name"]) and s["scale"] and s["scale"] not in ok]
    if scale:
        out["Lépték, amely nem szerepel a 169/2026-os törvény 2. mellékletében"] = scale
    ph = [f"{s['name']}: {', '.join(s['placeholders'])}" for s in read if s["placeholders"]]
    if ph:
        out["Kitöltetlen vagy hibás felirat"] = ph
    blind = [s["name"] for s in sheets if not s["read"]]
    if blind:
        out["Nem olvasható (szkennelt) lap"] = blind
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--out", required=True, help="output folder, outside this repository")
    a = p.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sheets = []
    for f in sorted(os.listdir(a.folder)):
        if f.lower().endswith(".pdf"):
            r = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", os.path.join(a.folder, f), "-"], capture_output=True)
            sheets.append(parse(unicodedata.normalize("NFC", f[:-4]), r.stdout.decode("utf8", "replace")))
    if not sheets:
        sys.exit("Nincs PDF ebben a mappában.")
    L = [f"# A tervlapok feliratainak összevetése ({len(sheets)} lap)", "", "Csak eltéréseket mutat. Hogy melyik érték a jó, azt az építész vagy az eredeti irat dönti el.", ""]
    found = compare(sheets)
    for k, rows in found.items():
        L += [f"## {k}", ""] + ["- " + r for r in rows] + [""]
    if not found:
        L += ["Nem találtam eltérést.", ""]
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "sheet-text.md"), "w", encoding="utf8").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
