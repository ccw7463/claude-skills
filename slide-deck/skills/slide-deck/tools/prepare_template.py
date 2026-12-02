"""Maintainer tool: turn a designed .pptx into the skill's bundled assets.

Run this only when the slide design itself changes:

    python scripts/build.py --run tools/prepare_template.py tools/template-source.pptx

tools/template-source.pptx is the original designed deck the current assets
were made from. Edit it (or pass another .pptx) and rerun.

It writes
  assets/template.pptx   3 slides (cover, toc, content) whose shapes carry
                         stable ``deck.*`` names that render_pptx.py fills in
  assets/bg/*.pdf        the same slides with all variable text removed, used
                         as page backgrounds by the TeX (PDF) renderer

The background PDFs are exported with PowerPoint, so this step needs macOS or
Windows with PowerPoint installed. Building decks afterwards needs neither.
"""
import copy
import os
import subprocess
import sys
from pathlib import Path

import fitz
from pptx import Presentation

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

# original shape name -> (stable name) per slide; "#n" picks the n-th duplicate
COVER = {"TextBox 5": "deck.title", "TextBox 2": "deck.subtitle"}
TOC = {"TextBox 1086": "deck.toc.section", "선 71#0": "deck.toc.line", "TextBox 1114": "deck.toc.page"}
TOC_KEEP = {"그룹 1083", "TextBox 1084"}
CONTENT = {
    "TextBox 5": "deck.label",
    "TextBox 1090": "deck.title",
    "TextBox 1031": "deck.heading",
    "사각형: 둥근 모서리 7#0": "deck.box",
    "제목 3": "deck.lead",
    "TextBox 10": "deck.bullets",
}
CONTENT_DROP = {"사각형: 둥근 모서리 7#1", "TextBox 19"}


def keyed(slide):
    seen, out = {}, {}
    for sh in slide.shapes:
        n = seen.get(sh.name, 0)
        seen[sh.name] = n + 1
        out["%s#%d" % (sh.name, n)] = sh
        if n == 0:
            out[sh.name] = sh
    return out


def remove(shape):
    el = shape._element
    el.getparent().remove(el)


def drop_slide(prs, index):
    lst = prs.slides._sldIdLst
    sld = lst[index]
    prs.part.drop_rel(sld.rId)
    lst.remove(sld)


def clear_text(shape):
    for p in list(shape.text_frame.paragraphs)[1:]:
        p._p.getparent().remove(p._p)
    for r in list(shape.text_frame.paragraphs[0].runs):
        r._r.getparent().remove(r._r)


def prepare(src: Path, for_background: bool) -> Presentation:
    prs = Presentation(str(src))
    cover, toc, content = prs.slides[0], prs.slides[1], prs.slides[2]

    k = keyed(cover)
    for old, new in COVER.items():
        k[old].name = new
        if for_background:
            remove(k[old])

    k = keyed(toc)
    protos = {k[old]._element for old in TOC}
    for old, new in TOC.items():
        k[old].name = new
    for sh in list(toc.shapes):
        if sh.name in TOC_KEEP:
            continue
        if for_background or sh._element not in protos:
            remove(sh)

    k = keyed(content)
    for old in CONTENT_DROP:
        remove(k[old])
    for old, new in CONTENT.items():
        k[old].name = new
        if for_background:
            if new == "deck.heading":
                clear_text(k[old])  # keep the gradient bar, drop its label
            else:
                remove(k[old])

    drop_slide(prs, 3)
    return prs


def export_pdf(pptx: Path, pdf: Path):
    """PowerPoint -> PDF. PowerPoint for Mac is sandboxed, so work in its container."""
    if sys.platform == "darwin":
        box = Path.home() / "Library/Group Containers/UBF8T346G9.Office/slide-deck"
        box.mkdir(parents=True, exist_ok=True)
        tmp_in, tmp_out = box / "bg.pptx", box / "bg.pdf"
        tmp_in.write_bytes(pptx.read_bytes())
        if tmp_out.exists():
            tmp_out.unlink()
        script = (
            'tell application "Microsoft PowerPoint"\n'
            '  open POSIX file "%s"\n  delay 2\n'
            '  save active presentation in (POSIX file "%s") as save as PDF\n'
            "  close active presentation saving no\nend tell" % (tmp_in, tmp_out)
        )
        subprocess.check_call(["osascript", "-e", script])
        pdf.write_bytes(tmp_out.read_bytes())
    elif os.name == "nt":
        ps = (
            "$a=New-Object -ComObject PowerPoint.Application;"
            "$p=$a.Presentations.Open('%s',$true,$false,$false);"
            "$p.SaveAs('%s',32);$p.Close();$a.Quit()" % (pptx, pdf)
        )
        subprocess.check_call(["powershell", "-NoProfile", "-Command", ps])
    else:
        raise SystemExit("배경 PDF 내보내기는 PowerPoint가 있는 macOS/Windows에서만 됩니다.")


def main():
    src = Path(sys.argv[1]).resolve()
    work = ROOT / ".prepare"
    work.mkdir(exist_ok=True)

    prepare(src, False).save(str(ASSETS / "template.pptx"))
    bg_pptx, bg_pdf = work / "bg.pptx", work / "bg.pdf"
    prepare(src, True).save(str(bg_pptx))
    export_pdf(bg_pptx, bg_pdf)

    doc = fitz.open(str(bg_pdf))
    for i, name in enumerate(["cover", "toc", "content"]):
        one = fitz.open()
        one.insert_pdf(doc, from_page=i, to_page=i)
        one.save(str(ASSETS / "bg" / (name + ".pdf")), garbage=4, deflate=True)
    print("page size (pt):", doc[0].rect.width, doc[0].rect.height)
    for f in sorted((ASSETS / "bg").glob("*.pdf")) + [ASSETS / "template.pptx"]:
        print("%8d  %s" % (f.stat().st_size, f.relative_to(ROOT)))


if __name__ == "__main__":
    main()
