#!/usr/bin/env python3
"""slide-deck build entry point.

    python build.py deck.yaml              -> deck.pdf + deck.pptx next to the yaml
    python build.py deck.yaml --preview    -> also PNG previews of every page
    python build.py --figure fig.tex       -> compile one figure, print its size
    python build.py --regions deck.yaml    -> free figure area of every slide

The first run creates a private Python environment and downloads the TeX
engine into the user cache dir (see deckenv.py); nothing is installed system-wide.
"""
import argparse
import os
import runpy
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import deckenv  # noqa: E402


def _reexec_in_venv():
    info = deckenv.ensure()
    if os.environ.get("SLIDE_DECK_IN_VENV") != "1":
        env = dict(os.environ, SLIDE_DECK_IN_VENV="1", PYTHONUTF8="1")
        raise SystemExit(subprocess.call([str(info["python"]), str(Path(__file__).resolve())] + sys.argv[1:], env=env))
    return info


def load_spec(path: Path):
    import yaml

    spec = yaml.safe_load(path.read_text("utf-8")) or {}
    if not spec.get("title"):
        raise SystemExit("deck.yaml: title이 필요합니다.")
    if not spec.get("sections"):
        raise SystemExit("deck.yaml: sections가 필요합니다.")
    return spec


def plan(spec):
    """Number sections and pages (1 = cover, 2 = contents) and derive the contents entries."""
    sections, page = [], 3
    for i, sec in enumerate(spec["sections"], 1):
        slides = sec.get("slides") or []
        if not slides:
            raise SystemExit("섹션 %r 에 slides가 없습니다." % sec.get("title"))
        entries = []
        for sl in slides:
            sl["page"] = page
            label = str(sl.get("label") or sl.get("heading") or "")
            if entries and entries[-1][0] == label:
                entries[-1][2] = page
            else:
                entries.append([label, page, page])
            page += 1
        sections.append(dict(number=i, title=str(sec.get("title", "")), slides=slides,
                             entries=[tuple(e) for e in entries]))
    return sections


def preview(pdf: Path, out_dir: Path, dpi=110):
    import fitz

    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("page-*.png"):
        old.unlink()
    doc = fitz.open(str(pdf))
    paths = []
    for i, page in enumerate(doc, 1):
        p = out_dir / ("page-%02d.png" % i)
        page.get_pixmap(dpi=dpi).save(str(p))
        paths.append(p)
    return paths


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck", nargs="?", help="deck.yaml")
    ap.add_argument("--out", help="출력 폴더(기본: yaml과 같은 폴더)")
    ap.add_argument("--only", choices=["pdf", "pptx"], help="한 가지 형식만 만든다")
    ap.add_argument("--preview", action="store_true", help="PDF 각 쪽을 PNG로도 저장")
    ap.add_argument("--figure", help="그림 .tex 하나만 컴파일해 크기와 PNG 경로를 출력")
    ap.add_argument("--regions", action="store_true", help="슬라이드별 그림 영역 크기만 출력")
    ap.add_argument("--run", nargs=argparse.REMAINDER, help="(유지보수용) 전용 환경에서 스크립트 실행")
    args = ap.parse_args()

    info = _reexec_in_venv()
    if args.run:
        sys.argv = args.run
        runpy.run_path(args.run[0], run_name="__main__")
        return

    import figures
    import layout

    m = layout.Measure()
    try:
        if args.figure:
            src = Path(args.figure).resolve()
            base = src.parent.parent if src.parent.name == "figures" else src.parent
            build = base / ".deck-build"
            figures.prepare_build_dir(build)
            fig = figures.compile_figure(src, build, info["tectonic"])
            print("figure : %s" % src.name)
            print("size   : %.2f x %.2f cm" % (fig["w"], fig["h"]))
            print("png    : %s" % fig["png"])
            return
        if not args.deck:
            ap.error("deck.yaml 경로가 필요합니다.")

        deck = Path(args.deck).resolve()
        spec = load_spec(deck)
        sections = plan(spec)

        if args.regions:
            for sec in sections:
                for sl in sec["slides"]:
                    w, h = layout.region_for(sl, m)
                    print("p%-3d %-28s 그림 영역 %.1f x %.1f cm" % (sl["page"], str(sl.get("heading", ""))[:28], w, h))
            return

        out_dir = Path(args.out).resolve() if args.out else deck.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        build = deck.parent / ".deck-build"
        figures.prepare_build_dir(build)
        name = str(spec.get("output") or deck.stem)

        warnings = []
        slides = [layout.layout_cover(spec, m, warnings.append),
                  layout.layout_toc(sections, m, warnings.append)]
        for sec in sections:
            for sl in sec["slides"]:
                fig = None
                if sl.get("figure"):
                    fig = figures.compile_figure((deck.parent / sl["figure"]).resolve(), build, info["tectonic"])
                model = layout.layout_content(sl, sec, fig, m, warnings.append)
                slides.append(model)
                if model["figure"]:
                    f = model["figure"]
                    print("p%-3d figure %-24s %.1fx%.1fcm -> x%.2f in %.1fx%.1fcm" % (
                        sl["page"], Path(f["src"]).name, fig["w"], fig["h"], f["scale"],
                        model["region"]["w"], model["region"]["h"]))

        if args.only != "pptx":
            import render_pdf

            pdf = out_dir / (name + ".pdf")
            render_pdf.render(slides, build, info["tectonic"], pdf)
            print("PDF    : %s" % pdf)
            if args.preview:
                for p in preview(pdf, build / "preview"):
                    print("preview: %s" % p)
        if args.only != "pdf":
            import render_pptx

            pptx = out_dir / (name + ".pptx")
            render_pptx.render(slides, pptx, images_only=str(spec.get("pptx_figures", "")).lower() == "image")
            print("PPTX   : %s" % pptx)
        for w in warnings:
            print("WARNING: " + w)
        print("slides : %d, warnings: %d" % (len(slides), len(warnings)))
    except figures.BuildError as err:
        raise SystemExit("ERROR: %s" % err)


if __name__ == "__main__":
    main()
