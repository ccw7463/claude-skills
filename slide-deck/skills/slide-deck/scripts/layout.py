"""Single source of truth for slide geometry.

Everything here is in centimetres from the top-left corner of the slide and in
PowerPoint points for type. Both renderers read the result: render_pdf.py draws
the display list verbatim, render_pptx.py fills the template shapes at the same
coordinates. The numbers were measured from PowerPoint's own rendering of the
template, so change them only together with the template.
"""
import re
from pathlib import Path

import fitz

PAGE_W, PAGE_H = 29.6995, 16.5982
PT = 2.54 / 72  # cm per point
LINE = 1.2  # Paperlogy line height in em, as PowerPoint lays it out

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT_FILES = {
    "regular": "Paperlogy-4Regular.ttf",
    "medium": "Paperlogy-5Medium.ttf",
    "semibold": "Paperlogy-6SemiBold.ttf",
    "bold": "Paperlogy-7Bold.ttf",
    "extrabold": "Paperlogy-8ExtraBold.ttf",
}
# what **strong** text switches to
STRONG = {"medium": "bold", "regular": "semibold", "semibold": "extrabold", "bold": "extrabold"}

C_NAVY, C_BLUE, C_SKY = "141B70", "0052F4", "5071DC"
C_GRAY, C_BLACK, C_WHITE, C_BOX, C_DOTS = "7F7F7F", "000000", "FFFFFF", "F5F5F5", "D9D9D9"

# ---- cover -----------------------------------------------------------------
COVER = dict(x=1.181, title_base=14.148, title_size=44, title_min=28,
             sub_base=15.579, sub_size=32, sub_min=18, max_w=13.4)

# ---- table of contents -----------------------------------------------------
TOC = dict(top=0.42, bottom=16.03, left=13.41, right=28.11, gutter=0.9,
           title_dx=0.248, bullet_dx=0.759, item_dx=1.241,
           title_base=0.969, item_base=1.781, item_pitch=0.712,
           tail=0.25, gap=0.432, line_dy=-0.16, line_pad=0.35,
           title_size=18, item_size=11, page_size=10)

# ---- content slide ---------------------------------------------------------
CONTENT = dict(
    label_x=1.439, label_base=1.490, label_size=14,
    title_x=1.439, title_base=2.684, title_size=30, title_spc=-1.22, title_max=23.0,
    heading_x=1.653, heading_base=3.522, heading_size=12, heading_max=16.0,
    box_x=1.40, box_y=3.95, box_w=25.46, box_r=0.085,
    text_x=1.910, text_right=26.46,
    lead_base=0.876, lead_size=14, lead_spc=-0.59, lead_pitch=0.652, lead_tail=0.42,
    lead_to_bullet=0.804, bullet_first=0.60, bullet_size=10.5, bullet_spc=-0.3,
    bullet_pitch=0.534, bullet_indent=0.476, bullet_tail=0.336,
    fig_gap=0.18, fig_bottom=16.03, fig_pad=0.15,
)

FIG_MAX_UPSCALE = 1.15
FIG_WARN_DOWNSCALE = 0.80


class Measure:
    """Text widths from the bundled font files (the same files TeX uses)."""

    def __init__(self):
        self._fonts = {}

    def font(self, weight):
        if weight not in self._fonts:
            self._fonts[weight] = fitz.Font(fontfile=str(ASSETS / "fonts" / FONT_FILES[weight]))
        return self._fonts[weight]

    def width(self, text, weight, size, spc=0.0):
        return (self.font(weight).text_length(text, size) + spc * len(text)) * PT

    def runs_width(self, runs, weight, size, spc=0.0):
        return sum(self.width(t, STRONG[weight] if b else weight, size, spc) for t, b in runs)


def parse_inline(text):
    """'a **b** c' -> [('a ', False), ('b', True), (' c', False)]"""
    out = []
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", str(text))):
        if part:
            out.append((part, i % 2 == 1))
    return out or [("", False)]


def plain(text):
    return "".join(t for t, _ in parse_inline(text))


def wrap(text, m, weight, size, spc, max_w):
    """Greedy word wrap. Returns a list of lines, each a list of (text, strong)."""
    atoms = []  # (word, strong, space_before)
    for seg, strong in parse_inline(text):
        for piece in re.findall(r"\s+|\S+", seg):
            if piece.isspace():
                atoms.append(None)
            else:
                space = bool(atoms) and atoms[-1] is None
                if space:
                    atoms.pop()
                atoms.append((piece, strong, space))
    atoms = [a for a in atoms if a]
    lines, cur = [], []

    def to_runs(items):
        runs = []
        for k, (word, strong, space) in enumerate(items):
            piece = (" " if space and k else "") + word
            if runs and runs[-1][1] == strong:
                runs[-1] = (runs[-1][0] + piece, strong)
            else:
                runs.append((piece, strong))
        return runs

    for atom in atoms:
        trial = to_runs(cur + [atom])
        if cur and m.runs_width(trial, weight, size, spc) > max_w:
            lines.append(to_runs(cur))
            cur = [atom]
        else:
            cur.append(atom)
    if cur:
        lines.append(to_runs(cur))
    return lines or [[("", False)]]


def _text(x, y, runs, weight, size, color, spc=0.0, align="l", underline=None):
    if isinstance(runs, str):
        runs = [(runs, False)]
    return dict(kind="text", x=x, y=y, runs=runs, weight=weight, size=size, color=color,
                spc=spc, align=align, underline=underline)


def fit_size(text, m, weight, size, min_size, max_w, spc=0.0):
    while size > min_size and m.width(text, weight, size, spc) > max_w:
        size -= 1
    return size


def page_range(first, last):
    return str(first) if first == last else "%d–%d" % (first, last)


# ---------------------------------------------------------------------------
def layout_cover(spec, m, warn):
    c = COVER
    title, sub = str(spec.get("title", "")), str(spec.get("subtitle", "") or "")
    ts = fit_size(title, m, "extrabold", c["title_size"], c["title_min"], c["max_w"])
    # keep the title/subtitle hierarchy when a long title has been shrunk
    sub_cap = max(c["sub_min"], int(ts * c["sub_size"] / c["title_size"]))
    ss = fit_size(sub, m, "extrabold", min(c["sub_size"], sub_cap), c["sub_min"], c["max_w"])
    if m.width(title, "extrabold", ts) > c["max_w"]:
        warn("표지 제목이 너무 깁니다(최소 크기에서도 넘침): %r" % title)
    if sub and m.width(sub, "extrabold", ss) > c["max_w"]:
        warn("표지 부제목이 너무 깁니다: %r" % sub)
    items = [_text(c["x"], c["title_base"], title, "extrabold", ts, C_SKY)]
    if sub:
        items.append(_text(c["x"], c["sub_base"], sub, "extrabold", ss, C_WHITE))
    return dict(kind="cover", title=title, subtitle=sub, title_size=ts, sub_size=ss, items=items)


def layout_toc(sections, m, warn):
    t = TOC

    def block_h(sec):
        return t["item_base"] + t["item_pitch"] * max(len(sec["entries"]) - 1, 0) + t["tail"]

    heights = [block_h(s) for s in sections]
    avail = t["bottom"] - t["top"]

    def total(hs):
        return sum(hs) + t["gap"] * max(len(hs) - 1, 0)

    if total(heights) <= avail:
        columns = [list(range(len(sections)))]
    else:
        best = None
        for cut in range(1, len(sections)):
            tall = max(total(heights[:cut]), total(heights[cut:]))
            if best is None or tall < best[0]:
                best = (tall, cut)
        cut = best[1] if best else len(sections)
        columns = [list(range(cut)), list(range(cut, len(sections)))]
        if best is None or best[0] > avail:
            warn("목차가 한 장에 들어가지 않습니다. 섹션이나 라벨 수를 줄이세요.")

    col_w = (t["right"] - t["left"] - t["gutter"] * (len(columns) - 1)) / len(columns)
    items, blocks = [], []
    for ci, col in enumerate(columns):
        x0 = t["left"] + ci * (col_w + t["gutter"])
        x1 = x0 + col_w
        y = t["top"]
        for si in col:
            sec = sections[si]
            title = "%d. %s" % (sec["number"], sec["title"])
            if m.width(title, "bold", t["title_size"]) > col_w - t["title_dx"]:
                warn("목차의 섹션 제목이 깁니다: %r" % sec["title"])
            items.append(_text(x0 + t["title_dx"], y + t["title_base"], title, "bold",
                               t["title_size"], C_NAVY))
            rows = []
            for k, (label, first, last) in enumerate(sec["entries"]):
                base = y + t["item_base"] + t["item_pitch"] * k
                pages = page_range(first, last)
                pw = m.width(pages, "medium", t["page_size"])
                lw = m.width(label, "medium", t["item_size"])
                lx0 = x0 + t["item_dx"] + lw + t["line_pad"]
                lx1 = x1 - pw - t["line_pad"]
                if lx1 - lx0 < 0.6:
                    warn("목차 라벨이 깁니다: %r" % label)
                items.append(dict(kind="bullet", x=x0 + t["bullet_dx"], y=base,
                                  size=t["item_size"], color=C_GRAY))
                items.append(_text(x0 + t["item_dx"], base, label, "medium", t["item_size"], C_GRAY))
                items.append(_text(x1, base, pages, "medium", t["page_size"], C_GRAY, align="r"))
                if lx1 > lx0:
                    items.append(dict(kind="dots", x0=lx0, x1=lx1, y=base + t["line_dy"]))
                rows.append(dict(label=label, pages=pages, base=base, line=(lx0, lx1)))
            blocks.append(dict(x0=x0, x1=x1, y=y, h=heights[si], title=title, rows=rows))
            y += heights[si] + t["gap"]
    return dict(kind="toc", blocks=blocks, items=items)


def layout_content(slide, sec, figure, m, warn):
    """figure: None or dict(w=, h=, vector=bool, ...) natural size in cm."""
    c = CONTENT
    where = "슬라이드 %d" % slide["page"]
    items = []
    out = dict(kind="content", page=slide["page"])

    label = str(slide.get("label") or "")
    title = "%d. %s" % (sec["number"], sec["title"])
    heading = str(slide.get("heading") or "")
    out.update(label=label, title=title, heading=heading)
    if not heading:
        warn("%s: heading(소제목)이 비어 있어 그라데이션 바가 빈 채로 남습니다." % where)
    if m.width(title, "extrabold", c["title_size"], c["title_spc"]) > c["title_max"]:
        warn("%s: 섹션 제목이 깁니다: %r" % (where, sec["title"]))
    if m.width(heading, "medium", c["heading_size"]) > c["heading_max"]:
        warn("%s: 소제목이 길어 바의 밝은 부분에서 흰 글씨가 안 보입니다: %r" % (where, heading))

    if label:
        items.append(_text(c["label_x"], c["label_base"], label, "medium", c["label_size"], C_GRAY))
    items.append(_text(c["title_x"], c["title_base"], title, "extrabold", c["title_size"],
                       C_BLACK, spc=c["title_spc"]))
    if heading:
        items.append(_text(c["heading_x"], c["heading_base"], heading, "medium",
                           c["heading_size"], C_WHITE))

    lead = slide.get("lead")
    bullets = [b for b in (slide.get("bullets") or []) if str(b).strip()]
    max_w = c["text_right"] - c["text_x"]
    y, box = c["box_y"], None
    out.update(lead_lines=[], bullets=[], lead_h=0.0, bullets_top=None)
    if lead or bullets:
        last = None
        if lead:
            lines = wrap(lead, m, "medium", c["lead_size"], c["lead_spc"], max_w)
            if len(lines) > 2:
                warn("%s: lead가 %d줄입니다. 한 문장으로 줄이세요." % (where, len(lines)))
            for i, runs in enumerate(lines):
                last = y + c["lead_base"] + c["lead_pitch"] * i
                w = m.runs_width(runs, "medium", c["lead_size"], c["lead_spc"])
                items.append(_text(c["text_x"], last, runs, "medium", c["lead_size"], C_BLUE,
                                   spc=c["lead_spc"], underline=w))
            out["lead_lines"] = lines
        bottom = (last + c["lead_tail"]) if lead else y
        if bullets:
            base = (last + c["lead_to_bullet"]) if lead else (y + c["bullet_first"])
            out["bullets_top"] = base - 0.51
            bw = max_w - c["bullet_indent"]
            for b in bullets:
                lines = wrap(b, m, "medium", c["bullet_size"], c["bullet_spc"], bw)
                if len(lines) > 2:
                    warn("%s: 글머리 항목이 %d줄입니다: %r" % (where, len(lines), plain(b)[:30]))
                items.append(dict(kind="bullet", x=c["text_x"], y=base, size=c["bullet_size"],
                                  color=C_BLACK))
                for runs in lines:
                    items.append(_text(c["text_x"] + c["bullet_indent"], base, runs, "medium",
                                       c["bullet_size"], C_BLACK, spc=c["bullet_spc"]))
                    last_b = base
                    base += c["bullet_pitch"]
                out["bullets"].append(lines)
            bottom = last_b + c["bullet_tail"]
        box = dict(x=c["box_x"], y=y, w=c["box_w"], h=bottom - y, r=c["box_r"])
        items.insert(0, dict(kind="rect", fill=C_BOX, **box))
        y = bottom + c["fig_gap"]
    out["box"] = box

    region = dict(x=c["box_x"], y=y, w=c["box_w"], h=c["fig_bottom"] - y)
    out["region"] = region
    out["figure"] = None
    if figure:
        rw, rh = region["w"] - 2 * c["fig_pad"], region["h"] - 2 * c["fig_pad"]
        scale = min(rw / figure["w"], rh / figure["h"])
        if figure["vector"]:
            if scale < FIG_WARN_DOWNSCALE:
                warn("%s: 그림이 영역보다 커서 %.0f%%로 축소됩니다(글자가 작아짐). "
                     "그림을 %.1f×%.1fcm 안으로 다시 짜세요." % (where, scale * 100, rw, rh))
            scale = min(scale, FIG_MAX_UPSCALE)
        w, h = figure["w"] * scale, figure["h"] * scale
        placed = dict(x=region["x"] + (region["w"] - w) / 2, y=region["y"] + (region["h"] - h) / 2,
                      w=w, h=h, scale=scale, as_image=str(slide.get("figure_as", "")).lower() == "image",
                      **{k: figure[k] for k in ("pdf", "png", "src", "vec")})
        out["figure"] = placed
        items.append(dict(kind="image", **placed))
    elif box is None:
        warn("%s: 내용도 그림도 없습니다." % where)
    out["items"] = items
    return out


def region_for(slide, m):
    """Figure area (w, h in cm) a slide leaves free — used for authoring hints."""
    dummy = layout_content(dict(slide, page=0), dict(number=0, title=""), None, m, lambda s: None)
    pad = CONTENT["fig_pad"]
    return dummy["region"]["w"] - 2 * pad, dummy["region"]["h"] - 2 * pad
