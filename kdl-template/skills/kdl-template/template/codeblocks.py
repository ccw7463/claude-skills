"""build.sh가 쓰는 코드 블록 도구: 명령 줄 길이 검사, 구문 강조 잔여 검사, HTML판 만들기, commands.txt 뽑기.

PDF에서 명령을 복사하면 뷰어가 줄바꿈을 제각각 넣는다(자동 줄바꿈된 긴 줄, 구문 강조 <span> 조각마다).
그래서 원고 규칙(명령 상자 / "출력 예" + 출력 상자, `\\` 줄 잇기)을 검사하고, PDF와 함께 [복사] 버튼을 단
HTML판과 명령만 모은 commands.txt를 만든다. 표준 라이브러리만 쓴다.

    python3 codeblocks.py check    <원고.md>              # 긴 명령 줄 경고(stderr). 실패하지 않는다
    python3 codeblocks.py spans    <인쇄용.html>          # <pre> 안 <span>이 있으면 실패
    python3 codeblocks.py html     <인쇄용.html> <HTML판>  # screen.html(복사 버튼·화면 배치)을 넣는다
    python3 codeblocks.py commands <원고.md> <commands.txt>

명령 상자: 바로 앞 문단이 "출력 예"가 아닌 코드 블록. 출력 상자에는 버튼을 달지 않고 검사·추출도 하지 않는다.
"""

from __future__ import annotations

import os
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

OUTPUT_LABEL = "출력 예"
# commands.txt에 넣는 블록 언어. json·yaml 같은 예시 파일은 명령이 아니므로 뺀다.
COMMAND_LANGS = {"", "text", "bash", "sh", "shell", "console"}
FENCE_OPEN = re.compile(r"^(?P<fence>`{3,}|~{3,})\s*(?P<info>.*)$")
CHAPTER = re.compile(r"^# (.+?)\s*\{[^}]*\.chapter-title[^}]*\}\s*$")
SECTION = re.compile(r"^#{3,4} (.+?)\s*(\{[^}]*\})?\s*$")
TITLE = re.compile(r"^title:\s*(.+?)\s*(?:\s#.*)?$", re.M)  # 줄 끝 YAML 주석 제외


def block_lang(info: str) -> str | None:
    """펜스 info 문자열의 언어. raw 블록(```{=html})은 None."""
    info = info.strip()
    if info.startswith("{"):
        if info.startswith("{="):
            return None
        m = re.search(r"\.([\w+-]+)", info)
        return m.group(1).lower() if m else ""
    return info.split()[0].lower() if info else ""


def iter_blocks(source: str):
    """(시작 줄 번호, 언어, 줄 목록, 출력 상자 여부, 직전 장, 직전 절)을 원고 순서로 낸다."""
    lines = source.splitlines()
    i = 0
    if lines and lines[0].strip() == "---":  # front matter 건너뛰기
        i = next((k + 1 for k in range(1, len(lines)) if lines[k].strip() in ("---", "...")), 0)
    chapter = section = None
    last_text = ""
    while i < len(lines):
        line = lines[i]
        m = FENCE_OPEN.match(line)
        if m:
            fence = m.group("fence")
            body: list[str] = []
            j = i + 1
            while j < len(lines) and not (lines[j].startswith(fence[0] * len(fence)) and not lines[j].strip(fence[0]).strip()):
                body.append(lines[j])
                j += 1
            lang = block_lang(m.group("info"))
            if lang is not None:
                yield i + 1, lang, body, last_text == OUTPUT_LABEL, chapter, section
            last_text = ""
            i = j + 1
            continue
        stripped = line.strip()
        if (c := CHAPTER.match(line)):
            chapter, section = (i, c.group(1)), None
        elif (s := SECTION.match(line)):
            section = (i, s.group(1))
        if stripped and not stripped.startswith(":::") and not stripped.startswith("<!--"):
            last_text = stripped.strip("*_ ").rstrip(":：").strip()
        i += 1


def width(text: str) -> int:
    """고정폭 글꼴의 칸 수. 한글 등 전각 글자는 2칸."""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text.expandtabs(4))


def check(md: Path) -> int:
    limit = int(os.environ.get("CMD_MAX_COLS", "88"))
    warned = 0
    for start, _lang, body, is_output, _c, _s in iter_blocks(md.read_text(encoding="utf-8")):
        if is_output:
            continue
        for k, line in enumerate(body):
            if width(line) > limit:
                warned += 1
                print(f"경고: {md.name}:{start + 1 + k}: 명령 줄 {width(line)}칸 > {limit}칸 — PDF 코드 상자에서 "
                      f"자동 줄바꿈되면 복사한 명령이 끊긴다. 줄 끝 '\\'로 나눠 쓴다.", file=sys.stderr)
    return 0


class PreSpanCounter(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.spans = 0

    def handle_starttag(self, tag, attrs):
        if tag == "pre":
            self.depth += 1
        elif tag == "span" and self.depth:
            self.spans += 1

    def handle_endtag(self, tag):
        if tag == "pre" and self.depth:
            self.depth -= 1


def spans(html: Path) -> int:
    counter = PreSpanCounter()
    counter.feed(html.read_text(encoding="utf-8"))
    if counter.spans:
        print(f"오류: <pre> 안 <span> {counter.spans}개 — 구문 강조가 남아 PDF 복사 때 조각마다 줄바꿈이 생긴다"
              " (pandoc --no-highlight 확인).", file=sys.stderr)
        return 1
    return 0


def html(src: Path, dst: Path) -> int:
    snippet = (Path(__file__).with_name("screen.html")).read_text(encoding="utf-8")
    page = src.read_text(encoding="utf-8")
    if "</body>" not in page:
        print("오류: HTML에 </body>가 없다.", file=sys.stderr)
        return 1
    head, tail = page.rsplit("</body>", 1)
    dst.write_text(head + snippet + "</body>" + tail, encoding="utf-8")
    return 0


def commands(md: Path, dst: Path) -> int:
    source = md.read_text(encoding="utf-8")
    title = TITLE.search(source.split("\n---", 1)[0]) if source.startswith("---") else None
    name = title.group(1).strip("'\"") if title else md.stem
    out = [
        f"# {name} — 명령 모음",
        "# 문서(PDF·HTML)의 명령 상자와 같은 내용이다. PDF 대신 여기서 복사해 붙여 넣는다.",
        "# '\\'로 끝나는 줄은 다음 줄과 이어지는 한 명령이다. '#' 뒤는 설명이다.",
    ]
    printed: set[int] = set()
    count = 0
    for _start, lang, body, is_output, chapter, section in iter_blocks(source):
        if is_output or lang not in COMMAND_LANGS:
            continue
        for heading, mark in ((chapter, "==="), (section, "---")):
            if heading and heading[0] not in printed:
                printed.add(heading[0])
                if mark == "===":
                    out.append("")
                out.append(f"# {mark} {heading[1]} {mark}")
        out.append("\n".join(body).rstrip("\n"))
        out.append("")
        count += 1
    dst.write_text("\n".join(out).rstrip("\n") + "\n", encoding="utf-8")
    print(f"commands: {count}개 명령 상자 → {dst}", file=sys.stderr)
    return 0


def main(argv: list[str]) -> int:
    actions = {"check": (check, 1), "spans": (spans, 1), "html": (html, 2), "commands": (commands, 2)}
    if len(argv) < 2 or argv[1] not in actions or len(argv) != 2 + actions[argv[1]][1]:
        print(__doc__, file=sys.stderr)
        return 2
    func, _ = actions[argv[1]]
    return func(*map(Path, argv[2:]))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
