"""Editable figures for the PPTX: a figure PDF redrawn as native PowerPoint objects.

The TeX-rendered figure PDF already contains every stroke, fill and glyph
position. ``extract`` reads them back; ``emit`` writes one PowerPoint group per
figure made of real shapes (rectangles, rounded rectangles, ellipses, lines,
freeforms) and real text boxes set in Paperlogy. The figure is still authored
once, in TikZ, and the PDF deck keeps using the vector PDF itself.

Anything this cannot represent faithfully (embedded images, rotated text,
shadings) makes ``extract`` return None and the caller falls back to a picture.
"""
import re
from xml.sax.saxutils import escape

import fitz
from pptx.oxml import parse_xml

NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
EMU_PT = 12700
EMU_CM = 360000
EPS = 0.05  # pt

# PowerPoint puts the first baseline one em below the top of a zero-inset text
# box set in Paperlogy, and makes single-spaced lines 1.2 em tall.
BASELINE_EM = 1.0
LINE_EM = 1.2


def _hex(rgb):
    return "%02X%02X%02X" % tuple(int(round(max(0.0, min(1.0, c)) * 255)) for c in rgb)


def _face(pdf_font):
    """'ABCDEF+Paperlogy-6SemiBold' -> 'Paperlogy 6 SemiBold' (the installed family name)."""
    name = pdf_font.split("+")[-1]
    m = re.match(r"Paperlogy-(\d)(\w+)$", name)
    return "Paperlogy %s %s" % (m.group(1), m.group(2)) if m else name


def _dash(spec):
    nums = [float(x) for x in re.findall(r"[-\d.]+", spec.split("]")[0])]
    return nums if any(n > 0 for n in nums) else []


# ---------------------------------------------------------------------------
def _shape(d):
    """One PyMuPDF drawing -> a neutral shape dict, or None to skip it."""
    subpaths, cur, start = [], None, None
    for it in d["items"]:
        op = it[0]
        if op == "re":
            r = it[1]
            subpaths.append([("M", r.x0, r.y0), ("L", r.x1, r.y0), ("L", r.x1, r.y1), ("L", r.x0, r.y1), ("Z",)])
            cur = None
            continue
        if op == "qu":
            q = it[1]
            subpaths.append([("M", q.ul.x, q.ul.y), ("L", q.ur.x, q.ur.y), ("L", q.lr.x, q.lr.y),
                             ("L", q.ll.x, q.ll.y), ("Z",)])
            cur = None
            continue
        p0 = it[1]
        if cur is None or abs(p0.x - cur[0]) > EPS or abs(p0.y - cur[1]) > EPS:
            subpaths.append([("M", p0.x, p0.y)])
            start = (p0.x, p0.y)
        if op == "l":
            p1 = it[2]
            subpaths[-1].append(("L", p1.x, p1.y))
            cur = (p1.x, p1.y)
        elif op == "c":
            _, _, c1, c2, p1 = it
            subpaths[-1].append(("C", c1.x, c1.y, c2.x, c2.y, p1.x, p1.y))
            cur = (p1.x, p1.y)
        else:
            return None
        if start and abs(cur[0] - start[0]) <= EPS and abs(cur[1] - start[1]) <= EPS and len(subpaths[-1]) > 2:
            subpaths[-1].append(("Z",))
            cur = None
    if not subpaths:
        return None

    fill = _hex(d["fill"]) if d.get("fill") is not None and "f" in d["type"] else None
    stroke = _hex(d["color"]) if d.get("color") is not None and "s" in d["type"] else None
    xs = [v for sp in subpaths for seg in sp for v in seg[1::2]]
    ys = [v for sp in subpaths for seg in sp for v in seg[2::2]]
    out = dict(kind="path", subpaths=subpaths, fill=fill, stroke=stroke,
               width=d.get("width") or 0.0, dash=_dash(d.get("dashes") or ""),
               round_cap=bool(d.get("lineCap") and d["lineCap"][0] == 1),
               x0=min(xs), y0=min(ys), x1=max(xs), y1=max(ys))

    if len(subpaths) == 1:
        sp = subpaths[0]
        ops = "".join(s[0] for s in sp)
        w, h = out["x1"] - out["x0"], out["y1"] - out["y0"]
        lines = [(sp[i - 1][-2:], s[1:3]) for i, s in enumerate(sp) if s[0] == "L"]
        axis = all(abs(a[0] - b[0]) <= EPS or abs(a[1] - b[1]) <= EPS for a, b in lines)
        if ops == "ML":
            out.update(kind="line", p0=sp[0][1:3], p1=sp[1][1:3])
        elif ops in ("MLLLLZ", "MLLLZ") and axis and w > EPS and h > EPS:
            out["kind"] = "rect"
        elif ops == "MCCCCZ" and w > EPS and h > EPS:
            out["kind"] = "ellipse"
        elif sorted(ops) == sorted("MLCLCLCLCZ") and axis and len(lines) == 4:
            horiz = max(abs(a[0] - b[0]) for a, b in lines)
            radius = (w - horiz) / 2
            if radius > 0:
                out.update(kind="round", r=radius)
    return out


def _texts(page):
    """Text as one box per visual run of glyphs, with word spaces restored.

    XeTeX sets inter-word space as glue, so the PDF has no space glyphs; gaps
    between consecutive glyphs are turned back into spaces here.
    """
    out = []
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            if abs(line["dir"][0] - 1.0) > 1e-3 or abs(line["dir"][1]) > 1e-3:
                return None  # rotated text: not supported
            seg, prev_x1 = None, None
            for span in line["spans"]:
                size = span["size"]
                key = (_face(span["font"]), "%06X" % span["color"], round(size, 2))
                for ch in span["chars"]:
                    c, x0, x1 = ch["c"], ch["origin"][0], ch["bbox"][2]
                    gap = (x0 - prev_x1) if prev_x1 is not None else 0.0
                    if seg is None or gap > 1.5 * size:
                        seg = dict(x0=x0, base=ch["origin"][1], size=size, runs=[])
                        out.append(seg)
                    elif gap > 0.12 * size and not c.isspace() and not seg["runs"][-1][0].endswith(" "):
                        seg["runs"][-1][0] += " "
                    if not seg["runs"] or seg["runs"][-1][1] != key:
                        seg["runs"].append(["", key])
                    seg["runs"][-1][0] += c
                    seg["size"] = max(seg["size"], size)
                    seg["x1"] = x1
                    prev_x1 = x1
    cleaned = []
    for seg in out:
        text = "".join(r[0] for r in seg["runs"])
        if not text.strip():
            continue
        seg["runs"][-1][0] = seg["runs"][-1][0].rstrip()
        cleaned.append(seg)
    return cleaned


def extract(pdf_path):
    page = fitz.open(str(pdf_path))[0]
    if page.get_images():
        return None
    shapes = []
    for d in page.get_drawings():
        if d.get("type") not in ("f", "s", "fs"):
            return None
        s = _shape(d)
        if s:
            shapes.append(s)
    texts = _texts(page)
    if texts is None:
        return None
    # centred text is centred on the node that holds it; keep that when edited
    holders = [s for s in shapes if s["kind"] in ("rect", "round", "ellipse") or s["subpaths"][0][-1][0] == "Z"]
    for t in texts:
        cx, best = (t["x0"] + t["x1"]) / 2, None
        for s in holders:
            if s["x0"] - 1 <= t["x0"] and t["x1"] <= s["x1"] + 1 and s["y0"] - 1 <= t["base"] <= s["y1"] + 1:
                area = (s["x1"] - s["x0"]) * (s["y1"] - s["y0"])
                if best is None or area < best[0]:
                    best = (area, (s["x0"] + s["x1"]) / 2)
        t["align"] = "ctr" if best and abs(best[1] - cx) < 1.0 else "l"
    return dict(w=page.rect.width, h=page.rect.height, shapes=shapes, texts=texts)


# ---------------------------------------------------------------------------
class _Emitter:
    def __init__(self, fig, vec, first_id):
        self.k = fig["w"] * EMU_CM / vec["w"]  # EMU per PDF point (includes the fit scale)
        self.scale = self.k / EMU_PT
        self.ox, self.oy = fig["x"] * EMU_CM, fig["y"] * EMU_CM
        self.next_id = first_id
        self.xml = []

    def X(self, v):
        return int(round(self.ox + v * self.k))

    def Y(self, v):
        return int(round(self.oy + v * self.k))

    def _id(self):
        self.next_id += 1
        return self.next_id

    def _fill(self, s):
        return '<a:solidFill><a:srgbClr val="%s"/></a:solidFill>' % s["fill"] if s["fill"] else "<a:noFill/>"

    def _ln(self, s):
        if not s["stroke"]:
            return "<a:ln><a:noFill/></a:ln>"
        w = max(s["width"], 0.1)
        dash = ""
        if s["dash"]:
            on, off = s["dash"][0], s["dash"][1] if len(s["dash"]) > 1 else s["dash"][0]
            dash = '<a:custDash><a:ds d="%d" sp="%d"/></a:custDash>' % (round(on / w * 100000), round(off / w * 100000))
        return '<a:ln w="%d" cap="%s"><a:solidFill><a:srgbClr val="%s"/></a:solidFill>%s<a:round/></a:ln>' % (
            round(w * self.k), "rnd" if s["round_cap"] else "flat", s["stroke"], dash)

    def _xfrm(self, s, flip=""):
        return '<a:xfrm%s><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>' % (
            flip, self.X(s["x0"]), self.Y(s["y0"]),
            max(self.X(s["x1"]) - self.X(s["x0"]), 0), max(self.Y(s["y1"]) - self.Y(s["y0"]), 0))

    def shape(self, s):
        n = self._id()
        if s["kind"] == "line":
            (ax, ay), (bx, by) = s["p0"], s["p1"]
            flip = (' flipH="1"' if bx < ax else "") + (' flipV="1"' if by < ay else "")
            self.xml.append(
                '<p:cxnSp %s><p:nvCxnSpPr><p:cNvPr id="%d" name="선 %d"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
                '<p:spPr>%s<a:prstGeom prst="line"><a:avLst/></a:prstGeom>%s</p:spPr></p:cxnSp>'
                % (NS, n, n, self._xfrm(s, flip), self._ln(s)))
            return
        if s["kind"] == "rect":
            geom = '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        elif s["kind"] == "ellipse":
            geom = '<a:prstGeom prst="ellipse"><a:avLst/></a:prstGeom>'
        elif s["kind"] == "round":
            adj = s["r"] / min(s["x1"] - s["x0"], s["y1"] - s["y0"]) * 100000
            geom = '<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val %d"/></a:avLst></a:prstGeom>' % min(round(adj), 50000)
        else:
            w = max(self.X(s["x1"]) - self.X(s["x0"]), 1)
            h = max(self.Y(s["y1"]) - self.Y(s["y0"]), 1)
            x0, y0 = self.X(s["x0"]), self.Y(s["y0"])

            def pt(x, y):
                return '<a:pt x="%d" y="%d"/>' % (self.X(x) - x0, self.Y(y) - y0)

            body = []
            for sp in s["subpaths"]:
                for seg in sp:
                    if seg[0] == "M":
                        body.append("<a:moveTo>%s</a:moveTo>" % pt(*seg[1:3]))
                    elif seg[0] == "L":
                        body.append("<a:lnTo>%s</a:lnTo>" % pt(*seg[1:3]))
                    elif seg[0] == "C":
                        body.append("<a:cubicBezTo>%s%s%s</a:cubicBezTo>" % (pt(*seg[1:3]), pt(*seg[3:5]), pt(*seg[5:7])))
                    else:
                        body.append("<a:close/>")
            geom = ('<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
                    '<a:pathLst><a:path w="%d" h="%d"%s>%s</a:path></a:pathLst></a:custGeom>'
                    % (w, h, "" if s["fill"] else ' fill="none"', "".join(body)))
        self.xml.append(
            '<p:sp %s><p:nvSpPr><p:cNvPr id="%d" name="도형 %d"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr>%s%s%s%s</p:spPr></p:sp>' % (NS, n, n, self._xfrm(s), geom, self._fill(s), self._ln(s)))

    def text(self, t):
        n = self._id()
        size = t["size"]
        pad = 0.6 * size  # room so an edited, slightly longer text does not clip visually
        x0 = t["x0"] - (pad if t["align"] == "ctr" else 0)
        x1 = t["x1"] + pad
        top = t["base"] - BASELINE_EM * size
        runs = []
        for text, (face, color, rsize) in t["runs"]:
            runs.append(
                '<a:r><a:rPr lang="ko-KR" altLang="en-US" sz="%d" dirty="0"><a:solidFill><a:srgbClr val="%s"/></a:solidFill>'
                '<a:latin typeface="%s"/><a:ea typeface="%s"/><a:cs typeface="%s"/></a:rPr><a:t>%s</a:t></a:r>'
                % (round(rsize * self.scale * 100), color, face, face, face, escape(text)))
        self.xml.append(
            '<p:sp %s><p:nvSpPr><p:cNvPr id="%d" name="글자 %d"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            '<p:txBody><a:bodyPr wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="t"><a:noAutofit/></a:bodyPr>'
            '<a:lstStyle/><a:p><a:pPr algn="%s"/>%s</a:p></p:txBody></p:sp>'
            % (NS, n, n, self.X(x0), self.Y(top), self.X(x1) - self.X(x0), round(LINE_EM * size * self.k),
               t["align"], "".join(runs)))


def emit(slide, fig, vec):
    """Append the figure to the slide as one group of native shapes."""
    tree = slide.shapes._spTree
    ids = [int(e.get("id")) for e in tree.iter("{http://schemas.openxmlformats.org/presentationml/2006/main}cNvPr")]
    gid = max(ids + [1]) + 1
    em = _Emitter(fig, vec, gid)
    for s in vec["shapes"]:
        em.shape(s)
    for t in vec["texts"]:
        em.text(t)
    x, y = round(fig["x"] * EMU_CM), round(fig["y"] * EMU_CM)
    w, h = round(fig["w"] * EMU_CM), round(fig["h"] * EMU_CM)
    group = parse_xml(
        '<p:grpSp %s><p:nvGrpSpPr><p:cNvPr id="%d" name="deck.figure"/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/><a:chOff x="%d" y="%d"/><a:chExt cx="%d" cy="%d"/></a:xfrm></p:grpSpPr>'
        '</p:grpSp>' % (NS, gid, x, y, w, h, x, y, w, h))
    for xml in em.xml:
        group.append(parse_xml(xml))
    tree.append(group)
    return len(em.xml)
