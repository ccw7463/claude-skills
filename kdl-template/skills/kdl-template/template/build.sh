#!/bin/sh
# KDL 명세서 디자인 문서 빌드: 원고(Markdown) → HTML → PDF.
#
#   sh build.sh <원고.md> [출력.pdf]
#
# pandoc은 호스트, Chromium은 Playwright 이미지를 쓰고 호스트의 한글 글꼴(/usr/share/fonts)을 읽기 전용으로 넘긴다.
# 표지·PDF 제목·꼬리말은 원고 front matter에서 manual.html5가 채운다. 출력 기본값은 원고 옆 <원고 이름>.pdf다.
set -eu

TPL=$(cd "$(dirname "$0")" && pwd)
SRC=${1:?usage: build.sh <원고.md> [출력.pdf]}
test -f "$SRC" || { echo "원고 없음: $SRC" >&2; exit 1; }
SRC_DIR=$(cd "$(dirname "$SRC")" && pwd)
NAME=$(basename "$SRC" .md)
OUT=${2:-$SRC_DIR/$NAME.pdf}
PLAYWRIGHT_IMAGE=${PLAYWRIGHT_IMAGE:-mcr.microsoft.com/playwright:v1.61.1-noble}

# Docker 데몬이 볼 수 있도록 작업 폴더를 출력 폴더 아래에 둔다(/tmp는 셸 환경에 따라 데몬과 다를 수 있다).
mkdir -p "$(dirname "$OUT")"
OUT=$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")
WORK=$(dirname "$OUT")/.build-$$
mkdir -p "$WORK"
trap 'rm -rf "$WORK"' EXIT

# front matter(--- ... ---)는 메타데이터로만 쓰고 본문에 넣지 않는다.
# --self-contained로 CSS·원고 상대 경로 이미지를 HTML 한 파일에 넣는다(컨테이너에는 작업 폴더만 마운트).
# manual.html5가 쓰는 pandoc 기본 스타일 조각(styles.html)은 설치된 pandoc에서 꺼내 템플릿 옆에 둔다.
cp "$TPL/manual.css" "$TPL/manual.html5" "$WORK/"
pandoc --print-default-data-file templates/styles.html > "$WORK/styles.html"
(cd "$WORK" && pandoc "$SRC_DIR/$NAME.md" \
  --from markdown+yaml_metadata_block+pipe_tables+backtick_code_blocks-implicit_figures --to html5 \
  --template "$WORK/manual.html5" --resource-path "$SRC_DIR:$WORK" --self-contained \
  --output "$WORK/manual.html")
# pandoc이 표 열 너비를 Markdown 구분선 길이로 고정한다. 내용에 맞게 브라우저가 정하도록 뺀다.
sed -i -e '/<colgroup>/,/<\/colgroup>/d' -e 's/ style="width:[0-9.]*%;*"//g' "$WORK/manual.html"

docker run --rm --shm-size=1g --user "$(id -u):$(id -g)" \
  -v "$WORK:/work" -v /usr/share/fonts:/usr/share/fonts/host:ro \
  -e HOME=/tmp "$PLAYWRIGHT_IMAGE" \
  sh -c 'fc-cache -f >/dev/null 2>&1 || true; /ms-playwright/chromium-*/chrome-linux64/chrome --headless --no-sandbox --disable-gpu \
    --no-pdf-header-footer --print-to-pdf=/work/manual.pdf file:///work/manual.html 2>&1 | grep -v dbus || true'
test -s "$WORK/manual.pdf"

cp "$WORK/manual.pdf" "$OUT"
[ -n "${KEEP_HTML:-}" ] && cp "$WORK/manual.html" "${OUT%.pdf}.html"
echo "$OUT"
