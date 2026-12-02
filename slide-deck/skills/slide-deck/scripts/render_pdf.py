"""PDF renderer: the display list from layout.py typeset directly by TeX.

No office suite is involved, so the PDF is identical on every machine.
Each slide is one TikZ picture the exact size of the page, drawn over the
template background that was exported once into assets/bg/.
"""
from pathlib import Path

from figures import run_tectonic
from layout import FONT_FILES, PAGE_H, PAGE_W, PT, STRONG

_ESC = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&", "#": r"\#",
        "_": r"\_", "%": r"\%", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def esc(text: str) -> str:
    return "".join(_ESC.get(ch, ch) for ch in text)


def _fmt(v: float) -> str:
    return ("%.4f" % v).rstrip("0").rstrip(".")


def _text(it) -> str:
    size, spc = it["size"], it["spc"]
    track = "\\addfontfeatures{LetterSpace=%s}" % _fmt(spc / size * 100) if spc else ""
    parts = []
    for text, strong in it["runs"]:
        weight = STRONG[it["weight"]] if strong else it["weight"]
        parts.append("{\\F%s%s{}%s}" % (weight, track, esc(text)))
    body = "\\fontsize{%sbp}{%sbp}\\selectfont\\color[HTML]{%s}%s" % (
        _fmt(size), _fmt(size), it["color"], "".join(parts))
    anchor = "base west" if it["align"] == "l" else "base east"
    out = ["\\node[anchor=%s] at (%s,%s) {%s};" % (anchor, _fmt(it["x"]), _fmt(it["y"]), body)]
    if it["underline"]:
        y = it["y"] + size * 0.11 * PT
        out.append("\\draw[draw=c%s,line width=%sbp] (%s,%s)--(%s,%s);" % (
            it["color"], _fmt(size * 0.055), _fmt(it["x"]), _fmt(y), _fmt(it["x"] + it["underline"]), _fmt(y)))
    return "\n".join(out)


def _item(it) -> str:
    k = it["kind"]
    if k == "text":
        return _text(it)
    if k == "rect":
        return "\\fill[fill=c%s,rounded corners=%scm] (%s,%s) rectangle (%s,%s);" % (
            it["fill"], _fmt(it["r"]), _fmt(it["x"]), _fmt(it["y"]),
            _fmt(it["x"] + it["w"]), _fmt(it["y"] + it["h"]))
    if k == "bullet":
        r = it["size"] * 0.085 * PT
        return "\\fill[fill=c%s] (%s,%s) circle[radius=%scm];" % (
            it["color"], _fmt(it["x"] + r + 0.02), _fmt(it["y"] - it["size"] * 0.33 * PT), _fmt(r))
    if k == "dots":
        return "\\draw[draw=cD9D9D9,line width=0.75bp,dash pattern=on 2.25bp off 0.75bp] (%s,%s)--(%s,%s);" % (
            _fmt(it["x0"]), _fmt(it["y"]), _fmt(it["x1"]), _fmt(it["y"]))
    if k == "image":
        return "\\node[anchor=north west] at (%s,%s) {\\includegraphics[width=%scm,height=%scm]{%s}};" % (
            _fmt(it["x"]), _fmt(it["y"]), _fmt(it["w"]), _fmt(it["h"]), it["pdf"])
    raise ValueError(k)


def render(slides, build: Path, tectonic: Path, out_pdf: Path):
    colors = sorted({it[key] for s in slides for it in s["items"]
                     for key in ("color", "fill") if key in it} | {"D9D9D9"})
    lines = [
        "\\documentclass[tikz,border=0pt]{standalone}",
        "\\usepackage{fontspec}",
        "\\usepackage{graphicx}",
    ]
    for weight, fname in FONT_FILES.items():
        lines.append("\\newfontfamily\\F%s{%s}[Path=fonts/]" % (weight, fname))
    for c in colors:
        lines.append("\\definecolor{c%s}{HTML}{%s}" % (c, c))
    lines.append("\\begin{document}")
    for s in slides:
        lines.append("%% ---- page: %s" % s["kind"])
        lines.append("\\begin{tikzpicture}[x=1cm,y=-1cm,every node/.style={inner sep=0pt,outer sep=0pt}]")
        lines.append("\\useasboundingbox (0,0) rectangle (%s,%s);" % (_fmt(PAGE_W), _fmt(PAGE_H)))
        lines.append("\\node[anchor=north west] at (0,0) {\\includegraphics[width=%scm,height=%scm]{bg/%s.pdf}};"
                     % (_fmt(PAGE_W), _fmt(PAGE_H), s["kind"]))
        lines.extend(_item(it) for it in s["items"])
        lines.append("\\end{tikzpicture}")
    lines.append("\\end{document}")
    (build / "deck.tex").write_text("\n".join(lines) + "\n", "utf-8")
    run_tectonic(tectonic, build, "deck.tex", "슬라이드 PDF")
    out_pdf.write_bytes((build / "deck.pdf").read_bytes())
