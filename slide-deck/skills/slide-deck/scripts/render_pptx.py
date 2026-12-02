"""PPTX renderer: fills the bundled template with the same model and geometry.

Text stays live, editable PowerPoint text in the template's own formatting;
figures are placed as high-resolution images. assets/template.pptx holds three
prototype slides whose shapes are named ``deck.*`` (see tools/prepare_template.py).
"""
import copy
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Cm

import figshapes
from layout import ASSETS, CONTENT, TOC

STRONG_FACE = "Paperlogy 7 Bold"
SHAPE_TAGS = {qn("p:sp"), qn("p:pic"), qn("p:grpSp"), qn("p:cxnSp"), qn("p:graphicFrame")}


def _by_name(slide):
    return {sh.name: sh for sh in slide.shapes}


def _wrap(slide, element):
    for sh in slide.shapes:
        if sh._element is element:
            return sh
    raise KeyError("shape not found")


def _remove(shape):
    shape._element.getparent().remove(shape._element)


def _place(shape, x=None, y=None, w=None, h=None):
    if x is not None:
        shape.left = Cm(x)
    if y is not None:
        shape.top = Cm(y)
    if w is not None:
        shape.width = Cm(w)
    if h is not None:
        shape.height = Cm(h)


def _set_runs(p, runs, size=None):
    """Replace a paragraph's text, keeping the first run's formatting."""
    if isinstance(runs, str):
        runs = [(runs, False)]
    existing = p.findall(qn("a:r"))
    proto = existing[0]
    anchor = proto.getprevious()
    for r in existing:
        p.remove(r)
    index = 0 if anchor is None else list(p).index(anchor) + 1
    for text, strong in runs:
        r = copy.deepcopy(proto)
        r.find(qn("a:t")).text = text
        rpr = r.find(qn("a:rPr"))
        if size is not None:
            rpr.set("sz", str(int(round(size * 100))))
        if strong:
            for tag in ("a:latin", "a:ea"):
                face = rpr.find(qn(tag))
                if face is not None:
                    face.set("typeface", STRONG_FACE)
        p.insert(index, r)
        index += 1


def _clone_shape(slide, shape):
    el = copy.deepcopy(shape._element)
    slide.shapes._spTree.append(el)
    new = _wrap(slide, el)
    ids = [int(e.get("id")) for e in slide.shapes._spTree.iter(qn("p:cNvPr"))]
    el.find(".//" + qn("p:cNvPr")).set("id", str(max(ids) + 1))
    return new


def _clone_slide(prs, src):
    dst = prs.slides.add_slide(src.slide_layout)
    for ph in list(dst.placeholders):
        _remove(ph)
    for el in src.shapes._spTree:
        if el.tag in SHAPE_TAGS:
            dst.shapes._spTree.append(copy.deepcopy(el))
    return dst


def _drop_slide(prs, index):
    lst = prs.slides._sldIdLst
    sld = lst[index]
    prs.part.drop_rel(sld.rId)
    lst.remove(sld)


# ---------------------------------------------------------------------------
def _cover(slide, model):
    sh = _by_name(slide)
    _set_runs(sh["deck.title"].text_frame.paragraphs[0]._p, model["title"], model["title_size"])
    if model["subtitle"]:
        _set_runs(sh["deck.subtitle"].text_frame.paragraphs[0]._p, model["subtitle"], model["sub_size"])
    else:
        _remove(sh["deck.subtitle"])


def _toc(slide, model):
    sh = _by_name(slide)
    p_sec, p_line, p_page = sh["deck.toc.section"], sh["deck.toc.line"], sh["deck.toc.page"]
    for b in model["blocks"]:
        box = _clone_shape(slide, p_sec)
        _place(box, x=b["x0"], y=b["y"], w=b["x1"] - b["x0"] - 2.5, h=b["h"])
        paras = box.text_frame._txBody.findall(qn("a:p"))
        _set_runs(paras[0], b["title"])
        item_proto = paras[1]
        for extra in paras[2:]:
            extra.getparent().remove(extra)
        for row in b["rows"]:
            p = copy.deepcopy(item_proto)
            _set_runs(p, row["label"])
            item_proto.addprevious(p)
            x0, x1 = row["line"]
            if x1 > x0:
                line = _clone_shape(slide, p_line)
                _place(line, x=x0, y=row["base"] + TOC["line_dy"], w=x1 - x0, h=0)
            page = _clone_shape(slide, p_page)
            _place(page, x=b["x1"] - 3.4 + 0.254, y=row["base"] - 0.585, w=3.4, h=0.73)
            pp = page.text_frame.paragraphs[0]._p
            ppr = pp.find(qn("a:pPr"))
            ppr.set("algn", "r")
            ppr.set("marL", "0")
            _set_runs(pp, row["pages"])
        item_proto.getparent().remove(item_proto)
    for proto in (p_sec, p_line, p_page):
        _remove(proto)


def _content(slide, model, images_only=False):
    sh = _by_name(slide)
    c = CONTENT
    width = c["text_right"] - c["text_x"] + 0.51

    if model["label"]:
        _set_runs(sh["deck.label"].text_frame.paragraphs[0]._p, model["label"])
    else:
        _remove(sh["deck.label"])

    title = sh["deck.title"]
    p = title.text_frame.paragraphs[0]._p
    _set_runs(p, model["title"])
    _place(title, w=c["title_max"] + 0.6)

    _set_runs(sh["deck.heading"].text_frame.paragraphs[0]._p, model["heading"] or " ")

    box, lead, bullets = sh["deck.box"], sh["deck.lead"], sh["deck.bullets"]
    if model["box"] is None:
        for s in (box, lead, bullets):
            _remove(s)
    else:
        b = model["box"]
        _place(box, x=b["x"], y=b["y"], w=b["w"], h=b["h"])
        gd = box._element.find(".//" + qn("a:gd"))
        gd.set("fmla", "val %d" % round(b["r"] / min(b["w"], b["h"]) * 100000))

        if model["lead_lines"]:
            n = len(model["lead_lines"])
            _place(lead, y=b["y"] + 0.18, w=width, h=0.99 + c["lead_pitch"] * (n - 1))
            runs = []
            for i, line in enumerate(model["lead_lines"]):
                runs.extend(((" " if i and not t.startswith(" ") and k == 0 else "") + t, s)
                            for k, (t, s) in enumerate(line))
            _set_runs(lead.text_frame.paragraphs[0]._p, runs)
        else:
            _remove(lead)

        if model["bullets"]:
            _place(bullets, y=model["bullets_top"], w=width)
            paras = bullets.text_frame._txBody.findall(qn("a:p"))
            proto = paras[0]
            for extra in paras[1:]:
                extra.getparent().remove(extra)
            for lines in model["bullets"]:
                runs = []
                for i, line in enumerate(lines):
                    runs.extend(((" " if i and k == 0 else "") + t, s) for k, (t, s) in enumerate(line))
                p = copy.deepcopy(proto)
                _set_runs(p, runs)
                proto.addprevious(p)
            proto.getparent().remove(proto)
        else:
            _remove(bullets)

    fig = model["figure"]
    if fig:
        if fig.get("vec") and not fig.get("as_image") and not images_only:
            figshapes.emit(slide, fig, fig["vec"])  # editable shapes + text
        else:
            pic = slide.shapes.add_picture(fig["png"], Cm(fig["x"]), Cm(fig["y"]), Cm(fig["w"]), Cm(fig["h"]))
            pic.name = "deck.figure"


def render(slides, out_pptx: Path, images_only=False):
    prs = Presentation(str(ASSETS / "template.pptx"))
    cover, toc, proto = prs.slides[0], prs.slides[1], prs.slides[2]
    for model in slides:
        if model["kind"] == "cover":
            _cover(cover, model)
        elif model["kind"] == "toc":
            _toc(toc, model)
        else:
            _content(_clone_slide(prs, proto), model, images_only)
    _drop_slide(prs, 2)
    prs.save(str(out_pptx))
