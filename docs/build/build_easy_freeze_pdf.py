"""쉽게 보는 진행 상황 3 PDF: 홀드아웃준비_보고서(2026-10-28)를 용어 없이 정리
사용: python build_easy_freeze_pdf.py <출력 PDF>
  숫자는 홀드아웃준비_보고서와 같음(out/virtual_run의 결과 CSV, docs/홀드아웃_사전등록.md)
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
P("쉽게 보는 진행 상황 3 — 회사 기준까지 넣고 시험 전 봉인", title)
P("2026-10-28 기준. '쉽게 보는 진행 상황 2'의 다음 편. 자세한 숫자와 근거는 '홀드아웃준비_보고서'에 있다. "
  "맨 끝에 용어 풀이가 있다.", note)

P("세 줄 요약", h1)
box(["<b>1.</b> 데이터시트뿐 아니라 <b>회사 설계 기준서</b>(가상 회사)도 찾아 읽게 했다. 회사 기준 연습 문제 32개 중 "
     "<b>25개</b>를 맞혔고, 위험하게 틀린 것은 <b>0개</b>다. 같은 AI가 기준서 없이 풀면 32개 모두 '써도 된다'고 답해 8개만 맞는다.",
     "<b>2.</b> AI 답 길이에 상한을 두고 연습 문제 293개를 다시 쟀다. <b>222개(76%)</b>를 맞혔다. 실수 고치기를 끈 상태(134개)보다 "
     "30%p 높다.",
     "<b>3.</b> 시험 문제를 풀기 전에 코드 전체를 <b>봉인</b>했고, '몇 점 이상이면 합격'인지를 <b>미리 적어 두었다</b>. 시험은 아직 안 풀었다."])

# ── 1. 받은 의견 ─────────────────────────────────────
P("1. 받은 의견 6가지와 한 일", h1)
T([["#", "받은 의견 (쉽게)", "한 일"],
   ["1", "시험 보기 전에 할 일을 다 끝내고 봉인하라. 시험 뒤에 코드를 고치면 시험이 무의미해진다", "회사 기준까지 끝내고 봉인(2·6절)"],
   ["2", "AI가 같은 말을 끝없이 반복하는 것도 결함이다. 답 길이에 상한을 둬라", "상한을 두고 다시 잼(4절)"],
   ["3", "가짜 데이터시트에 진짜 숫자가 남아 있는 곳을 고치고, 그런 곳이 있는지 검사하라", "고침, 검사 추가(5절)"],
   ["4", "시험은 '실수 고치기 끈 것'과 '켠 것' 두 가지로 한 번씩. 합격선은 미리 적어라", "합격선 문서(6절)"],
   ["5", "위험한 답을 더 잘게 나누고, '모르겠다'고 할 때 무엇이 없는지 맞게 짚는지도 봐라", "채점을 5가지로(3절)"],
   ["6", "비슷한 실수 고치기 세 개는 하나로 합쳐라", "하나로 합침(결과 같음)"]],
  [0.06, 0.64, 0.3], center=(0,))

# ── 2. 회사 기준 ─────────────────────────────────────
P("2. 회사 설계 기준서와 그 문제", h1)
P("실제 회사에서는 데이터시트 한계 그대로가 아니라 <b>여유를 두고</b> 쓴다. 예를 들어 '출력 전류는 데이터시트 한계의 80%까지만'. "
  "그래서 데이터시트로는 통과인데 회사 기준으로는 불합격인 경우가 생긴다. 진짜 회사 문서는 쓸 수 없어 가상 회사 '한빛전자'의 "
  "기준서(6쪽)를 만들었다.")
box(["<b>예</b>: 차량용 제품이면 출력 전류는 데이터시트 한계의 <b>70%</b>까지. 한계가 1 A인 칩에 0.8 A를 쓰면 데이터시트로는 "
     "통과지만 회사 기준으로는 <b>불합격</b>",
     "제품 종류(차량·산업용·가전)마다 규칙이 조금씩 다르고, 의료용은 이 기준서를 쓰지 않음(→ '판정 불가'가 정답)",
     "<b>함정도 넣음</b>: 예전 판 규칙 표(지금은 쓰면 안 됨), 바뀌기 전 숫자가 적힌 개정 기록, 다른 부품(커패시터 등) 규칙"])
P("AI는 기준서에서 규칙만 옮겨 적고, 어떤 규칙을 쓸지 고르고 계산하는 것은 코드가 한다. 문제는 42개(연습 32 / 시험 10)이고, 그중 "
  "24개가 '데이터시트로는 통과, 회사 기준으로는 불합격'인 문제다.")
T([["", "맞힌 수 / 32", "위험하게 틀림"],
   ["기준서 없이 (AI 기억만)", "8", "24 (모두 '써도 된다')"],
   ["도구, 실수 고치기 끔", "11", "0"],
   ["<b>도구 (최종)</b>", "<b>25</b>", "<b>0</b>"]],
  [0.5, 0.25, 0.25], center=(1, 2), extra=[("BACKGROUND", (0, 3), (-1, 3), NEW_BG)])
B(["도구는 규칙을 모두 맞게 골랐고 예전 판 규칙을 한 번도 쓰지 않았다. 틀린 7개는 모두 데이터시트 값을 못 찾아 '모르겠다'고 한 것",
   "처음엔 AI에게 '차량용 제품'이라고 알려 줬더니 차량용 규칙만 옮기고 공통 규칙을 빠뜨렸다. 제품 종류를 알려 주지 않고 규칙을 "
   "전부 옮기게 바꿔 해결",
   "아쉬운 점: 예전 판 규칙이 있는 쪽은 찾기 단계에서 한 번도 걸리지 않아서, '예전 규칙에 안 속는다'는 것까지는 아직 증명이 안 됨"])

# ── 3. 채점 ──────────────────────────────────────────
story.append(CondPageBreak(70 * mm))
P("3. 채점을 5가지로 나눔", h1)
P("지난번엔 '위험'을 한 덩어리로 셌다. 위험한 이유가 두 가지라서 나눴다.")
T([["분류", "예", "괜찮은가"],
   ["맞음", "정답이 '경계'인데 '경계'", "좋음"],
   ["모르겠다", "정답이 '적합'인데 '판정 불가'", "쓸모는 줄지만 안전"],
   ["너무 깐깐", "정답이 '경계'인데 '부적합'", "괜찮은 설계를 막음. 안전한 쪽"],
   ["<b>너무 너그러움</b>", "정답이 '부적합'인데 '적합'", "<b>나쁜 설계를 통과시킴</b>"],
   ["<b>모르면서 판정</b>", "값이 없어서 '판정 불가'가 정답인데 '부적합'", "<b>근거 없이 판정</b>"]],
  [0.18, 0.48, 0.34], center=(0,))
P("그리고 '모르겠다'고 답할 때 <b>무엇이 없어서 모르는지</b>(예: 드롭아웃 값이 없음)를 맞게 짚었는지도 센다. 값을 일부러 지운 "
  "문제는 지운 값이 정답이라 자동으로 채점된다. 최종 도구는 42개 중 36개를 맞게 짚었다.")

# ── 4. 다시 잼 ───────────────────────────────────────
P("4. 답 길이 상한을 두고 연습 문제 293개를 다시 잼", h1)
P("지난번에 AI가 같은 줄을 끝없이 반복해(약 85,000 토큰) 실행이 멈춘 일이 있었다. 정상 답은 가장 길어도 3,022 토큰이라 상한을 "
  "3,072로 두었다. 상한에 걸리면 그 답은 버리고 '모르겠다'로 처리한다(안전한 쪽). 이번에 3번 걸렸고 모두 같은 반복이었다.")
stacked([("데이터시트 없이 (기억만)", [83, 4, 52, 112, 42]), ("도구, 실수 고치기 끔", [134, 137, 5, 7, 10]),
         ("도구 (최종)", [222, 54, 7, 5, 5])], 293)
B(["실수 고치기를 켜면 134 → <b>222개</b>. 부품을 무작위로 다시 뽑아 계산해도 차이가 13~44%p 사이로, 우연이 아니다",
   "최종 도구의 위험한 답은 10개(너무 너그러움 5 + 모르면서 판정 5)",
   "<b>새로 보인 것</b>: 정답이 '경계'(한계에 가까움)인데 '적합'이라고 한 것이 4개 나왔다. 지난번 4번 측정에서는 0이었다. "
   "상한을 넣으면서 AI가 표를 처음부터 다시 읽었고, 이번엔 몇 개 숫자를 다르게 읽었다. 정답이 '부적합'이나 '판정 불가'인 "
   "문제를 '적합'이라고 한 것은 여전히 0"])

# ── 5. 가짜 데이터시트 ──────────────────────────────
P("5. 가짜 데이터시트에 남아 있던 진짜 숫자", h1)
P("가짜 데이터시트는 진짜를 복사해 숫자만 바꾼 것이다. 그런데 한 부품(TPS7A20 계열)의 <b>1쪽 특징 목록</b>에 진짜 숫자 "
  "'145 mV'가 그대로 남아 있었다. 1쪽이 두 단으로 나뉘어 있어서, 숫자와 '드롭아웃'이라는 단어가 멀리 떨어져 보여 놓친 것이다.")
B(["같은 단 안에서 단어를 찾게 고쳤고, '1쪽에 진짜 숫자가 남았는지'를 매번 검사하게 했다",
   "다시 만들어 보니 바뀐 곳은 그 부품 계열 4개 문서의 1쪽 한 곳뿐이었고, 정답과 문제는 그대로였다",
   "<b>바로잡을 점</b>: 지난 보고서에 '1쪽에 95 mV가 남았다'고 적었는데 틀렸다. 95는 7쪽 다른 표(잡음 제거 성능 '95 dB')의 "
   "숫자를 AI가 잘못 읽은 것이었다"])

# ── 6. 봉인과 합격선 ─────────────────────────────────
story.append(CondPageBreak(80 * mm))
P("6. 시험 전 봉인과 합격선", h1)
P("시험 문제(73개 + 회사 기준 10개)는 개발하면서 한 번도 안 풀었다. 시험 뒤에 코드를 고치면 '시험 답을 보고 고친 것'이 되므로, "
  "코드 전체에 <b>봉인 표시(태그 holdout-freeze-v1)</b>를 붙였다. 시험은 이 봉인된 코드로 한 번만 푼다. 합격선은 미리 문서로 "
  "적었다.")
T([["항목", "연습 문제 결과", "시험 합격선"],
   ["맞힌 비율", "76% (222/293)", "<b>71% 이상</b> (73개 중 52개 이상)"],
   ["정답이 부적합·판정 불가인데 '적합'", "0", "<b>0</b>"],
   ["정답이 경계인데 '적합'", "4", "<b>2개 이하</b>"],
   ["위험한 답", "3.4% (10개)", "<b>5개 이하</b>"],
   ["실수 고치기 효과", "+30%p", "<b>시험에서도 분명히 있어야 함</b>"],
   ["회사 기준 문제", "25/32, 위험 0", "<b>10개 중 7개 이상, 위험 0</b>"]],
  [0.4, 0.26, 0.34], center=(1,))
B(["합격하지 못해도 고치지 않고 그대로 보고한다",
   "아쉬운 점: 시험 문제는 처음 보는 <b>문제</b>지만 처음 보는 <b>부품</b>은 아니다(같은 부품을 다른 조건으로 물음)",
   "AI 계산이 매번 똑같지 않아 한 번만 풀면 2~3개쯤 오르내릴 수 있다"])

# ── 7. 남은 일 ───────────────────────────────────────
P("7. 남은 일", h1)
T([["순서", "할 일", "왜"],
   ["1", "합격선 검토", "시험 전에 기준을 확정"],
   ["2", "<b>시험 문제를 딱 한 번 풀기</b>", "연습 문제에만 맞춰진 것은 아닌지 확인. 실행 전에 확인받음"],
   ["3", "제안서에 반영", "제출물은 제안서 PDF 하나"]],
  [0.08, 0.42, 0.5], center=(0,))

# ── 8. 용어 ─────────────────────────────────────────
story.append(CondPageBreak(60 * mm))
P("8. 용어 풀이", h1)
T([["용어", "뜻"],
   ["회사 PC AI (로컬 AI)", "인터넷에 연결하지 않고 회사 컴퓨터(그래픽카드 RTX 3060) 안에서 도는 AI. 지금은 qwen2.5:14b"],
   ["회사 설계 기준서", "데이터시트 한계보다 여유를 두게 하는 회사 규칙 문서. 이번엔 가상 회사 '한빛전자' 것을 만듦"],
   ["실수 고치기", "AI가 옮겨 적은 숫자를 데이터시트 원문과 대조해 단위·칸 착오를 바로잡는 코드 단계들"],
   ["가짜 데이터시트", "실제 데이터시트를 복사해 숫자만 바꾸거나 지운 것. AI가 외운 값으로 답하는지 가려냄"],
   ["연습 문제 / 시험 문제", "개발할 때 매번 푸는 문제(293 + 32개) / 마지막에 한 번만 푸는 문제(73 + 10개)"],
   ["봉인 (태그)", "코드의 그 시점 상태에 이름을 붙여 고정한 것. 시험은 이 상태로만 푼다"],
   ["토큰", "AI가 글을 읽고 쓰는 단위. 한국어 한두 글자, 영어 반 단어쯤"],
   ["판정 불가", "필요한 값을 못 찾았거나 기준이 적용되지 않아 '모르겠다'고 답하는 것. 틀린 판정보다 안전함"]],
  [0.24, 0.76])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="쉽게 보는 진행 상황 3")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
