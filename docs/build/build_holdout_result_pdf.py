"""홀드아웃 결과 보고서 PDF: 동결 구성(abs)과 비교 구성(prow)·빈손의 홀드아웃 1회 결과, 사전 등록 합격선 판정, 진단 (2026-10-29)
사용: python build_holdout_result_pdf.py <출력 PDF>
  숫자는 out/virtual_run의 결과_q14-bge_holdout.csv, 결과_사내_q14-bge_holdout.csv, 결과_빈손_q14_holdout.csv,
  결과_빈손_사내_q14_holdout.csv, 추출_q14-bge_holdout.json과 compare.py 출력에서 옮겨 적음 (docs/홀드아웃_결과.md와 같음)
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
# 5분류 색: 정답 / 안전한 포기 / 보수적 오답 / 관대한 오답 / 판정 강행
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
mono = ParagraphStyle("mono", parent=base, fontSize=8.2, leading=13, leftIndent=10, textColor=INK,
                      backColor=colors.HexColor("#f4f4f4"), borderPadding=(4, 6, 4, 6), spaceBefore=4, spaceAfter=8)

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


def stacked(items, full):
    """5분류 누적 막대 (가로). items = [(이름, [정답, 안전한 포기, 보수적, 관대한, 판정 강행])]"""
    row_h, label_w = 19, 130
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
    for name, c in zip(OUTCOMES, OC):   # 범례
        d.add(Rect(lx, 2, 8, 8, fillColor=c, strokeColor=None))
        d.add(String(lx + 11, 3, name, fontName="Malgun", fontSize=7.4, fillColor=INK))
        lx += 68
    story.append(d)
    story.append(Spacer(1, 4))


def step(no, head, problem, did, result):
    """피드백 하나: 받은 말 / 한 일 / 결과"""
    rows = [["피드백", problem], ["한 일", did], ["결과", result]]
    data = [[Paragraph(f"<b>{a}</b>", cell), Paragraph(b, cell)] for a, b in rows]
    t = Table(data, colWidths=[W * 0.12, W * 0.88])
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, GRID),
        ("BACKGROUND", (0, 0), (0, -1), HEAD_BG),
        ("BACKGROUND", (1, 2), (1, 2), NEW_BG),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(CondPageBreak(40 * mm))
    story.append(Paragraph(f"{no}. {head}", h2))
    story.append(t)
    story.append(Spacer(1, 6))



# 홀드아웃 73문항, 완전 로컬(qwen2.5:14b + bge-m3), 1회: (공개 원본, 가상 값변경, 가상 값삭제, [5분류], 틀린 적합, 빠진 값)
HO = {"빈손": ("7/21", "15/42", "0/10", [22, 2, 10, 26, 13], 8, "-"),
      "prow": ("13/21", "17/42", "10/10", [40, 31, 1, 1, 0], 0, "5/13"),
      "abs": ("14/21", "26/42", "6/10", [46, 19, 4, 0, 4], 4, "6/9")}
DEV = {"빈손": [83, 4, 52, 112, 42], "prow": [134, 137, 5, 7, 10], "abs": [222, 54, 7, 5, 5]}
FAIL_BG = colors.HexColor("#fbeaea")

# ── 표지·요약 ─────────────────────────────────────────
P("홀드아웃 결과 보고 — 동결 구성 1회 실행", title)
P("2026-10-29 데스크탑(RTX 3060). '홀드아웃준비_보고서'의 다음 편. 동결 태그 <b>holdout-freeze-v1</b>(커밋 a04c5ea)의 코드로 "
  "홀드아웃 73문항과 사내 기준 10문항을 사전 등록한 명령 그대로 1회 실행하고, 열기 전에 적어 둔 합격선으로 판정함. "
  "실행 뒤 코드는 고치지 않음. 비용 0(로컬 실행, 새 호출 84개).")

P("한눈에 보기", h1)
B(["<b>판정: 불합격</b>. 합격선 다섯 항목 중 정확도(1), 틀린 '적합'(2a), 바로잡기 효과(4), 사내 위험(5) 미달. "
   "위험한 오답 수(3)와 경계 → 적합(2b)은 통과",
   "<b>abs 46/73(63.0%)</b>, 개발 75.8%보다 12.8%p 낮음. 바로잡기 없는 prow는 40/73(54.8%), 빈손은 22/73(30%)",
   "<b>틀린 '적합' 4개는 모두 값을 지운 문항</b>(HL5967 3, HB7D60 1). prow는 넷 다 맞게 '판정 불가'. 검색어당 4쪽(k4)으로 더 "
   "걸린 쪽의 시간 값(150 µs)과, 지운 표 대신 다른 표 칸 숫자로 지어낸 드롭아웃 값이 원인",
   "abs - prow = +8.2%p지만 원본 부품 10개 단위 95% 구간 [-10.0, +21.0]이 0을 포함 → 처음 보는 문항에서 바로잡기 효과를 "
   "확인하지 못함",
   "그래도 RAG + 코드 판정은 빈손보다 훨씬 안전함: 위험한 오답 빈손 39 → abs 4 → prow 1"])
stacked([("빈손 (검색 없음)", HO["빈손"][3]), ("prow (바로잡기 없음)", HO["prow"][3]), ("abs (동결 구성)", HO["abs"][3])], 73)
P("홀드아웃 73문항(공개 원본 21 · 가상 값변경 42 · 가상 값삭제 10, 원본 부품 10개), 1회 측정. 막대 안 숫자는 문항 수.", note)

# ── 1. 합격선 판정 ───────────────────────────────────
P("1. 사전 등록 합격선 판정 (abs)", h1)
P("합격선은 홀드아웃을 열기 전에 docs/홀드아웃_사전등록.md에 적고 코드와 함께 태그로 묶음. 3번은 열기 전(10-29)에 '3개 이하' → "
  "'5개 이하'로 바꿈(개발 비율이 그대로여도 4개 이상 나올 확률이 약 24%여서).")
T([["#", "항목", "합격선", "홀드아웃", "판정"],
   ["1", "정확도", "70.8% 이상 (52/73)", "<b>63.0% (46/73)</b>", "<b>미달</b>"],
   ["2a", "정답 부적합·판정 불가인데 '적합'", "0", "<b>4</b>", "<b>미달</b>"],
   ["2b", "정답 경계인데 '적합'", "2개 이하", "0", "통과"],
   ["3", "위험한 오답(관대한 + 판정 강행)", "5개 이하", "4", "통과"],
   ["4", "abs - prow, 부품 단위 95% 구간 하한", "0보다 큼", "+8.2%p, <b>[-10.0, +21.0]</b>", "<b>미달</b>"],
   ["5", "사내 판정 / 구판 값 사용 / 위험", "7/10 이상 / 0 / 0", "7/10 / 0 / <b>1</b>", "<b>미달</b>"]],
  [0.06, 0.34, 0.2, 0.26, 0.14], center=(0, 2, 3, 4),
  extra=[("BACKGROUND", (0, r), (-1, r), FAIL_BG) for r in (1, 2, 5, 6)])

# ── 2. 숫자 ──────────────────────────────────────────
P("2. 홀드아웃 숫자", h1)
T([["구성", "공개 원본", "가상 값변경", "가상 값삭제", "정답", "안전한 포기", "보수적", "관대한", "판정 강행", "틀린 적합",
    "빠진 값"],
   *[[n, *HO[k][:3], *[str(x) for x in HO[k][3]], str(HO[k][4]), HO[k][5]] for n, k in
     [("빈손", "빈손"), ("prow", "prow"), ("<b>abs</b>", "abs")]]],
  [0.08, 0.09, 0.1, 0.1, 0.07, 0.1, 0.08, 0.08, 0.1, 0.1, 0.1], center=tuple(range(1, 11)),
  extra=[("BACKGROUND", (0, 3), (-1, 3), NEW_BG)])
P("2-1. 개발 문항과 비교 (정답 비율)", h2)
T([["구성", "개발 293", "홀드아웃 73", "차이", "공개 원본 (개발 → 홀드아웃)", "가상 값변경", "가상 값삭제"],
   ["빈손", "28.3%", "30.1%", "+1.8%p", "26% → 33%", "34% → 36%", "10% → 0%"],
   ["prow", "45.7%", "54.8%", "+9.1%p", "36% → 62%", "43% → 40%", "78% → 100%"],
   ["<b>abs</b>", "75.8%", "63.0%", "<b>-12.8%p</b>", "69% → 67%", "76% → 62%", "90% → 60%"]],
  [0.09, 0.11, 0.12, 0.11, 0.21, 0.18, 0.18], center=(1, 2, 3, 4, 5, 6),
  extra=[("BACKGROUND", (0, 3), (-1, 3), NEW_BG)])
B(["abs는 공개 원본에서는 거의 그대로(69 → 67%)이고, 가상 부품(값변경·값삭제)에서 크게 떨어짐",
   "prow는 오히려 오름. 홀드아웃의 부품·조건 구성이 prow에 유리했거나(값삭제는 '판정 불가'가 정답이라 추출을 못 해도 맞음), "
   "1회 측정의 흔들림. 홀드아웃 73문항은 원본 10개뿐이라 부품 하나의 영향이 큼",
   "행 재현율/정밀도: abs 0.48 / 0.54, prow 0.45 / 0.48. 혼입률: abs 13/498, prow 0/490. 출력 상한에 잘린 호출 2개"])

P("2-2. 원본 부품별 정답 (abs / prow)", h2)
T([["원본", "문항", "abs", "prow", "원본", "문항", "abs", "prow"],
   ["LP5907", "19", "15", "11", "TPS736", "8", "3", "4"],
   ["TPS7A20", "14", "8", "8", "LP2985", "4", "1", "1"],
   ["TLV755P", "13", "11", "6", "TPS54331·LMR33630", "6", "6", "6"],
   ["TPS7A16", "6", "0", "1", "TPS562200·TPS62130", "3", "2", "3"]],
  [0.15, 0.08, 0.08, 0.08, 0.27, 0.1, 0.12, 0.12], center=(1, 2, 3, 5, 6, 7))
P("abs가 크게 이긴 곳은 LP5907(+4)·TLV755P(+5), 진 곳은 TPS7A16·TPS736·TPS62130(각 -1). 부품 10개 중 몇 개에 효과가 몰려 있어 "
  "부품 단위 구간이 넓음.", note)

# ── 3. 사내 기준 ─────────────────────────────────────
story.append(CondPageBreak(60 * mm))
P("3. 사내 기준 10문항", h1)
T([["구성", "사내만 부적합 /6", "둘 다 적합 /2", "적용 제외 /1", "데이터시트 부적합 /1", "사내 판정", "위험"],
   ["빈손", "-", "-", "-", "-", "2 / 10", "8"],
   ["prow", "2", "1", "1", "0", "4 / 10", "0"],
   ["<b>abs</b>", "3", "2", "1", "1", "7 / 10", "<b>1</b>"]],
  [0.12, 0.17, 0.14, 0.13, 0.17, 0.14, 0.13], center=(1, 2, 3, 4, 5, 6),
  extra=[("BACKGROUND", (0, 3), (-1, 3), NEW_BG)])
B(["abs는 규칙 8/8을 맞게 골랐고 구판 값을 쓰지 않음(개발과 같음). 틀린 3개 중 2개는 데이터시트 값을 못 찾은 안전한 포기",
   "<b>위험 1개(S040)</b>: HB7D30 DBV, 차량 전장. 드롭아웃 값을 지어내(4절과 같은 원인) 사내 드롭아웃 여유 150 mV 위반을 놓치고 '적합'. "
   "규칙은 맞게 골랐으니 사내 기준 쪽이 아니라 데이터시트 추출 쪽의 오류",
   "빈손은 사내 규칙 값을 모르니 대부분 '적합'(위험 8)"])

# ── 4. 2a ────────────────────────────────────────────
P("4. 틀린 '적합' 4개 (2a) — 진단만, 고치지 않음", h1)
T([["문항", "부품 (지운 값)", "abs가 쓴 드롭아웃 행", "원인", "prow"],
   ["Q345, Q347, Q348", "HL5967 DBV·DQN (드롭아웃 표)",
    "max 150, 단위 µs (조건 250 mA)", "k4로 12쪽이 더 걸려 시간 값을 드롭아웃으로 뽑음. 드롭아웃 행의 단위가 전압이 아니어도 "
    "버리는 단계가 없어 150 mV처럼 쓰임", "판정 불가"],
   ["Q353", "HB7D60 DBV (드롭아웃 표)", "typ 60~130, max 100~160 (4행)",
    "지운 표 대신 다른 표 칸 숫자로 드롭아웃 행을 지어냄. 표 칸에 있는 숫자라 vtg를 통과", "판정 불가"]],
  [0.15, 0.2, 0.2, 0.33, 0.12], center=(4,))
B(["개발에서도 같은 부품 HL5967 DBV(Q346)가 '판정 강행'(부적합)이었음. 홀드아웃에서는 같은 원인이 '적합' 쪽으로 나옴. "
   "개발에서 위험의 '부호'만 보고 넘어간 것이 놓친 부분",
   "공통점: 드롭아웃 값이 없는 문서에서 <b>근거가 약한 값을 행으로 받아들임</b>. 바로잡기(abs)가 검색 범위를 넓힌(k4) 만큼 "
   "엉뚱한 쪽이 더 들어오는데, 그 값을 거르는 규칙이 단위·위치까지는 보지 않음"])

# ── 5. 나머지 오답 ───────────────────────────────────
P("5. 나머지 오답", h1)
B(["<b>안전한 포기 19개</b>: TPS7A20·TPS736·TPS7A16·LP2985 계열의 드롭아웃 값 없음이 대부분, TPS7A16·TPS62130 iout 없음. "
   "개발에서도 알던 약점(드롭아웃 표 구조가 복잡한 부품)",
   "<b>보수적 오답 4개</b>: 경계 → 부적합 3(TLV755P DYD, TPS736 DRB, HBL725P DRV), 적합 → 부적합 1(TPS736 DBV)",
   "HB7D30 DBV(사내 S040)도 같은 지어낸 드롭아웃 행(max 140·163) 때문"])

# ── 6. 주의 ──────────────────────────────────────────
P("6. 해석할 때 주의", h1)
B(["<b>추출은 개발 캐시를 거의 그대로 씀</b>: 추출은 부품·패키지 단위라 홀드아웃 부품·패키지 60개 대부분이 개발 실행의 "
   "추출을 다시 씀(새 추출 호출 1개). 홀드아웃은 '처음 보는 조건'이지 '처음 보는 추출'이 아님. 그런데도 개발보다 낮게 나옴",
   "홀드아웃은 처음 보는 <b>부품</b>이 아님(같은 원본 10개). 부품 일반화는 시험하지 못함",
   "1회 측정. 개발 반복 측정 폭(정답 ±2, 위험 ±3)을 넘는 차이(-12.8%p ≒ 9문항)라 흔들림만으로 설명하기 어려움",
   "홀드아웃은 이제 썼으므로 다시 쓰지 않음. 아래 개선은 개발 문항으로만 재고, 새 평가가 필요하면 새 홀드아웃을 만들어야 함"])

# ── 7. 결론과 다음 ───────────────────────────────────
P("7. 결론과 다음 할 일", h1)
B(["<b>결론</b>: 동결 구성 abs는 사전 등록 합격선을 넘지 못함. 개발 문항에서 고른 바로잡기 단계가 처음 보는 문항(특히 가상 "
   "부품)에서는 효과가 작고 위험을 새로 만듦 → 개발 문항에 일부 과적합. 단, 빈손 대비 RAG + 코드 판정의 안전성(위험 39 → 4)은 "
   "홀드아웃에서도 유지",
   "제안서에는 합격선, 결과, 진단을 그대로 기록(불합격 포함)",
   "개선 후보(개발 문항으로만): 드롭아웃 행 단위가 전압(mV·V)이 아니면 버리기, 값삭제처럼 근거가 약한 행 거르기, k4 재검토",
   "새 홀드아웃: 처음 보는 부품을 쓴 새 평가 문항(가능하면 새 원본 부품)"])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="홀드아웃 결과 보고")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
