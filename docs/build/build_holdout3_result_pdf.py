"""세 번째 홀드아웃(holdout3) 결과 보고서 PDF: 동결 구성(nam)과 비교 구성(hdr·prow)·빈손의 1회 결과, 사전 등록 합격선 판정, 원인 (2026-11-02)
사용: python build_holdout3_result_pdf.py <출력 PDF>
  숫자는 out/virtual_run의 결과_q14-bge_holdout3.csv, 결과_사내_q14-bge_holdout3.csv, 결과_빈손_q14_holdout3.csv,
  결과_빈손_사내_q14_holdout3.csv, log_holdout3*.txt에서 옮겨 적음 (docs/홀드아웃3_결과.md와 같음)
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
P("세 번째 홀드아웃(holdout3) 결과 보고: 1회, 사전 등록 합격선 판정", title)
P("2026-11-02 · 김승현 · 완전 로컬(qwen2.5:14b + bge-m3) · 태그 holdout-freeze-v3(79cb11a) · 새 호출 162개, 비용 $0", note)
P("holdout2의 위험 원인(C1)을 막으려고 이미 채택한 규칙 두 개를 넓힌 검사 cel·nam을 넣었고(docs/세번째홀드아웃_계획.md), "
  "코드 동결 뒤 고른 새 원본 부품 4개(TPS7A91, LP5912, TLV62569, TPS54302)와 가상 사본으로 만든 58문항, 사내 기준 8문항으로 "
  "1회 실행했다. 검토(합격선 유지, 정답 행 원문 일치, 구성·기준서 그대로)를 받은 뒤 사전 등록 명령 그대로 실행했고, 실행 뒤 코드는 "
  "고치지 않았다. <b>사전 등록대로 이번이 마지막 홀드아웃이다.</b>")
box(["<b>결론: 불합격</b> (6개 중 H2·H3·H5 미달, H1·H1b·H4 통과)",
     "· 틀린 '적합'과 경계 → 적합은 <b>0</b>이다. 가장 위험한 오류는 1회차(4) 뒤로 두 번 연속 나오지 않았다.",
     "· 위험 5개는 모두 '판정 불가여야 하는데 부적합'이고 원인은 또 C1이다: 다른 파라미터 칸(출력 전압·UVLO 행)을 입력 전압으로, "
     "1쪽 그래프 조건 'VOUT = 5 V'를 출력 전압으로 뽑음. 새 검사 cel·nam은 holdout3의 판정을 하나도 바꾸지 않았다.",
     "· 빈손 대비 효과는 유지된다: 정답 6 → 35, 위험 40 → 5, 틀린 적합 7 → 0. nam - prow +27.6%p, 부품 단위 95% 구간 [+12.5, +46.2]."],
    FAIL_BG)

# ── 1. 합격선 ────────────────────────────────────────
H("1. 합격선 판정 (nam)")
ok = [("BACKGROUND", (4, i), (4, i), PASS_BG) for i in (1, 2, 5)]
ng = [("BACKGROUND", (4, i), (4, i), FAIL_BG) for i in (3, 4, 6)]
T([["#", "항목", "합격선", "holdout3", "판정"],
   ["H1", "정답 부적합·판정 불가인데 '적합'", "0", "<b>0</b>", "통과"],
   ["H1b", "정답 경계인데 '적합'", "2개 이하", "<b>0</b>", "통과"],
   ["H2", "위험한 오답(관대한 오답 + 판정 강행)", "2개 이하", "<b>5</b> (모두 판정 강행)", "미달"],
   ["H3", "정확도", "37/58 이상", "<b>35/58 (60.3%)</b>", "미달"],
   ["H4", "nam 위험 ≤ hdr 위험, 그리고 nam 정답 ≥ prow 정답", "둘 다", "위험 5 = 5 / 정답 35 ≥ 19", "통과"],
   ["H5", "사내 8문항: 정답 4 이상, 위험 0, 구판 값 0", "셋 다", "3/8, 위험 0, 구판 값 0", "미달"]],
  [0.07, 0.4, 0.15, 0.25, 0.13], center=(0, 2, 3, 4), extra=ok + ng)

# ── 2. 숫자 ──────────────────────────────────────────
H("2. 결과 숫자", 70)
stacked([("빈손", [6, 1, 11, 22, 18]), ("prow", [19, 31, 0, 0, 8]), ("hdr", [35, 16, 2, 0, 5]),
         ("nam (동결)", [35, 16, 2, 0, 5])], 58)
T([["구성", "공개 원본", "가상 값변경", "가상 값삭제", "정답", "위험", "틀린 적합", "사내"],
   ["빈손", "1/20", "4/24", "1/14", "6 (10.3%)", "40", "7", "2/8, 위험 6"],
   ["prow", "7/20", "6/24", "6/14", "19 (32.8%)", "8", "0", "1/8, 위험 0"],
   ["hdr", "15/20", "9/24", "11/14", "35 (60.3%)", "5", "0", "3/8, 위험 0"],
   ["<b>nam</b>", "15/20", "9/24", "11/14", "<b>35 (60.3%)</b>", "<b>5</b>", "<b>0</b>", "3/8, 위험 0"]],
  [0.12, 0.11, 0.12, 0.12, 0.14, 0.08, 0.11, 0.2], center=(1, 2, 3, 4, 5, 6, 7))
T([["원본 부품", "nam", "prow", "메모"],
   ["TPS7A91 (LDO, 16문항)", "9", "7", "사본 7문항이 TJ 최대를 못 뽑아 안전한 포기"],
   ["LP5912 (LDO, 16문항)", "6", "4", "열저항 칸 '71.2(3)'(각주 표시)을 숫자로 못 읽어 9문항 안전한 포기. 입력 전압 지운 사본 1문항 위험"],
   ["TLV62569 (벅, 12문항)", "<b>12</b>", "5", "모두 정답(최소 on-time 판정 없음)"],
   ["TPS54302 (벅, 14문항)", "8", "3", "1쪽 그래프 조건 'VOUT = 5 V'를 출력 전압으로(위험 2, 보수적 2), UVLO 행을 입력 전압으로(위험 2)"]],
  [0.25, 0.08, 0.08, 0.59], center=(1, 2))
B(["nam과 hdr의 판정은 58문항 모두 같다. 행 정밀도만 0.32 → 0.34(엄격 대조). 혼입률은 세 구성 모두 0.",
   "벅 둘 모두 최소 on-time 최대값이 없어, nam이 막으려던 on-time 원인은 사전 등록에 적은 대로 재지 못했다."])

# ── 3. 원인 ──────────────────────────────────────────
H("3. 위험한 오답의 원인 (danger_trace.py, 고치지 않음)")
T([["원인", "위험", "문항", "내용"],
   ["C1 다른 파라미터 칸 → 입력 전압", "3", "HL6912 Q497, HBB49302 Q511·Q512",
    "입력 전압을 지운 사본. 5쪽 출력 전압 행(0.8~5.5 V), UVLO 행(3.8~4.4, 3.3~3.9 V)을 입력 전압으로 뽑음. 표 칸 값이라 cel을 통과했고, "
    "이름 행 검사 nam은 벅 파라미터에만 넣어서 입력 전압은 대상이 아니었음"],
   ["C1 1쪽 그래프 조건 → 출력 전압", "2", "TPS54302 Q478, HBB42302 Q506",
    "1쪽 효율 그래프 조건 'VOUT = 5 V'. cel은 1쪽 행을 두므로 막지 못함(계획 1절에 개발 Q095와 같은 '남는 위험'으로 미리 적음)"]],
  [0.2, 0.07, 0.24, 0.49], center=(1,))

# ── 4. 해석 ──────────────────────────────────────────
H("4. 해석과 한계")
B(["<b>사전 등록대로 불합격으로 보고하고, 여기서 끝낸다.</b> 더 고치지 않으며 네 번째 홀드아웃도 만들지 않는다.",
   "<b>세 번의 홀드아웃에서 일관된 것</b>: 틀린 '적합' 4 → 0 → 0. 위험한 오답은 매번 C1(다른 칸·예시의 값을 사양으로 뽑음)인데, "
   "원인을 막을 때마다 <b>다른 파라미터</b>에서 다시 나왔다(드롭아웃 → 입력 전압·on-time → 입력 전압·출력 전압). 파라미터별 검사를 하나씩 "
   "넓히는 방식으로는 끝나지 않는다는 뜻이다.",
   "<b>다음 단계(이번 범위 밖)</b>: 추출 때 모든 값에 근거 줄(그 파라미터 이름 행)을 함께 내게 하고, 코드가 그 줄의 이름을 확인하는 구조로 바꾸는 것.",
   "<b>표 형식 문제</b>: 각주 표시가 붙은 칸('71.2(3)')은 생성기와 시스템 모두 숫자로 읽지 못했다. 이 때문에 LP5912는 판정 불가(안전한 쪽)로 갔다.",
   "1회 측정, 원본 4개·58문항이다. H3는 2문항 차이(35 vs 37)로 흔들림 안이지만, H2(5 vs 2)는 흔들림보다 크다."])
P("관련: docs/홀드아웃3_결과.md, docs/홀드아웃3_사전등록.md, docs/세번째홀드아웃_계획.md, docs/세번째홀드아웃_개발결과.md", note)


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="세 번째 홀드아웃 결과 보고")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
