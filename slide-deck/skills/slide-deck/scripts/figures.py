"""Figures: TikZ/TeX source -> vector PDF (for the PDF deck) + PNG (for the PPTX)."""
import hashlib
import shutil
import subprocess
from pathlib import Path

import fitz

import figshapes
from layout import ASSETS, PT

WRAPPER = (
    "\\documentclass[border=1bp]{standalone}\n"
    "\\input{deckfig.tex}\n"
    "\\begin{document}\n%s\n\\end{document}\n"
)
PNG_DPI = 360
RASTER = {".png", ".jpg", ".jpeg"}


class BuildError(Exception):
    pass


def prepare_build_dir(build: Path):
    """Copy fonts and the figure style next to the TeX sources.

    tectonic always runs with the build dir as cwd and only ever sees relative
    paths, so spaces or non-ASCII characters in the user's folders cannot break it.
    """
    for sub in ("fonts", "bg"):
        (build / sub).mkdir(parents=True, exist_ok=True)
    for src_dir, dst_dir in ((ASSETS / "fonts", build / "fonts"), (ASSETS / "bg", build / "bg")):
        for f in src_dir.iterdir():
            dst = dst_dir / f.name
            if f.is_file() and (not dst.exists() or dst.stat().st_size != f.stat().st_size):
                shutil.copyfile(f, dst)
    shutil.copyfile(ASSETS / "tex" / "deckfig.tex", build / "deckfig.tex")


def run_tectonic(tectonic: Path, cwd: Path, tex_name: str, what: str):
    proc = subprocess.run(
        [str(tectonic), "--chatter", "minimal", "--keep-logs", tex_name],
        cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    if proc.returncode != 0:
        out = proc.stdout.decode("utf-8", "replace")
        log = cwd / (Path(tex_name).stem + ".log")
        tail = ""
        if log.exists():
            lines = log.read_text("utf-8", "replace").splitlines()
            hits = [i for i, ln in enumerate(lines) if ln.startswith("!")]
            if hits:
                tail = "\n".join(lines[hits[0]: hits[0] + 12])
        raise BuildError("%s 컴파일 실패\n%s\n%s" % (what, out.strip()[-1500:], tail))


def compile_figure(src: Path, build: Path, tectonic: Path) -> dict:
    """Returns dict(src, pdf, png, w, h, vector) with sizes in cm."""
    figs = build  # flat: tectonic resolves fonts/ and deckfig.tex from here
    ext = src.suffix.lower()
    if not src.exists():
        raise BuildError("그림 파일이 없습니다: %s" % src)

    if ext in RASTER:
        digest = hashlib.sha1(src.read_bytes()).hexdigest()[:10]
        name = "img-%s%s" % (digest, ext)
        shutil.copyfile(src, figs / name)
        pix = fitz.Pixmap(str(src))
        return dict(src=str(src), pdf=name, png=str(figs / name), vec=None,
                    w=pix.width / 150 * 2.54, h=pix.height / 150 * 2.54, vector=False)

    if ext == ".pdf":
        digest = hashlib.sha1(src.read_bytes()).hexdigest()[:10]
        pdf = figs / ("ext-%s.pdf" % digest)
        shutil.copyfile(src, pdf)
    elif ext == ".tex":
        body = src.read_text("utf-8")
        style = (ASSETS / "tex" / "deckfig.tex").read_bytes()
        digest = hashlib.sha1(body.encode() + style).hexdigest()[:10]
        safe = "".join(ch if ch.isascii() and ch.isalnum() else "-" for ch in src.stem)
        stem = "fig-%s-%s" % (safe.strip("-") or "x", digest)
        pdf = figs / (stem + ".pdf")
        if not pdf.exists():
            if "\\documentclass" in body:
                raise BuildError("%s: 그림 파일에는 \\documentclass 없이 그림 본문만 씁니다." % src.name)
            (figs / (stem + ".tex")).write_text(WRAPPER % body, "utf-8")
            run_tectonic(tectonic, figs, stem + ".tex", "그림 %s" % src.name)
    else:
        raise BuildError("지원하지 않는 그림 형식입니다: %s (.tex .pdf .png .jpg)" % src.name)

    png = pdf.with_suffix(".png")
    doc = fitz.open(str(pdf))
    page = doc[0]
    if not png.exists():
        page.get_pixmap(dpi=PNG_DPI, alpha=False).save(str(png))
    # .tex figures are also redrawn as editable PowerPoint shapes (see figshapes.py)
    vec = figshapes.extract(pdf) if ext == ".tex" else None
    return dict(src=str(src), pdf=pdf.name, png=str(png), vec=vec,
                w=page.rect.width * PT, h=page.rect.height * PT, vector=True)
