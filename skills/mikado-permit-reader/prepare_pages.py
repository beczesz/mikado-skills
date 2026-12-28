#!/usr/bin/env python3
"""Turn permit papers (PDF) into pages that can be read: text where there is a text layer, pictures where not.

Read only on the source. Needs poppler (pdfinfo, pdftotext, pdftoppm) and, for --ocr, tesseract.
Usage: prepare_pages.py OUT_DIR FILE.pdf [FILE.pdf ...] [--dpi 110] [--ocr]
"""
import argparse, hashlib, json, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PRIVATE = re.compile(r"(^|[/ _-])(CI|carte de identitate|buletin|szemelyi|személyi|pasaport)([/ _.-]|$)", re.I)
MIN_TEXT = 200  # characters on a page; below this the text layer is only a stamp or a scanner mark


def run(*args):
    return subprocess.run(args, capture_output=True, check=True).stdout


def is_private(path):
    """Identity papers are never opened. Folder and file names decide."""
    return bool(PRIVATE.search("/".join(Path(path).parts[-3:])))


def prepare(pdf, out, dpi=110, ocr=False):
    pdf = Path(pdf)
    if is_private(pdf):
        return {"file": str(pdf), "skipped": "identity paper"}
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    info = run("pdfinfo", str(pdf)).decode("utf8", "replace")
    count = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
    folder = Path(out) / digest[:12]
    folder.mkdir(parents=True, exist_ok=True)
    pages = []
    for n in range(1, count + 1):
        text = run("pdftotext", "-layout", "-f", str(n), "-l", str(n), str(pdf), "-").decode("utf8", "replace")
        page = {"page": n}
        if len(re.sub(r"\s", "", text)) >= MIN_TEXT:
            page.update(kind="text", path=str(folder / f"p{n:02}.txt"))
            Path(page["path"]).write_text(text, encoding="utf8")
        else:
            stem = folder / f"p{n:02}"
            run("pdftoppm", "-f", str(n), "-l", str(n), "-r", str(dpi), "-png", "-singlefile", str(pdf), str(stem))
            page.update(kind="picture", path=f"{stem}.png")
            if ocr:
                big = folder / f"ocr{n:02}"
                run("pdftoppm", "-f", str(n), "-l", str(n), "-r", "300", "-gray", "-png", "-singlefile", str(pdf), str(big))
                Path(f"{stem}.ocr.txt").write_bytes(run("tesseract", f"{big}.png", "-", "--psm", "4"))
                page["ocr"] = f"{stem}.ocr.txt"
                Path(f"{big}.png").unlink()
        pages.append(page)
    return {"file": str(pdf), "sha256": digest, "pages": pages}


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("out")
    a.add_argument("files", nargs="+")
    a.add_argument("--dpi", type=int, default=110)
    a.add_argument("--ocr", action="store_true", help="also write a second, independent reading of the scanned pages")
    a = a.parse_args()
    out = Path(a.out).resolve()
    with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)) as pool:
        done = list(pool.map(lambda f: prepare(f, out, a.dpi, a.ocr), a.files))
    index = out / "index.json"
    before = json.loads(index.read_text(encoding="utf8")) if index.exists() else []
    new = {d.get("sha256") or d["file"] for d in done}
    merged = [d for d in before if (d.get("sha256") or d["file"]) not in new] + done  # a later run keeps the earlier papers
    index.write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf8")
    for d in done:
        kinds = [p["kind"] for p in d.get("pages", [])]
        print(d.get("skipped") or f'{d["sha256"][:12]} text {kinds.count("text")} picture {kinds.count("picture")}', "|", Path(d["file"]).name)
