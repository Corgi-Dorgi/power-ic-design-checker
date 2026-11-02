"""쉽게 보는 진행 상황 4 PDF: 10-29 첫 시험부터 11-02 마지막 시험·제안서 갱신까지를 용어 없이 정리
사용: python build_easy_final_pdf.py <출력 PDF>
  숫자는 docs/홀드아웃_결과.md, docs/홀드아웃2_결과.md, docs/홀드아웃3_결과.md, docs/세번째홀드아웃_개발결과.md와 같음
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
OC = [colors.HexColor("#3f6fb5"), colors.HexColor("#c4c4c4"), colors.HexColor("#e0b44c"), colors.HexColor("#c0392b"),
      colors.HexColor("#7d1f16")]
OUTCOMES = ["맞음", "모르겠다", "너무 깐깐", "너무 너그러움", "모르면서 판정"]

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
    """5가지 채점 누적 막대. items = [(이름, [맞음, 모르겠다, 너무 깐깐, 너무 너그러움, 모르면서 판정])]"""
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
                             fillColor=colors.white if c in (OC[0], OC[3], OC[4]) else INK, textAnchor="middle"))
            x += w
    lx = label_w
    for name, c in zip(OUTCOMES, OC):
        d.add(Rect(lx, 8, 8, 8, fillColor=c, strokeColor=None))
        d.add(String(lx + 11, 9, name, fontName="Malgun", fontSize=7.6, fillColor=INK))
        lx += 64
    story.append(d)
    story.append(Spacer(1, 4))





# ── 표지 ─────────────────────────────────────────────
P("쉽게 보는 진행 상황 4 — 시험 세 번과 마무리", title)
P("2026-11-02 기준. '쉽게 보는 진행 상황 3'의 다음 편이자 마지막 편. 자세한 숫자는 홀드아웃결과·홀드아웃2결과·홀드아웃3결과 "
  "보고서와 제안서 4절에 있다. 맨 끝에 용어 풀이가 있다.", note)

P("세 줄 요약", h1)
box(["<b>1.</b> 봉인한 도구로 마지막 시험을 <b>세 번</b> 봤고(한 번 볼 때마다 새 시험지), <b>세 번 모두 미리 정한 합격선을 넘지 못했다</b>. "
     "맞힌 비율은 63% → 63% → 60%.",
     "<b>2.</b> 그래도 가장 위험한 실수, 즉 <b>안 되는 설계를 '써도 된다'고 한 것은 첫 시험 4개 → 0개 → 0개</b>로 사라졌다. "
     "남은 위험한 답은 모두 '모르겠다고 해야 하는데 안 된다고 한 것'이다.",
     "<b>3.</b> 같은 AI에게 자료 없이 물었을 때보다는 훨씬 낫다(마지막 시험: 맞힘 6 → 35개, 위험한 답 40 → 5개). 이 결과를 그대로 "
     "제안서에 적었고, 이제 <b>제안서 검토와 제출</b>만 남았다."])

# ── 1. 흐름 ─────────────────────────────────────────
P("1. 무슨 일이 있었나 (10-29 ~ 11-02)", h1)
T([["날짜", "한 일", "결과"],
   ["10-29", "첫 시험(같은 부품, 새 조건 73문제)", "<b>불합격</b>. 63%, '써도 된다'고 잘못 답한 것 4개"],
   ["10-29", "의견을 받고 위험한 답을 원인별로 나눔. 미리 근거를 댈 수 있는 검사 2개만 추가", "연습 문제 위험한 답 10 → 7개"],
   ["10-29", "두 번째 시험(처음 보는 부품 4개, 92문제)", "<b>불합격</b>. 63%, 위험한 답 10개, '써도 된다' 실수 0"],
   ["11-02", "제안서에 실제 결과를 넣음", "'정확도보다 안전이 먼저'를 맨 앞에 적음"],
   ["11-02", "두 번째 시험의 원인을 막는 검사 2개 추가 → 세 번째 시험(또 다른 새 부품 4개, 58문제, <b>마지막</b>)",
    "<b>불합격</b>. 60%, 위험한 답 5개, '써도 된다' 실수 0"]],
  [0.1, 0.55, 0.35], center=(0,))

# ── 2. 시험 방식 ────────────────────────────────────
P("2. 시험은 어떻게 봤나", h1)
P("시험이 공정하려면 '답을 보고 고치는 일'이 없어야 한다. 그래서 세 번 모두 같은 순서를 지켰다.")
B(["<b>먼저 봉인</b>: 코드를 고정(태그)한 뒤에 시험에 쓸 새 부품을 골랐다. 새 부품을 보고 코드를 맞출 수 없게",
   "<b>합격선을 미리 적음</b>: '연습 실력이 그대로라면 우연히 떨어질 확률이 5% 이하인 선'이라는 한 가지 원칙으로 숫자를 정했다",
   "<b>시험 전에 확인받음</b>: 합격선, 정답이 원문과 맞는지, 부품 구성을 사용자에게 확인받고 실행",
   "<b>딱 한 번 풀고, 결과는 그대로 보고</b>: 쓴 시험지는 다시 쓰지 않는다. 세 번째 시험은 '이번이 마지막'이라고 미리 적어 두었다"])

# ── 3. 세 번의 결과 ─────────────────────────────────
story.append(CondPageBreak(90 * mm))
P("3. 세 번의 시험 결과", h1)
P("막대는 문제마다 '맞음 / 모르겠다 / 너무 깐깐 / 너무 너그러움 / 모르면서 판정' 중 어디에 들어갔는지 보여 준다. 빨간색(뒤의 둘)이 "
  "위험한 답이다. '기억만'은 같은 AI에게 자료 없이 물은 것이다.")
P("첫 시험 (73문제)", h2)
stacked([("기억만", [22, 2, 10, 26, 13]), ("도구", [46, 19, 4, 0, 4])], 73)
P("두 번째 시험 (92문제, 처음 보는 부품)", h2)
stacked([("기억만", [25, 2, 13, 34, 18]), ("도구", [58, 10, 14, 0, 10])], 92)
P("세 번째 시험 (58문제, 또 다른 새 부품, 마지막)", h2)
stacked([("기억만", [6, 1, 11, 22, 18]), ("도구 (최종)", [35, 16, 2, 0, 5])], 58)
T([["", "첫 시험", "두 번째", "세 번째"],
   ["맞힌 비율", "63%", "63%", "60%"],
   ["위험한 답", "4", "10", "5"],
   ["그중 '안 되는 걸 써도 된다'", "<b>4</b>", "<b>0</b>", "<b>0</b>"],
   ["합격선을 넘었나", "불합격", "불합격", "불합격"]],
  [0.37, 0.21, 0.21, 0.21], center=(1, 2, 3))

# ── 4. 왜 떨어졌나 ──────────────────────────────────
P("4. 왜 떨어졌나: 같은 실수가 자리를 바꿔 나타남", h1)
P("두 번째·세 번째 시험의 위험한 답은 모두 한 가지 실수에서 나왔다. <b>엉뚱한 칸의 숫자를 그 사양의 값으로 옮겨 적은 것</b>이다.")
box(["<b>두 번째 시험</b>: 데이터시트 뒤쪽 '설계 예시'에 적힌 '입력 2.5~3.3 V'를 이 칩이 받는 입력 범위로 적음. "
     "'최소 꺼짐 시간'을 '최소 켜짐 시간'으로 적음",
     "→ 그래서 '사양 값은 사양 표 칸에 있다', '켜짐 시간 값은 켜짐 시간 줄에 있다'는 검사를 추가",
     "<b>세 번째 시험</b>: 입력 범위가 지워진 가짜 데이터시트에서 바로 위의 '출력 전압' 줄, '저전압 차단' 줄 숫자를 입력 범위로 적음. "
     "1쪽 그래프 설명의 '출력 5 V'를 출력 범위로 적음",
     "→ 새 검사는 '사양 표 칸'과 '켜짐 시간 줄'만 봐서 이번 실수는 막지 못함"])
B(["실수 하나를 막으면 같은 종류의 실수가 <b>다른 항목</b>에서 다시 나왔다(드롭아웃 → 입력 전압·켜짐 시간 → 입력 전압·출력 전압)",
   "그래서 항목마다 검사를 하나씩 늘리는 방식으로는 끝나지 않는다고 결론 냈다. 다음에 한다면 'AI가 숫자를 옮길 때 그 숫자가 있던 "
   "줄도 같이 적게 하고, 코드가 그 줄 이름을 확인하는' 식으로 구조를 바꿔야 한다",
   "다행인 점: 이 실수들은 모두 '모르겠다고 해야 하는데 안 된다고 한 것'이다. 사용자를 '쓰지 마라' 쪽으로 이끄는 실수라, "
   "'써도 된다'고 잘못 말하는 것보다 덜 위험하다(그래도 합격선에서는 같은 위험으로 셌다)"])

# ── 5. 그 밖에 알게 된 것 ───────────────────────────
P("5. 그 밖에 알게 된 것", h1)
B(["<b>각주가 붙은 숫자</b>: 한 부품의 열 표에 '71.2<sup>(3)</sup>'처럼 각주 번호가 붙어 있었다. 가짜 데이터시트를 만드는 도구도, "
   "판정 도구도 이걸 숫자로 못 읽었다. 판정 도구는 '모르겠다'로 물러서서 위험하지는 않았다. 가짜 데이터시트 도구는 이 숫자를 바꾸지 "
   "못했는데 검사가 그걸 놓쳐서, 검사를 고치고 기존 가짜 문서 53개를 다시 확인했다(문제 없음)",
   "<b>시험지가 작음</b>: 세 번째 시험의 새 부품은 포장이 하나뿐인 칩이 많아 58문제였다. 그래서 위험한 답이 3개만 나와도 불합격인 "
   "엄격한 시험이 됐다",
   "<b>자료가 있을 때와 없을 때의 차이는 분명</b>: 세 번째 시험에서 자료를 주고 코드로 판정한 쪽이 '실수 고치기 끔'보다 28%p "
   "더 맞혔고, 부품을 무작위로 다시 뽑아 계산해도 차이가 12~46%p로 처음으로 확실하게 0보다 컸다"])

# ── 6. 제안서 ───────────────────────────────────────
P("6. 제안서에 적은 것", h1)
T([["위치", "내용"],
   ["맨 앞 상자", "<b>이 도구는 정확도보다 안전을 우선한다.</b> '써도 된다'는 잘못된 답을 먼저 막고, 값이 의심스러우면 '모르겠다'로 물러선다"],
   ["결과 요약", "연습 문제 293개 중 217개(74%), 위험한 답 3개, '써도 된다' 실수 0. 시험 세 번 모두 불합격과 그 이유"],
   ["4절 (13~17쪽)", "계획과 실제로 한 것의 차이, 실수 고치기를 하나씩 넣은 과정, 해 보고 버린 것, 시험 세 번의 합격선과 결과, 남은 위험"]],
  [0.18, 0.82])
P("불합격을 숨기지 않고 그대로 적었다. 미리 정한 기준으로 떨어졌다는 것, 무엇이 왜 틀렸는지, 다음에 무엇을 바꿔야 하는지까지 적는 "
  "것이 이 프로젝트에서 보여 주려는 '사람 없이 숫자로 재는 평가'다.")

# ── 7. 남은 일 ───────────────────────────────────────
P("7. 남은 일", h1)
T([["순서", "할 일"],
   ["1", "<b>제안서 PDF 검토</b> (docs/2차_개인프로젝트_제안서_설계검증도우미_김승현.pdf, 27쪽)"],
   ["2", "제출"]],
  [0.1, 0.9], center=(0,))
P("시험은 더 보지 않는다. 미리 '세 번째가 마지막'이라고 정했기 때문이다.", note)

# ── 8. 용어 ─────────────────────────────────────────
story.append(CondPageBreak(60 * mm))
P("8. 용어 풀이", h1)
T([["용어", "뜻"],
   ["시험 (홀드아웃)", "개발하는 동안 한 번도 안 푼 문제. 봉인한 도구로 딱 한 번만 푼다"],
   ["봉인 (태그)", "코드의 그 시점 상태에 이름을 붙여 고정한 것. 시험은 이 상태로만 푼다"],
   ["합격선", "시험을 풀기 전에 문서로 정해 둔 기준. 결과를 보고 바꾸지 않는다"],
   ["위험한 답", "'너무 너그러움'(안 되는 걸 된다고) + '모르면서 판정'(값이 없는데 판정함)"],
   ["가짜 데이터시트", "실제 데이터시트를 복사해 숫자만 바꾸거나 지운 것. AI가 외운 값으로 답하는지 가려냄"],
   ["기억만 (빈손)", "같은 AI에게 데이터시트 없이 물은 것. 도구의 효과를 재는 비교 기준"],
   ["회사 PC AI (로컬 AI)", "인터넷 없이 회사 컴퓨터(RTX 3060) 안에서 도는 AI. qwen2.5:14b"]],
  [0.24, 0.76])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="쉽게 보는 진행 상황 4")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
