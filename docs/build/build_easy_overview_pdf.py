"""쉽게 보는 진행 상황 PDF: 처음 보는 사람도 프로젝트가 무엇이고 지금 어디까지 왔는지 따라올 수 있게 정리
사용: python build_easy_overview_pdf.py <출력 PDF>
  숫자는 out/virtual_run/결과.csv(gpt-4o-mini), 결과_q14-oa.csv(qwen2.5:14b)에서 옮겨 적음(2026-10-27)
"""
import sys

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import CondPageBreak, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = sys.argv[1]

pdfmetrics.registerFont(TTFont("Malgun", r"C:\Windows\Fonts\malgun.ttf"))
pdfmetrics.registerFont(TTFont("MalgunBd", r"C:\Windows\Fonts\malgunbd.ttf"))
for b, i in [(0, 0), (1, 0), (0, 1), (1, 1)]:
    addMapping("Malgun", b, i, "MalgunBd" if b else "Malgun")

INK = colors.HexColor("#111111")
GRAY = colors.HexColor("#555555")
HEAD_BG = colors.HexColor("#e7e7e7")
GRID = colors.HexColor("#8c8c8c")
NEW_BG = colors.HexColor("#eef3fb")
BOX_BG = colors.HexColor("#f6f6f6")
BAR = colors.HexColor("#3f6fb5")
BAR_REF = colors.HexColor("#b9b9b9")

base = ParagraphStyle("base", fontName="Malgun", fontSize=9.6, leading=16.5, textColor=INK, wordWrap="CJK")
title = ParagraphStyle("title", parent=base, fontName="MalgunBd", fontSize=14, leading=21, spaceAfter=4)
h1 = ParagraphStyle("h1", parent=base, fontName="MalgunBd", fontSize=11.5, leading=18, spaceBefore=13, spaceAfter=5,
                    keepWithNext=1)
h2 = ParagraphStyle("h2", parent=base, fontName="MalgunBd", fontSize=10, leading=16, spaceBefore=7, spaceAfter=3,
                    keepWithNext=1)
body = ParagraphStyle("body", parent=base, spaceAfter=4)
bullet = ParagraphStyle("bullet", parent=base, leftIndent=24, bulletIndent=9, spaceAfter=2)
note = ParagraphStyle("note", parent=base, fontSize=8.6, leading=14, textColor=GRAY, spaceAfter=4)
cell = ParagraphStyle("cell", parent=base, fontSize=8.7, leading=13.5)
cellc = ParagraphStyle("cellc", parent=cell, alignment=1)
headc = ParagraphStyle("headc", parent=cell, fontName="MalgunBd", alignment=1)

W = A4[0] - 2 * 22 * mm
story = []


def P(t, s=body):
    story.append(Paragraph(t, s))


def B(items):
    for t in items:
        story.append(Paragraph(t, bullet, bulletText="·"))


def T(rows, widths, center=(), extra=()):
    data = [[Paragraph(c, headc) for c in rows[0]]]
    for r in rows[1:]:
        data.append([Paragraph(c, cellc if i in center else cell) for i, c in enumerate(r)])
    t = Table(data, colWidths=[W * w for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, GRID),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        *extra,
    ]))
    story.append(t)
    story.append(Spacer(1, 6))


def box(lines):
    """회색 상자 하나에 예시 문장들"""
    t = Table([[[Paragraph(x, cell) for x in lines]]], colWidths=[W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BOX_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, GRID),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(t)
    story.append(Spacer(1, 6))


def flow(steps):
    """가로 흐름도: steps = [(제목, 설명, 강조 여부)]"""
    n, gap, h = len(steps), 16, 62
    bw = (W - gap * (n - 1)) / n
    d = Drawing(W, h)
    for i, (head, sub, hot) in enumerate(steps):
        x = i * (bw + gap)
        d.add(Rect(x, 2, bw, h - 4, rx=4, ry=4, fillColor=NEW_BG if hot else BOX_BG, strokeColor=GRID,
                   strokeWidth=0.6))
        d.add(String(x + bw / 2, h - 20, head, fontName="MalgunBd", fontSize=9, fillColor=INK, textAnchor="middle"))
        for k, s in enumerate(sub.split("\n")):
            d.add(String(x + bw / 2, h - 36 - k * 12, s, fontName="Malgun", fontSize=7.6, fillColor=GRAY,
                         textAnchor="middle"))
        if i < n - 1:
            ax = x + bw + 3
            d.add(Polygon([ax, h / 2 + 4, ax + gap - 6, h / 2, ax, h / 2 - 4], fillColor=GRAY, strokeColor=None))
    story.append(d)
    story.append(Spacer(1, 6))


def bars(items, full):
    """정확도 막대 (가로). items = [(이름, 맞힌 수, 참고 여부)]"""
    row_h, label_w, h = 18, 190, 18 * len(items) + 22
    bw = W - label_w - 70
    d = Drawing(W, h)
    for k in range(0, 101, 25):
        x = label_w + bw * k / 100
        d.add(Line(x, 16, x, h, strokeColor=colors.HexColor("#dddddd"), strokeWidth=0.5))
        d.add(String(x, 4, f"{k}%", fontName="Malgun", fontSize=7, fillColor=GRAY, textAnchor="middle"))
    for i, (name, v, ref) in enumerate(items):
        y = h - (i + 1) * row_h
        d.add(String(label_w - 6, y + 4, name, fontName="Malgun", fontSize=8, fillColor=INK, textAnchor="end"))
        d.add(Rect(label_w, y + 1, bw * v / full, row_h - 6, fillColor=BAR_REF if ref else BAR, strokeColor=None))
        d.add(String(label_w + bw * v / full + 4, y + 4, f"{v} / {full} ({v / full:.0%})", fontName="Malgun",
                     fontSize=8, fillColor=INK))
    story.append(d)
    story.append(Spacer(1, 4))


# ── 표지 ─────────────────────────────────────────────
P("쉽게 보는 진행 상황 — 지금 어디까지 왔나", title)
P("2026-10-27 기준. 다른 진행 문서들은 작업 기록이라 용어가 많다. 이 문서는 처음 보는 사람도 따라올 수 있게 "
  "<b>무엇을 만드는지 → 어떻게 점수를 매기는지 → 지금 점수 → 남은 일</b> 순서로 다시 정리한 것이다. "
  "맨 끝에 용어 풀이가 있다.", note)

P("세 줄 요약", h1)
box(["<b>1.</b> 전원 IC를 이렇게 써도 되는지 묻는 질문에 데이터시트를 찾아 읽고 <b>적합 / 경계 / 부적합 / 판정 불가</b>로 "
     "답하는 도구를 만들고 있다.",
     "<b>2.</b> 개발용 AI(gpt-4o-mini, 외부 유료 API)로는 연습 문제 178개 중 <b>156개(88%)</b>를 맞힌다.",
     "<b>3.</b> 회사 안에서 돌릴 로컬 AI(qwen2.5:14b, 데스크탑 그래픽카드)는 지금 <b>120개(67%)</b>다. "
     "이 차이를 줄이는 것이 지금 하는 일이다."])

# ── 1. 무엇을 만드나 ─────────────────────────────────
P("1. 무엇을 만드는 도구인가", h1)
P("회로 설계자가 전원 IC(전압을 바꿔 주는 칩)를 고를 때, 데이터시트 수십 쪽을 뒤져 '이 조건에서 써도 되나?'를 "
  "직접 확인한다. 이 도구는 그 확인을 대신 해 준다.")
box(["<b>질문 예</b>: TLV755P(DYD 패키지)로 입력 3 V를 출력 2.5 V로, 300 mA, 주변 온도 40°C에서 써도 되나요?",
     "<b>도구가 하는 일</b>: 데이터시트에서 입력 전압 범위, 최대 출력 전류, 드롭아웃 전압, 열저항(RθJA)을 찾아 계산함",
     "<b>답</b>: <b>적합</b> — 칩 온도 약 53.9°C(한계 안), 드롭아웃 여유 180 mV"])
P("왜 로컬 AI인가: 대상은 보안 때문에 사내 자료를 외부 AI(ChatGPT 등)에 보낼 수 없는 회사다. 그래서 <b>최종 버전은 "
  "회사 PC 안에서 도는 AI</b>여야 한다. 노트북에서 쓰는 gpt-4o-mini는 개발을 빨리 하려고 잠깐 쓰는 '대역'이다.")

# ── 2. 어떻게 동작하나 ───────────────────────────────
P("2. 어떻게 동작하나 (3단계)", h1)
flow([("① 찾기", "데이터시트에서 질문과\n관련 있는 쪽을 찾음", False),
      ("② 뽑기 (AI)", "찾은 쪽의 표에서 필요한\n값만 목록으로 뽑음", True),
      ("③ 판정 (코드)", "뽑은 값으로 계산하고\n적합/경계/부적합 결정", False)])
B(["<b>AI는 ② 뽑기만 한다.</b> 계산과 판정은 정해진 코드가 해서, AI가 계산을 틀리는 일을 없앴다.",
   "값을 못 찾으면 추측하지 않고 <b>판정 불가</b>로 답한다. 틀린 '적합'보다 '모르겠다'가 안전하기 때문이다.",
   "AI가 뽑은 값 중 이상한 것(단위 착오, 엉뚱한 칸)은 ②와 ③ 사이에서 <b>코드가 데이터시트 원문과 대조해 바로잡는다.</b> "
   "지금까지의 개선은 대부분 이 '바로잡기'를 하나씩 더한 것이다."])

# ── 3. 점수 매기는 법 ────────────────────────────────
P("3. 점수는 어떻게 매기나", h1)
P("정답이 정해진 질문(문항)을 잔뜩 만들어 놓고, 도구의 답이 정답과 같은지 센다. 문항은 모두 222개다.")
T([["문항 종류", "무엇인가", "왜 필요한가"],
   ["공개 원본", "실제 TI 데이터시트 12개 부품에 대한 질문", "실제 문서에서 잘 되는지 확인"],
   ["가상 값변경", "실제 데이터시트를 복사해 숫자만 바꾼 가짜 부품",
    "AI가 문서를 읽지 않고 <b>외워 둔 값</b>으로 답하면 틀리게 됨 → 정말 문서를 읽는지 확인"],
   ["가상 값삭제", "필요한 값을 지운 가짜 부품 (정답은 '판정 불가')",
    "값이 없을 때 지어내지 않고 '모르겠다'고 하는지 확인"]],
  [0.17, 0.40, 0.43], center=(0,))
T([["나눔", "개수", "비유", "규칙"],
   ["개발 문항", "178", "연습 문제", "개선할 때마다 이걸로 잼. 이 문서의 모든 점수는 이것"],
   ["홀드아웃", "44", "기말 시험", "<b>한 번도 안 풀어 봄.</b> 연습 문제에만 맞춰진 것은 아닌지, 마지막에 로컬 AI로 딱 한 번만 품"]],
  [0.15, 0.08, 0.13, 0.64], center=(0, 1, 2))

# ── 4. 지금까지의 흐름 ───────────────────────────────
P("4. 지금까지 한 일 (시간 순)", h1)
T([["시기", "한 일", "결과"],
   ["1. 파일럿", "부품 5개, 질문 10개로 방식이 되는지 시험. 검색·추출 방식 여러 가지 비교", "채점 18/20 → 방식 채택"],
   ["2. 평가셋", "가상 부품(값변경·값삭제)을 PDF로 만들고 문항 자동 생성. 부품을 12개로 늘림", "문항 222개(연습 178 / 시험 44)"],
   ["3. 개선 (노트북)", "gpt-4o-mini로 개선을 <b>하나씩</b> 넣고 매번 잼(아래 표)", "117 → <b>156 / 178</b>"],
   ["4. 로컬 AI (데스크탑)", "Ollama로 로컬 AI 4종을 같은 방식으로 돌려 비교. 가장 나은 qwen2.5:14b의 오답을 분석해 "
    "바로잡기(mv) 추가", "79 → <b>120 / 178</b>"],
   ["5. 합치기", "노트북 작업과 데스크탑 작업을 하나로 병합, 정리 문서 작성", "깃에 올림(72b17e6)"]],
  [0.19, 0.53, 0.28], center=(0,))

P("개선 단계 (gpt-4o-mini, 연습 문제 178개)", h2)
P("단계 이름은 앞 단계에 하나씩 더한 것이다. 예를 들어 'prow'는 base부터 prow까지 모두 켠 상태다.", note)
T([["단계", "쉽게 말하면", "정답"],
   ["base", "파일럿에서 고른 방식 그대로", "117"],
   ["k3 · grp · pkg", "더 많은 쪽을 찾고, 항목별로 따로 뽑고, 표의 패키지 칸을 표시해 줌", ""],
   ["sec", "'절대 최대 정격'(넘으면 고장 나는 한계) 값을 '권장 동작 조건' 값으로 잘못 쓰면 바로잡음", "157"],
   ["gnd", "AI가 뽑은 값이 원문에 없는 숫자면 지움(지어낸 값 막기)", ""],
   ["<b>prow (채택)</b>", "표 줄에 적힌 패키지 이름을 빠진 행에 채움", "<b>156</b>"],
   ["k4 (안 씀)", "쪽을 하나 더 찾음 → 공개 원본은 늘고 가상 부품은 줄어 채택 안 함", "155"]],
  [0.17, 0.71, 0.12], center=(0, 2), extra=[("BACKGROUND", (0, 5), (-1, 5), NEW_BG)])
P("sec(157)가 prow(156)보다 하나 많지만, gnd·prow는 지어낸 값을 막는 안전장치라 채택했다. 빈칸은 중간 단계라 따로 "
  "적지 않음.", note)

# ── 5. 로컬 AI ───────────────────────────────────────
P("5. 로컬 AI는 어떤가", h1)
bars([("gpt-4o-mini (개발용 대역)", 156, True), ("qwen2.5:14b, 바로잡기 전", 79, False),
      ("qwen2.5:14b + mv (지금)", 120, False)], 178)
P("연습 문제 178개, 채택 단계(prow) 기준. 회색은 비교 기준이다.", note)
story.append(CondPageBreak(45 * mm))   # 설명 문장과 예시 상자가 쪽 사이로 갈라지지 않게
P("왜 로컬 AI가 많이 틀렸나", h2)
P("오답을 열어 보니 표를 못 읽은 게 아니라 <b>단위를 다르게 적은 것</b>이 대부분이었다.")
box(["데이터시트: 입력 전압 1.45 V",
     "qwen2.5:14b가 뽑은 값: <b>1450</b> (mV로 적음)",
     "→ 코드가 '입력 전압 1450 V는 말이 안 된다'며 버림 → 값이 없으니 <b>판정 불가</b>"])
P("그래서 <b>mv 단계</b>를 만들었다. 뽑은 숫자가 원문에 없고, 1000으로 나눈 숫자는 원문에 있으면 V로 되돌린다. "
  "크기만 보고 고치지 않고 원문과 대조하므로 잘못 고칠 위험이 작다. 이것만으로 <b>79 → 120</b>이 됐다.")
P("남은 오답 58개", h2)
T([["어떤 오답인가", "개수", "의미"],
   ["판정 불가 (정답은 적합·경계·부적합)", "47", "값을 못 찾았거나 버려져 '모르겠다'고 함. 안전하지만 쓸모가 떨어짐"],
   ["판정이 다름 (예: 경계인데 부적합)", "11", "그중 정답이 부적합·경계·판정 불가인데 <b>적합</b>이라고 한 것 4개 — 가장 위험한 오답"]],
  [0.36, 0.09, 0.55], center=(1,))
P("남은 원인도 대부분 형식 문제다: 출력 전류를 mA로 적음(1 A → 1000), 드롭아웃 조건의 출력 전압을 mV로 적음, "
  "열저항 표에서 보드 종류(EVM ↔ JEDEC)를 뒤바꿔 붙임. 다만 '드롭아웃 표의 온도 블록을 빠뜨리는' 문제는 AI를 키워도 "
  "나아지지 않아 따로 손봐야 한다.")

# ── 6. 다음 할 일 ────────────────────────────────────
P("6. 다음 할 일 (순서대로)", h1)
T([["순서", "할 일", "왜", "어디서"],
   ["1", "출력 전류 mA → A 바로잡기", "mv와 같은 방식. 남은 형식 오류 중 하나", "데스크탑"],
   ["2", "드롭아웃 조건 칸 mV 바로잡기", "같은 이유", "데스크탑"],
   ["3", "열저항 보드 착오 바로잡기", "지워진 값을 다른 칸 값으로 채워 '적합'이라고 하는 위험한 오류", "데스크탑"],
   ["4", "검색(①)까지 로컬로(--emb bge)", "지금은 ① 찾기에 아직 OpenAI 결과를 씀. 완전 로컬이어야 최종 버전", "데스크탑"],
   ["5", "최종 모델 고르고 시험(홀드아웃) 1회", "여러 번 재서 가장 나은 로컬 AI 확정 → 기말 시험", "데스크탑"],
   ["6", "새 부품 7개의 가상 부품 추가", "가상 부품이 원래 5개 부품 것뿐이라 늘림(시험 전에 해야 함)", "노트북"],
   ["7", "사내 설계 기준서·기준 문항, 제안서 반영", "제출물은 제안서 PDF", "노트북"]],
  [0.08, 0.32, 0.46, 0.14], center=(0, 3))
P("6번은 문항을 늘리므로 5번의 시험보다 먼저 끝내는 것이 순서상 맞다. 1~4는 비용 없이 데스크탑에서 바로 할 수 있다.",
  note)

P("지금 문제는 없나", h2)
B(["<b>막힌 것은 없다.</b> 코드·결과·캐시 모두 깃에 올라가 있고 노트북과 데스크탑이 같은 상태다.",
   "<b>가장 큰 숙제는 점수 차이</b>: 로컬 120 vs 대역 156. 최종 버전은 로컬이라 이 숫자가 실제 성능이다.",
   "데스크탑에는 API 키가 없어 gpt-4o-mini 새 실행은 노트북에서만 된다. 로컬 AI 실행은 데스크탑에서만 된다.",
   "모든 점수는 한 번씩 잰 것이다. 몇 문항 차이는 우연일 수 있어, 최종 선택 전에 반복 측정한다."])

# ── 7. 용어 ──────────────────────────────────────────
story.append(CondPageBreak(80 * mm))
P("7. 용어 풀이", h1)
T([["용어", "뜻"],
   ["LDO · 벅 컨버터", "전원 IC 종류. 높은 전압을 낮은 전압으로 바꿔 주는 칩"],
   ["드롭아웃 전압", "LDO가 제대로 동작하려면 입력이 출력보다 최소한 이만큼 높아야 하는 전압 차이"],
   ["RθJA (열저항)", "칩이 1 W를 쓸 때 주변보다 몇 °C 뜨거워지는지. 칩 온도 계산에 씀. 측정 보드(JEDEC·EVM)마다 값이 다름"],
   ["패키지", "같은 칩의 외형(DBV, DYD 등). 패키지마다 열저항이 다름"],
   ["경계", "한계 안이지만 여유가 작음(예: 칩 온도가 한계에 가까움)"],
   ["RAG", "AI에게 문서를 찾아서 같이 보여 주고 답하게 하는 방식(① 찾기 + ② 뽑기)"],
   ["임베딩", "① 찾기에서 질문과 비슷한 쪽을 고르려고 글을 숫자로 바꾸는 것. 지금은 OpenAI 것, 다음엔 로컬(bge-m3)"],
   ["Ollama", "PC에서 AI 모델을 돌려 주는 프로그램. 데스크탑(RTX 3060)에 설치"],
   ["qwen2.5:14b", "로컬 AI 후보 중 지금 가장 나은 모델(140억 개 매개변수, 4비트로 줄여 그래픽카드에 올림)"],
   ["캐시", "한 번 보낸 AI 요청과 답을 저장해 둔 것. 같은 요청은 다시 보내지 않아 비용 0"],
   ["구성 · 단계", "개선 하나하나의 이름(base, sec, prow, mv …). 하나씩 켜며 효과를 잼"],
   ["혼입", "가상 부품 질문에 원래 부품의 값이 섞여 나온 것(AI가 외운 값을 쓴 흔적). 지금 0"]],
  [0.2, 0.8])

P("더 자세한 기록: docs/판정파일럿_개선과정_김승현.pdf(파일럿), docs/가상부품_평가셋_진행상황_김승현.pdf(평가셋·개선), "
  "docs/로컬모델_진행상황_김승현.pdf(로컬 AI). 이 문서의 빌드 스크립트: docs/build/build_easy_overview_pdf.py", note)


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="쉽게 보는 진행 상황")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
