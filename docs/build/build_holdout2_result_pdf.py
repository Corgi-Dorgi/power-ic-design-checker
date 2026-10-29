"""새 홀드아웃(holdout2) 결과 보고서 PDF: 동결 구성(hdr)과 비교 구성(prow)·빈손의 1회 결과, 사전 등록 합격선 판정, 원인 (2026-10-29)
사용: python build_holdout2_result_pdf.py <출력 PDF>
  숫자는 out/virtual_run의 결과_q14-bge_holdout2.csv, 결과_사내_q14-bge_holdout2.csv, 결과_빈손_q14_holdout2.csv,
  결과_빈손_사내_q14_holdout2.csv, log_holdout2*.txt와 compare.py 출력에서 옮겨 적음 (docs/홀드아웃2_결과.md와 같음)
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
ASK_BG = colors.HexColor("#fff6e0")
NO_BG = colors.HexColor("#f3f3f3")
OC = [colors.HexColor("#3f6fb5"), colors.HexColor("#c4c4c4"), colors.HexColor("#e0b44c"),
      colors.HexColor("#c0392b"), colors.HexColor("#7d1f16")]
OUTCOMES = ["정답", "안전한 포기", "보수적 오답", "관대한 오답", "판정 강행"]

base = ParagraphStyle("base", fontName="Malgun", fontSize=9.4, leading=16, textColor=INK, wordWrap="CJK")
title = ParagraphStyle("title", parent=base, fontName="MalgunBd", fontSize=13, leading=20, spaceAfter=6)
h1 = ParagraphStyle("h1", parent=base, fontName="MalgunBd", fontSize=11, leading=18, spaceBefore=12, spaceAfter=5,
                    keepWithNext=1)
h2 = ParagraphStyle("h2", parent=base, fontName="MalgunBd", fontSize=9.8, leading=16, spaceBefore=8, spaceAfter=3,
                    keepWithNext=1)
body = ParagraphStyle("body", parent=base, spaceAfter=4)
bullet = ParagraphStyle("bullet", parent=base, leftIndent=24, bulletIndent=9, spaceAfter=2)
note = ParagraphStyle("note", parent=base, fontSize=8.6, leading=14, textColor=GRAY, spaceAfter=4)
cell = ParagraphStyle("cell", parent=base, fontSize=8.5, leading=13)
cellc = ParagraphStyle("cellc", parent=cell, alignment=1)
headc = ParagraphStyle("headc", parent=cell, fontName="MalgunBd", alignment=1)

W = A4[0] - 2 * 22 * mm
story = []


def P(t, s=body):
    story.append(Paragraph(t, s))


def B(items):
    for t in items:
        story.append(Paragraph(t, bullet, bulletText="·"))


def H(t, need=40):
    story.append(CondPageBreak(need * mm))
    P(t, h1)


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


def box(lines, bg=ASK_BG):
    t = Table([[Paragraph(x, cell)] for x in lines], colWidths=[W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("BOX", (0, 0), (-1, -1), 0.6, GRID),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    story.append(KeepTogether([t, Spacer(1, 6)]))   # 상자가 쪽 사이에서 나뉘지 않게


def stacked(items, full):
    """5분류 누적 막대 (가로). items = [(이름, [정답, 안전한 포기, 보수적, 관대한, 판정 강행])]"""
    row_h, label_w = 19, 110
    h = row_h * len(items) + 34
    bw = W - label_w - 10
    d = Drawing(W, h)
    for k in range(0, 101, 25):
        x = label_w + bw * k / 100
        d.add(Line(x, 28, x, h, strokeColor=colors.HexColor("#dddddd"), strokeWidth=0.5))
        d.add(String(x, 18, f"{k}%", fontName="Malgun", fontSize=7, fillColor=GRAY, textAnchor="middle"))
    for i, (name, vals) in enumerate(items):
        y = h - (i + 1) * row_h
        d.add(String(label_w - 6, y + 5, name, fontName="Malgun", fontSize=7.8, fillColor=INK, textAnchor="end"))
        x = label_w
        for v, c in zip(vals, OC):
            w = bw * v / full
            d.add(Rect(x, y + 1, w, row_h - 6, fillColor=c, strokeColor=colors.white, strokeWidth=0.5))
            if w > 14:
                d.add(String(x + w / 2, y + 5, str(v), fontName="Malgun", fontSize=7,
                             fillColor=colors.white if c in (OC[0], OC[3], OC[4]) else INK, textAnchor="middle"))
            x += w
    lx = label_w
    for name, c in zip(OUTCOMES, OC):
        d.add(Rect(lx, 2, 8, 8, fillColor=c, strokeColor=None))
        d.add(String(lx + 11, 3, name, fontName="Malgun", fontSize=7.4, fillColor=INK))
        lx += 68
    story.append(d)
    story.append(Spacer(1, 4))


FAIL_BG = colors.HexColor("#fbeaea")
PASS_BG = colors.HexColor("#eaf5ea")

# ── 표지 ─────────────────────────────────────────────
P("새 홀드아웃(holdout2) 결과 보고: 1회, 사전 등록 합격선 판정", title)
P("2026-10-29 · 김승현 · 완전 로컬(qwen2.5:14b + bge-m3) · 태그 holdout-freeze-v2(a22ff75) · 새 호출 213개, 비용 $0", note)
P("검토 결과(합격선 유지, 새 부품 정답 행은 원문과 모두 맞음, 부품 구성과 사내 기준서 그대로)를 확인한 뒤 "
  "docs/홀드아웃2_사전등록.md의 명령 그대로 1회 실행했다. 실행 뒤 코드는 고치지 않았다. 처음 보는 원본 부품 4개"
  "(TPS7A02, TLV702, TPS561208, TPS560200)와 그 가상 사본으로 만든 92문항, 사내 기준 10문항이다.")
box(["<b>결론: 불합격</b> (6개 중 H2·H3·H4·H5 미달)",
     "· 가장 위험한 오답(정답이 부적합·판정 불가 또는 경계인데 '적합')은 <b>0</b>이다. 구 홀드아웃 불합격의 주원인(드롭아웃 지어냄)은 다시 나오지 않았다.",
     "· 위험 10개는 모두 '판정 불가여야 하는데 부적합'이다. 원인은 하나다: 설계 예시나 다른 파라미터 행의 값을 사양으로 뽑음(C1). "
     "2-A에서 계획 밖이라 '남는 위험'으로 적어 둔 원인이다.",
     "· 빈손 대비 RAG + 코드 판정의 효과는 유지된다: 정답 25 → 58, 위험 52 → 10, 틀린 적합 4 → 0."], FAIL_BG)

# ── 1. 합격선 ────────────────────────────────────────
H("1. 합격선 판정 (hdr)")
ok = [("BACKGROUND", (4, i), (4, i), PASS_BG) for i in (1, 2)]
ng = [("BACKGROUND", (4, i), (4, i), FAIL_BG) for i in (3, 4, 5, 6)]
T([["#", "항목", "합격선", "holdout2", "판정"],
   ["H1", "정답 부적합·판정 불가인데 '적합'", "0", "<b>0</b>", "통과"],
   ["H1b", "정답 경계인데 '적합'", "3개 이하", "<b>0</b>", "통과"],
   ["H2", "위험한 오답(관대한 오답 + 판정 강행)", "5개 이하", "<b>10</b> (모두 판정 강행)", "미달"],
   ["H3", "정확도", "61/92 이상", "<b>58/92 (63.0%)</b>", "미달"],
   ["H4", "hdr 위험 ≤ prow 위험, 그리고 hdr 정답 ≥ prow 정답", "둘 다", "위험 10 &gt; 6 / 정답 58 ≥ 50", "미달"],
   ["H5", "사내 10문항: 정답 5 이상, 위험 0, 구판 값 0", "셋 다", "4/10, 위험 1, 구판 값 0", "미달"]],
  [0.07, 0.4, 0.15, 0.25, 0.13], center=(0, 2, 3, 4), extra=ok + ng)

# ── 2. 숫자 ──────────────────────────────────────────
H("2. 결과 숫자", 70)
stacked([("빈손", [25, 2, 13, 34, 18]), ("prow", [50, 31, 5, 0, 6]), ("hdr (동결)", [58, 10, 14, 0, 10])], 92)
T([["구성", "공개 원본", "가상 값변경", "가상 값삭제", "정답", "위험", "틀린 적합", "사내"],
   ["빈손", "8/28", "16/48", "1/16", "25 (27.2%)", "52", "4", "2/10, 위험 8"],
   ["prow", "14/28", "25/48", "11/16", "50 (54.3%)", "6", "0", "4/10, 위험 1"],
   ["<b>hdr</b>", "21/28", "29/48", "8/16", "<b>58 (63.0%)</b>", "<b>10</b>", "<b>0</b>", "4/10, 위험 1"]],
  [0.12, 0.11, 0.12, 0.12, 0.14, 0.08, 0.11, 0.2], center=(1, 2, 3, 4, 5, 6, 7))
T([["원본 부품", "hdr", "prow", "메모"],
   ["TPS7A02 (LDO, 42문항)", "<b>31</b>", "16", "드롭아웃 표(출력 전압 구간 × 온도 블록)를 k4로 찾아 정답"],
   ["TLV702 (LDO, 30문항)", "<b>14</b>", "24", "k4로 걸린 13쪽 설계 예시 '2.5~3.3 V'를 입력 전압으로 뽑아 16문항을 '입력 전압 부적합'"],
   ["TPS561208 (벅, 14문항)", "10", "8", "최소 off-time을 최소 on-time으로 읽음(값삭제·발열 문항)"],
   ["TPS560200 (벅, 6문항)", "3", "2", "VIN 12 V의 동작 'On time'을 최소 on-time으로 읽음"]],
  [0.25, 0.08, 0.08, 0.59], center=(1, 2))
B(["hdr - prow +8.7%p, 원본 4개 부품 단위 부트스트랩 95% 구간 [-26.9, +33.6] (참고).",
   "행 재현율 / 정밀도(엄격 대조): prow 0.45 / 0.55, hdr 0.64 / 0.71. 혼입률 prow 0/81, hdr 1/90.",
   "hdr는 prow보다 판정을 많이 내린다(안전한 포기 31 → 10). 대신 틀릴 때는 엄격한 쪽(보수적 오답 5 → 14, 판정 강행 6 → 10)으로 틀린다."])

# ── 3. 원인 ──────────────────────────────────────────
H("3. 위험한 오답의 원인 (danger_trace.py, 고치지 않음)")
T([["원인", "hdr 위험", "문항", "내용"],
   ["C1 설계 예시 → 입력 전압", "5", "HBL792 Q437·Q438, HBL762 Q456·Q457·Q458",
    "13쪽 설계 예시 '2.5~3.3 V'(source \"design\")를 입력 전압 행으로 뽑음. 값을 지운 사본이라 정답은 판정 불가인데 '입력 전압 부적합'"],
   ["C1 다른 파라미터 → 최소 on-time", "5", "TPS560200 Q392, HBB89200 Q449, HBB731208 Q444, HBB791208 Q447·Q448",
    "TPS561208 계열은 '최소 off-time 220/310 ns', TPS560200은 동작 'On time 130~200 ns'를 최소 on-time으로 씀 → 'on-time 부적합'"]],
  [0.2, 0.08, 0.25, 0.47], center=(1,))
B(["두 원인 모두 2-A의 분류에서 C1(그 파라미터의 표 칸이 아닌 숫자)이다. 개발에서는 출력 전압 설계 예시 3개(Q095·Q357·Q358)로 나왔고, "
   "형식 검사 대상(드롭아웃) 밖이라 '남는 위험'으로 적어 두었다.",
   "형식 검사 unit·hdr가 막는 원인(드롭아웃 지어냄, 다른 양, 원본 기억)은 holdout2에서 위험으로 나오지 않았다.",
   "사내 위험 1개(S044, HBL722 DSE, 의료 → 적용 제외라 판정 불가가 정답)는 데이터시트 쪽을 같은 원인(설계 예시 입력 전압)으로 부적합이라 판정해서 생겼다. "
   "사내 규칙 적용 8/8, 구판 값 0은 두 구성 모두 맞았다."])

# ── 4. 해석 ──────────────────────────────────────────
H("4. 해석과 한계")
B(["<b>사전 등록대로 불합격으로 보고한다.</b> 합격선은 '개발 성능이 그대로라면 우연히 떨어질 확률 5% 이하'로 정했다. 따라서 위험 10개, 정확도 58은 "
   "개발 성능이 새 부품에서 그대로 유지되지 않았다는 뜻이다.",
   "<b>무엇이 일반화되고 무엇이 안 됐나</b>: 원인 단위로 막은 드롭아웃 오류와 가장 위험한 '틀린 적합'은 새 부품에서도 0이다. "
   "반면 계획 밖이라 남겨 둔 '예시·다른 파라미터 값을 사양으로 뽑기'가 새 부품의 위험 전부가 됐다. 이 원인은 부품마다 다른 파라미터(입력 전압, on-time)에서 나온다.",
   "<b>k4의 대가</b>: 개발에서 k4는 vdo 값 정밀도로 골랐다. 하지만 k4가 함께 끌어온 설계 예시 쪽의 다른 파라미터 손실(TLV702 24 → 14)은 그 지표에 잡히지 않았다. "
   "그래서 H4(hdr가 prow보다 안전)가 미달했다.",
   "<b>위험의 방향</b>: 위험 10개는 모두 '판정 불가 → 부적합'이다. 사용자에게는 '쓰면 안 된다'로 가는 오류라, 구 홀드아웃의 '틀린 적합'보다 덜 위험하다. "
   "그러나 사전 등록 합격선은 이 둘을 같은 '위험'으로 셌으므로 판정은 바꾸지 않는다.",
   "1회 측정이고(로컬 GPU 흔들림: 개발 정답 ±2, 위험 ±3), 원본 4개·92문항이라 이항 기준은 낙관적이다. holdout2는 썼으므로 다시 쓰지 않는다.",
   "제안서(계획 2-I)에는 '정확도보다 안전' 우선순위, 두 홀드아웃의 불합격과 원인, 빈손 대비 효과, 남은 원인(C1)을 그대로 적는다."])
P("관련: docs/홀드아웃2_결과.md, docs/홀드아웃2_사전등록.md, docs/새홀드아웃_검토자료_김승현.pdf, out/virtual_run/log_holdout2*.txt", note)


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="새 홀드아웃 결과 보고")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
