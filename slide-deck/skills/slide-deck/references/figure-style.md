# 그림 스타일

모든 그림의 기준 문장: **minimalistic, elite, dense, no noise.**

스타일은 `assets/tex/deckfig.tex`에 정의돼 있고 빌드가 자동으로 불러온다. 그림 파일에는
`\documentclass`나 `\usepackage` 없이 그림 본문만 쓴다.

```tex
\begin{tikzpicture}[deck]
  \node[box] (a) at (0,0)   {\two{파서}{레이아웃 분석 · OCR}};
  \node[box] (b) at (4.7,0) {\two{청킹}{512 tok · overlap 64}};
  \draw[flow] (a) -- (b);
\end{tikzpicture}
```

## 규칙

네 낱말이 각각 뜻하는 것.

- **minimalistic**: 색은 잉크(검정에 가까운 남색)와 강조색 하나(파랑)뿐이다. 회색은 부차 정보에만 쓴다.
  그림자, 그라데이션, 아이콘, 클립아트, 3D, 장식 테두리를 쓰지 않는다.
- **elite**: 글꼴 하나, 크기 셋, 굵기 둘. 선은 0.6pt 헤어라인, 모서리 반경 2pt. 노드는 격자에 맞춘다
  (같은 행은 같은 y, 같은 열은 같은 x, 같은 종류는 같은 크기).
- **dense**: 노드마다 이름과 한 줄 사양을 같이 적는다(`\two{이름}{수치·방식}`). 빈 상자를 그리지 않는다.
  화살표에 뜻이 있으면 라벨을 붙이고, 수치가 있으면 수치를 적는다. 그림은 영역을 가로로 꽉 채운다.
- **no noise**: 강조는 그림당 한두 곳만 한다. 전부 강조하면 아무것도 강조되지 않는다. 선이 노드나 다른
  선을 가로지르지 않게 배치하고, 범례가 필요 없도록 라벨을 직접 붙인다. 제목은 그림 안에 넣지 않는다
  (슬라이드의 heading이 제목이다).

## 캔버스

- 그림은 **1:1 크기로** 짠다. 1 TikZ 단위 = 1 cm, 글자 크기는 고정이다.
- 쓸 수 있는 크기는 `build.py deck.yaml --regions`가 알려 준다. lead + 글머리 2개인 표준 슬라이드는
  약 **25.2 × 9.1 cm**, 글이 없으면 약 25.2 × 11.8 cm.
- 폭 23~25 cm에 맞추면 배율이 1.0 근처로 나온다. 빌드는 그림을 영역에 맞춰 최대 1.15배까지만 키우고,
  넘치면 줄인다. 0.8배 아래로 줄면 경고가 나오니 그림을 다시 짠다.
- 열 간격의 기준: 폭 36 mm 상자 다섯 개를 4.7 cm 간격으로 놓으면 한 행이 꽉 찬다.

## 노드 스타일

| 스타일 | 모양 | 쓰는 곳 |
|---|---|---|
| `box` | 흰 바탕, 잉크 테두리 | 기본 구성 요소 |
| `soft` | 옅은 회색 면, 테두리 없음 | 보조 구성 요소, 배경 단계 |
| `tint` | 옅은 파랑 면 | 같은 계열로 묶이는 요소 |
| `accent` | 파란 테두리와 글자 | 이 그림에서 말하려는 핵심 요소 하나 |
| `solid` | 남색 면, 흰 글자 | 종착점, 최종 산출물. 글은 `\twoinv{}{}` |
| `ghost` | 회색 점선 | 선택 사항, 폴백, 계획 중 |
| `risk` | 붉은 테두리와 글자 | 장애·위험. 꼭 필요할 때만 |
| `store` | 원통 | 저장소(DB, 큐, 버킷) |
| `pill` | 알약형 | 입력·출력, 외부 주체 |
| `num` | 남색 원 숫자 | 순서 표시. 상자의 `north west`에 얹는다 |

글자만 있는 노드: `glabel`(묶음 이름, 작은 굵은 회색), `note`(주석), `head`(그림 안 소제목), `tag`(파란 꼬리표).

상자 크기는 그림 안에서 한 번에 맞춘다.

```tex
\tikzset{box/.append style={minimum width=36mm, minimum height=11mm},
         pill/.append style={minimum width=36mm}}
```

## 선 스타일

| 스타일 | 모양 | 뜻 |
|---|---|---|
| `flow` | 잉크 실선 화살표 | 기본 흐름 |
| `hot` | 파란 굵은 화살표 | 핵심 경로 하나 |
| `weak` | 회색 점선 화살표 | 비동기, 피드백, 실패 시 |
| `link` | 옅은 실선, 화살촉 없음 | 소속·연관 |

라벨은 `node[elabel] {…}`로 선 위에 얹는다(흰 바탕이라 선을 가린다). 꺾이는 선은 `-|`, `|-`만 쓰고
대각선은 쓰지 않는다.

라벨을 선 위에 얹는 것은 **곧고 충분히 긴 선**(라벨 폭의 두 배 이상)에서만 한다. 그 밖에는 겹친다.

- 짧은 선: 라벨을 선 위쪽으로 띄운다. `node[elabel, fill=none, above=1.2mm] {…}`
- 꺾이는 선(`-|`, `|-`): `pos=`로 얹지 말고 선 옆에 `note` 노드를 좌표로 따로 둔다. 세로 구간의 가운데
  높이에, 선에서 2 mm 떨어뜨려 `anchor=east`나 `anchor=west`로 놓는다.
- 점에서 여러 선이 퍼지는 곳: 라벨은 선이 나가는 반대쪽에 둔다.
- 라벨을 놓은 뒤 묶음 이름(`glabel`)이나 다른 노드와 겹치지 않는지 PNG로 확인한다.

## 묶음

행이나 영역을 테두리로 묶을 때는 배경 레이어에 `fit`으로 그린다. **묶음끼리 좌우 끝을 맞춘다** — 가장 왼쪽·
오른쪽 열의 좌표를 `fit`에 같이 넣는다.

```tex
\begin{pgfonlayer}{background}
  \node[group, fit=(src)(vdb)]              (g1) {};
  \node[group, fit=(tune)(resp)(src |- tune)] (g3) {};   % 왼쪽 끝을 g1과 맞춤
\end{pgfonlayer}
\node[glabel, anchor=south west] at ([yshift=1.2mm]g1.north west) {INDEX · 오프라인 색인};
```

`groupfill`은 테두리 대신 옅은 면으로 묶는다. 한 그림에서는 둘 중 하나만 쓴다.

## 글자

- 굵기: 기본은 5 Medium, 굵게(`\textbf`)는 6 SemiBold다. 5보다 가는 굵기는 쓰지 않는다(동봉하지도 않는다).
- 크기: `\dkM` 9pt(기본), `\dkS` 7.5pt(주석·선 라벨), `\dkL` 11pt(그림 안 소제목). 다른 크기는 쓰지 않는다.
- `\two{이름}{사양}`: 굵은 이름 + 작은 회색 사양 두 줄. 어두운 노드에서는 `\twoinv`.
- `\kw{…}`: 본문 속 파란 강조 낱말.
- 구분은 가운뎃점(` · `)으로 한다. 사양은 낱말로 끊어 쓴다("512 tok · overlap 64").
- TeX 특수문자는 이스케이프한다: `\%`, `\&`, `\_`, `\#`. 화살표 글자(→)는 그대로 쓸 수 있다.
- 따옴표는 둥근따옴표 `“ ”`를 직접 쓴다. 곧은따옴표 `"`는 여는 쪽도 닫는 모양으로 찍힌다.
- `\two`의 인자 안에서는 줄바꿈(`\\`)을 쓰지 않는다. 세 줄 이상인 노드는 줄마다 직접 쓴다:
  `\textbf{제목}\\{\dkS\color{dkMute}첫 줄}\\{\dkS\color{dkMute}둘째 줄}`

## 표

표도 그림이다. `tabular` + `booktabs`를 노드 안에 넣는다. 세로줄과 칸 배경은 쓰지 않는다.

```tex
\begin{tikzpicture}[deck]
  \node[inner sep=0pt] {%
    \renewcommand{\arraystretch}{1.7}%
    \newcolumntype{C}{>{\centering\arraybackslash}p{4.6cm}}%
    \begin{tabular}{@{}p{4.4cm}CCC@{}}
      \toprule
      & \textbf{A안} & \textbf{B안} & \textbf{\color{dkBlue}C안} \\
      \midrule
      Recall@5 & 0.71 & 0.64 & \textbf{\color{dkBlue}0.88} \\
      \bottomrule
    \end{tabular}};
\end{tikzpicture}
```

- 추천안 열 하나만 파랑으로 강조한다.
- 칸 안의 색 글자는 `\textcolor{dkRed}{…}`로 쓴다. `{\color{…}…}`로 칸을 시작하면 줄이 밀린다.
- 폭을 인자로 받는 열 종류는 `\newcolumntype{C}[1]{>{\centering\arraybackslash}p{#1}}`처럼 `#1`로 쓴다
  (`##1`이 아니다).

## 수량을 그릴 때

막대·구간은 실제 비율대로 그린다(눈금 기준을 주석으로 남긴다: `% 1 cm = 57 ms`). 값은 막대 안이나 옆에
직접 적고, 축 눈금은 최소한만 둔다. `examples/sample/figures/pipeline.tex`의 지연 예산 막대 참고.

## 색 이름

`dkInk` 잉크 · `dkNavy` 남색 · `dkBlue` 강조 파랑 · `dkSky` 밝은 파랑 · `dkTint` 파랑 워시 ·
`dkMute` 회색 글자 · `dkHair` 헤어라인 · `dkFill` 회색 워시 · `dkRed` 위험.
이 밖의 색은 정의하지 않는다.

## 점검

- [ ] 강조(`accent`, `hot`, `solid`)가 그림당 두세 곳을 넘지 않는다
- [ ] 같은 행·열의 노드가 정렬돼 있고 같은 종류는 크기가 같다
- [ ] 선이 노드나 다른 선 위를 지나가지 않는다
- [ ] 묶음 테두리의 좌우 끝이 서로 맞는다
- [ ] 사양 없는 빈 상자가 없다
- [ ] 선 라벨이 다른 글자나 선과 겹치지 않는다
- [ ] 따옴표가 둥근따옴표다
- [ ] 빌드 배율이 0.8~1.15 사이다
