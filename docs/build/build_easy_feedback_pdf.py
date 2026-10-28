"""쉽게 보는 진행 상황 2 PDF: '쉽게 보는 진행 상황' 이후(2026-10-27 ~ 28)를 용어 없이 정리
사용: python build_easy_feedback_pdf.py <출력 PDF>
  숫자는 로컬모델_피드백반영_보고서와 같음(out/virtual_run의 결과 CSV와 실행 출력)
"""
import sys

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import CondPageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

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
OC = [colors.HexColor("#3f6fb5"), colors.HexColor("#c4c4c4"), colors.HexColor("#e0b44c"), colors.HexColor("#c0392b")]
OUTCOMES = ["맞음", "모르겠다", "너무 깐깐", "위험"]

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


def stacked(items, full):
    """4가지 채점 누적 막대. items = [(이름, [맞음, 모르겠다, 너무 깐깐, 위험])]"""
    row_h, label_w = 22, 150
    h = row_h * len(items) + 34
    bw = W - label_w - 10
    d = Drawing(W, h)
    for i, (name, vals) in enumerate(items):
        y = h - (i + 1) * row_h
        d.add(String(label_w - 6, y + 6, name, fontName="Malgun", fontSize=8, fillColor=INK, textAnchor="end"))
        x = label_w
        for v, c in zip(vals, OC):
            w = bw * v / full
            d.add(Rect(x, y + 1, w, row_h - 6, fillColor=c, strokeColor=colors.white, strokeWidth=0.5))
            if w > 16:
                d.add(String(x + w / 2, y + 6, str(v), fontName="Malgun", fontSize=7.5,
                             fillColor=colors.white if c in (OC[0], OC[3]) else INK, textAnchor="middle"))
            x += w
    lx = label_w
    for name, c in zip(OUTCOMES, OC):
        d.add(Rect(lx, 8, 8, 8, fillColor=c, strokeColor=None))
        d.add(String(lx + 11, 9, name, fontName="Malgun", fontSize=7.6, fillColor=INK))
        lx += 70
    story.append(d)
    story.append(Spacer(1, 4))


# ── 표지 ─────────────────────────────────────────────
P("쉽게 보는 진행 상황 2 — 회사 PC 안의 AI로 어디까지 왔나", title)
P("2026-10-28 기준. '쉽게 보는 진행 상황'(10-27)의 다음 편. 자세한 숫자와 근거는 '로컬모델_피드백반영_보고서'에 있다. "
  "맨 끝에 용어 풀이가 있다.", note)

P("세 줄 요약", h1)
box(["<b>1.</b> 회사 PC 안에서만 도는 AI(인터넷 연결 없음)로 연습 문제 293개 중 <b>약 223개(76%)</b>를 맞힌다. "
     "4번 다시 재도 221~225개로 거의 같다.",
     "<b>2.</b> 틀린 것도 대부분 '모르겠다'고 답한 것이다. <b>나쁜 설계를 '써도 된다'고 통과시킨 경우는 4번 측정 모두 0번</b>이다.",
     "<b>3.</b> 같은 AI에게 데이터시트 없이 기억만으로 풀게 하면 83개(28%)만 맞히고, 절반이 넘는 154개에서 위험하게 틀린다."])

# ── 1. 지난번 이후 ───────────────────────────────────
P("1. 지난번 문서 이후 무엇을 했나", h1)
T([["순서", "한 일", "결과"],
   ["1", "회사 PC AI의 실수를 하나씩 고침", "연습 문제 178개 중 120 → 152개"],
   ["2", "데이터시트에서 필요한 쪽을 찾는 일까지 회사 PC로 옮김", "완전히 회사 PC 안에서 153개"],
   ["3", "연습 문제와 시험 문제를 늘림", "문제 222 → 366개"],
   ["4", "받은 의견 5가지를 반영(채점 방식, 문제 종류, 비교 기준, 답 형식, 반복 측정)", "아래 3~7절"],
   ["5", "같은 조건으로 4번 다시 재 봄", "221~225개로 안정"]],
  [0.08, 0.6, 0.32], center=(0,))

# ── 2. 실수 고치기 ───────────────────────────────────
P("2. 회사 PC AI의 실수 고치기", h1)
P("회사 PC AI(qwen2.5:14b)는 개발용 AI(gpt-4o-mini)보다 작아서 표를 읽고 옮겨 적을 때 실수가 많았다. 실수를 하나하나 열어 "
  "보니 대부분 <b>단위를 바꿔 적거나 칸을 헷갈린 것</b>이었다.")
box(["<b>단위 착오</b>: 데이터시트 '입력 전압 1.45 V' → AI가 적은 값 <b>1450</b>(mV로 바꿔 적음) → 코드가 '1450 V는 말이 안 된다'며 "
     "버리고 '모르겠다'로 답함",
     "<b>칸 착오</b>: 열 표에 '시험용 보드'와 '표준 보드' 두 줄이 있는데, 두 줄을 서로 바꿔 붙임 → 온도 계산이 틀어짐",
     "<b>고친 방법</b>: AI가 적은 숫자를 <b>데이터시트 원문과 대조</b>해서, 원문에 없고 1000으로 나눈 값은 있으면 되돌림. "
     "보드 이름은 표에 적힌 순서대로 짝지음"])
bars([("개발용 AI (참고)", 156, True), ("회사 PC AI, 고치기 전", 79, False), ("회사 PC AI, 고친 뒤", 152, False)], 178)
P("이때는 연습 문제 178개 기준. 회색은 비교용(외부 유료 AI).", note)

# ── 3. 시험지 늘리기 ─────────────────────────────────
P("3. 문제를 늘림 — 특히 '값이 없는' 문제", h1)
P("도구가 정말 문서를 읽는지 보려고 일부러 숫자를 바꾸거나 지운 가짜 데이터시트를 만들어 쓰고 있다. 이번에 새 부품 6개로 가짜 "
  "데이터시트를 더 만들고, '값을 지운' 문서도 늘렸다. 값이 없으면 도구는 '모르겠다'고 답해야 맞다.")
story.append(CondPageBreak(30 * mm))   # 작은 표가 쪽 사이로 갈라지지 않게
T([["", "전", "후"],
   ["전체 문제", "222", "<b>366</b>"],
   ["연습 문제 / 시험 문제", "178 / 44", "293 / 73"],
   ["값을 지운 문제", "24", "<b>50</b>"]],
  [0.5, 0.25, 0.25], center=(1, 2))
P("시험 문제(기말 시험)는 아직 한 번도 안 풀었다. 문제를 늘릴 때도 원래 있던 문제의 연습/시험 구분은 그대로 두었다. 개발하면서 "
  "본 문제가 시험지로 옮겨 가면 시험이 의미가 없어지기 때문이다.", note)

# ── 4. 채점 방식 ─────────────────────────────────────
story.append(CondPageBreak(70 * mm))
P("4. 채점 방식을 바꿈 — 틀려도 '어떻게' 틀렸는지", h1)
P("설계 검증 도구에서는 틀린 정도가 다 같지 않다. '모르겠다'는 귀찮을 뿐이지만, 나쁜 설계를 '써도 된다'고 하면 사고가 난다. "
  "그래서 답을 네 가지로 나눠 센다.")
T([["분류", "예", "괜찮은가"],
   ["맞음", "정답이 '경계'인데 '경계'", "좋음"],
   ["모르겠다", "정답이 '적합'인데 '판정 불가'", "쓸모는 줄지만 안전"],
   ["너무 깐깐", "정답이 '경계'인데 '부적합'", "괜찮은 설계를 막음. 안전한 쪽"],
   ["<b>위험</b>", "정답이 '부적합'인데 '적합', 또는 값이 없는데 판정함", "<b>나쁜 설계를 통과시킴</b>"]],
  [0.16, 0.5, 0.34], center=(0,))

# ── 5. 도구 없이 vs 도구 ─────────────────────────────
P("5. 도구 없이 AI 혼자 풀면? (같은 회사 PC AI)", h1)
stacked([("데이터시트 없이 (기억만)", [83, 4, 52, 154]), ("이 도구 (최종 후보)", [225, 57, 7, 4])], 293)
B(["데이터시트 없이 풀면 값이 없는 문제 40개 중 36개에서 숫자를 지어내 판정했다. 거의 '모르겠다'고 하지 않는다",
   "도구를 쓰면 위험한 답이 154개 → 4개로 준다. <b>이 프로젝트가 필요한 이유를 보여 주는 숫자</b>"])

# ── 6. 값이 없는 문제에서 생긴 일 ────────────────────
P("6. 값을 지운 문제에서 새로 생긴 위험과 고친 방법", h1)
P("값을 지운 문제를 늘렸더니 위험한 답이 14개 나왔다. 열어 보니 두 가지였다.")
box(["<b>빈칸 채우기</b>: 드롭아웃 표의 숫자를 지웠더니, AI가 빈 줄 옆의 다른 숫자(조건에 적힌 '500 mA'의 500)를 값으로 "
     "채워 넣었다 → <b>표 칸에 실제로 있는 숫자만 인정</b>",
     "<b>한계 값을 범위로 착각</b>: 입력 전압 범위를 지웠더니, '이 이상 넣으면 고장 나는 값'(절대 최대 정격 38 V)을 동작 범위로 "
     "썼다 → <b>고장 한계 표에만 있는 값은 동작 범위로 안 씀</b>"])
P("두 규칙을 넣자 위험한 답이 14 → 4개, 맞힌 수는 224 → 225개가 됐다.")

# ── 7. 숫자와 단위를 따로 ────────────────────────────
P("7. 받은 의견: '숫자와 단위를 따로 받아라' — 해 봤지만 안 씀", h1)
P("의견은 이랬다. 실수를 하나씩 고치지 말고, AI는 데이터시트에 적힌 숫자와 단위를 그대로 적기만 하고 단위 변환은 코드가 하게 "
  "하라. 맞는 방향이라 두 가지 방식으로 그대로 해 봤다.")
story.append(CondPageBreak(30 * mm))
T([["방식", "맞힌 수 / 293", "위험"],
   ["지금 방식 (실수를 원문과 대조해 고침)", "<b>225</b>", "<b>4</b>"],
   ["숫자 + 단위 따로 받기 ①", "206", "14"],
   ["숫자 + 단위 따로 받기 ② (조건 칸을 단순하게)", "213", "9"]],
  [0.6, 0.2, 0.2], center=(1, 2), extra=[("BACKGROUND", (0, 1), (-1, 1), NEW_BG)])
P("숫자를 옮겨 적는 정확도는 올랐다. 그런데 회사 PC AI가 '이 값은 출력 전압이 몇 V일 때의 값인지' 같은 <b>조건 칸을 자꾸 "
  "비워 뒀다</b>. 조건이 사라지면 코드는 가장 나쁜 값을 골라 너무 깐깐하게 판정한다. 그래서 지금 방식을 유지하고, 시도와 결과는 "
  "제안서에 기록하기로 했다.")

# ── 8. 다시 재 보기 ──────────────────────────────────
P("8. 같은 조건으로 4번 다시 재 봄", h1)
bars([("원래", 225, False), ("1회", 221, False), ("2회", 223, False), ("3회", 224, False)], 293)
B(["같은 질문에 같은 설정이어도 컴퓨터 계산이 매번 똑같지 않아 결과가 조금씩 다르다. 그래도 <b>221~225개(평균 76%)</b>로 거의 같다",
   "293문제 중 20문제만 회차마다 답이 바뀌었다. 모두 표가 복잡한 부품이다",
   "4번 모두 '나쁜 설계를 써도 된다'고 한 경우는 없다. 위험으로 센 것은 '값이 없는데 부적합이라고 한' 경우뿐이다",
   "한 번은 AI가 같은 말을 끝없이 반복해 실행이 멈췄다. 기다리는 시간을 늘려 해결했다"])

# ── 9. 남은 일 ───────────────────────────────────────
P("9. 남은 일", h1)
T([["순서", "할 일", "왜"],
   ["1", "AI 답 길이에 상한 두기(결정 필요)", "끝없이 반복하는 일을 막음. 대신 연습 문제를 한 번 더 재야 함"],
   ["2", "<b>시험 문제 73개를 딱 한 번 풀기</b>", "연습 문제에만 맞춰진 것은 아닌지 확인. 실행 전에 확인받음"],
   ["3", "회사 설계 기준서 초안과 그 문제 만들기", "데이터시트 말고 회사 규칙도 찾아 쓰게"],
   ["4", "제안서에 반영", "제출물은 제안서 PDF 하나"]],
  [0.08, 0.42, 0.5], center=(0,))

# ── 10. 용어 ─────────────────────────────────────────
story.append(CondPageBreak(60 * mm))
P("10. 용어 풀이", h1)
T([["용어", "뜻"],
   ["회사 PC AI (로컬 AI)", "인터넷에 연결하지 않고 회사 컴퓨터(그래픽카드 RTX 3060) 안에서 도는 AI. 지금은 qwen2.5:14b"],
   ["개발용 AI", "개발을 빨리 하려고 잠깐 쓰는 외부 유료 AI(gpt-4o-mini). 최종 제품에는 안 씀"],
   ["찾기(검색)", "질문과 관련 있는 데이터시트 쪽을 고르는 일. 이번에 이것까지 회사 PC(bge-m3)로 옮김"],
   ["가짜 데이터시트", "실제 데이터시트를 복사해 숫자만 바꾸거나 지운 것. AI가 외운 값으로 답하는지 가려냄"],
   ["연습 문제 / 시험 문제", "개발할 때 매번 푸는 문제(293개) / 마지막에 한 번만 푸는 문제(73개)"],
   ["드롭아웃 전압", "전원 칩이 제대로 동작하려면 입력이 출력보다 최소한 이만큼 높아야 하는 전압 차이"],
   ["절대 최대 정격", "이 값을 넘으면 칩이 고장 날 수 있는 한계. 평소 쓰는 범위(권장 동작 조건)와 다름"],
   ["판정 불가", "필요한 값을 못 찾아서 '모르겠다'고 답하는 것. 틀린 판정보다 안전함"]],
  [0.24, 0.76])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="쉽게 보는 진행 상황 2")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
