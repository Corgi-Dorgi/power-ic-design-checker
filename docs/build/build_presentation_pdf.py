"""발표 자료(16:9 슬라이드 PDF): 문제 → 빈손 대비 효과 → 틀린 적합 0 → 사전 등록과 세 번의 불합격 → C1과 구조 변경 → 데모"""
import sys
from pathlib import Path

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.fonts import addMapping
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = sys.argv[1]
IMG = Path(__file__).resolve().parent / "img"

pdfmetrics.registerFont(TTFont("Malgun", r"C:\Windows\Fonts\malgun.ttf"))
pdfmetrics.registerFont(TTFont("MalgunBd", r"C:\Windows\Fonts\malgunbd.ttf"))
for b, i in [(0, 0), (1, 0), (0, 1), (1, 1)]:
    addMapping("Malgun", b, i, "MalgunBd" if b else "Malgun")

INK = colors.HexColor("#111111")
GRAY = colors.HexColor("#555555")
LIGHT = colors.HexColor("#b9b9b9")
HEAD_BG = colors.HexColor("#e7e7e7")
GRID = colors.HexColor("#8c8c8c")
OK_BG = colors.HexColor("#f1f1f1")
ACCENT = colors.HexColor("#1f4e79")

PAGE = (338.67 * mm, 190.5 * mm)   # 16:9
MARGIN = 16 * mm
W = PAGE[0] - 2 * MARGIN

base = ParagraphStyle("base", fontName="Malgun", fontSize=13, leading=20, textColor=INK, wordWrap="CJK")
kicker = ParagraphStyle("kicker", parent=base, fontSize=11, leading=15, textColor=ACCENT, fontName="MalgunBd")
title = ParagraphStyle("title", parent=base, fontName="MalgunBd", fontSize=22, leading=30, spaceAfter=10)
big = ParagraphStyle("big", parent=base, fontName="MalgunBd", fontSize=30, leading=40)
body = ParagraphStyle("body", parent=base, spaceAfter=6)
bullet = ParagraphStyle("bullet", parent=base, leftIndent=18, bulletIndent=4, spaceAfter=7)
note = ParagraphStyle("note", parent=base, fontSize=10.5, leading=15, textColor=GRAY)
cell = ParagraphStyle("cell", parent=base, fontSize=11.5, leading=16)
cellc = ParagraphStyle("cellc", parent=cell, alignment=1)
headc = ParagraphStyle("headc", parent=cell, fontName="MalgunBd", alignment=1)
num = ParagraphStyle("num", parent=base, fontName="MalgunBd", fontSize=34, leading=42, alignment=1, textColor=ACCENT)
numl = ParagraphStyle("numl", parent=base, fontSize=11.5, leading=16, alignment=1, textColor=GRAY)

story = []
TOTAL = 10


def slide(n, part, head):
    if story:
        story.append(PageBreak())
    story.append(Paragraph(f"{n} / {TOTAL} · {part}", kicker))
    story.append(Paragraph(head, title))


def B(items, style=bullet):
    return [Paragraph(t, style, bulletText="·") for t in items]


def T(rows, widths, center=(), extra=()):
    data = [[Paragraph(c, headc) for c in rows[0]]]
    data += [[Paragraph(c, cellc if i in center else cell) for i, c in enumerate(r)] for r in rows[1:]]
    t = Table(data, colWidths=widths)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), HEAD_BG), ("GRID", (0, 0), (-1, -1), 0.5, GRID),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 5), *extra]))
    return t


def boxed(flow, width, bg=OK_BG, line=INK):
    t = Table([[flow]], colWidths=[width])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, line), ("BACKGROUND", (0, 0), (-1, -1), bg),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def cols(left, right, wl, gap=8 * mm):
    t = Table([[left, right]], colWidths=[wl, W - wl - gap], style=[("VALIGN", (0, 0), (-1, -1), "TOP"),
                                                                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                                                    ("RIGHTPADDING", (0, 0), (0, 0), gap)])
    return t


def bars(groups, series, names, width, height, top, unit="%", fills=(LIGHT, ACCENT)):
    d = Drawing(width, height)
    c = VerticalBarChart()
    c.x, c.y, c.width, c.height = 34, 34, width - 44, height - 64
    c.data = series
    c.categoryAxis.categoryNames = groups
    c.categoryAxis.labels.fontName, c.categoryAxis.labels.fontSize = "Malgun", 10.5
    c.valueAxis.valueMin, c.valueAxis.valueMax, c.valueAxis.valueStep = 0, top, top // 4
    c.valueAxis.labels.fontName, c.valueAxis.labels.fontSize = "Malgun", 9.5
    c.groupSpacing, c.barSpacing = 14, 2
    for i, f in enumerate(fills):
        c.bars[i].fillColor, c.bars[i].strokeColor = f, None
    c.barLabelFormat = "%.0f" if unit != "%" else "%.1f"
    c.barLabels.fontName, c.barLabels.fontSize, c.barLabels.nudge = "MalgunBd", 9.5, 7
    d.add(c)
    x = 34
    for f, nm in zip(fills, names):   # 범례
        d.add(String(x + 14, height - 16, nm, fontName="Malgun", fontSize=10.5))
        d.add(Rect(x, height - 18, 10, 10, fillColor=f, strokeColor=None))
        x += 16 + pdfmetrics.stringWidth(nm, "Malgun", 10.5) + 18
    return d


# ── 1. 표지 ──────────────────────────────────────────
story.append(Spacer(1, 26 * mm))
story.append(Paragraph("사내용 전원 IC 설계 검증 도우미", big))
story.append(Spacer(1, 4 * mm))
story.append(Paragraph("외부 AI를 못 쓰는 환경에서, 로컬 모델 + RAG + 코드 판정으로 '이 부품을 이 조건에서 써도 되는가'를 "
                       "근거 쪽과 함께 판정", ParagraphStyle("sub", parent=base, fontSize=15, leading=23, textColor=GRAY)))
story.append(Spacer(1, 12 * mm))
story.append(boxed(Paragraph("<b>한 줄 결과:</b> 같은 로컬 모델의 빈손보다 정답은 2배 이상, 위험한 오답은 1/5 이하. "
                             "새 부품에서 기대할 성능은 <b>정답 약 60%, 틀린 '적합' 0(최근 2회)</b>. 사전 등록한 합격선은 세 번 모두 넘지 못함.",
                             body), W * 0.82))
story.append(Spacer(1, 14 * mm))
story.append(Paragraph("김승현 · 부트캠프 2차 개인 프로젝트 · 2026-11-02 · qwen2.5:14b + bge-m3 (RTX 3060, 완전 로컬)", note))

# ── 2. 문제 ──────────────────────────────────────────
slide(2, "문제", "설계자는 데이터시트 30~50쪽에서 조건에 맞는 행을 찾아 계산해야 함")
left = B(["입력·출력 전압, 전류, 주변 온도, 패키지가 주어지면 권장 동작 조건·드롭아웃·열저항·최소 on-time 같은 값 4~6개를 "
          "<b>조건에 맞는 행</b>에서 찾아 계산함",
          "값 하나만 틀려도 판정이 뒤집힘: TLV755P는 패키지만 바뀌어도 열저항 231.1 → 92.5 °C/W, 접합 온도 174 °C(사용 불가) → "
          "112 °C(사용 가능)",
          "보안 때문에 사내 문서·설계 조건을 외부 AI에 보낼 수 없음 → <b>사내 PC의 작은 모델</b>. 작은 모델은 사양 값을 기억하지 "
          "못하고 표를 잘못 읽음",
          "데이터시트 한계보다 엄격한 <b>사내 디레이팅 기준</b>도 함께 봐야 함"])
flow = Table([[Paragraph(t, cellc) for t in ["설계 조건", "검색<br/>(bge-m3)", "행 목록 추출<br/>(qwen2.5:14b)",
                                             "근거 대조 검사<br/>(코드)", "행 선택·계산·판정<br/>(코드)"]]],
             colWidths=[W / 5] * 5)
flow.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, INK), ("INNERGRID", (0, 0), (-1, -1), 0.8, INK),
                          ("BACKGROUND", (1, 0), (2, 0), OK_BG), ("BACKGROUND", (3, 0), (4, 0), HEAD_BG),
                          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 8),
                          ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
right = [Paragraph("<b>해결 방식</b>", body),
         *B(["LLM은 표의 <b>행 목록</b>을 JSON으로 뽑기만 함", "어느 행을 쓸지, 계산, 판정은 <b>코드</b>가 함",
             "값이 의심스러우면 버리고 <b>판정 불가</b>로 물러섬(정확도보다 안전)",
             "정답도 같은 코드로 계산 → 사람 채점 없이 평가셋 자동 생성·채점"])]
story.append(cols(left, right, W * 0.56))
story.append(Spacer(1, 6 * mm))
story.append(flow)

# ── 3. 빈손 대비 효과 ─────────────────────────────────
slide(3, "빈손 대비 효과", "근거와 코드 판정을 붙이면 정답 2배 이상, 위험한 오답 1/5 이하")
groups = ["개발 293", "홀드아웃1 73", "홀드아웃2 92", "홀드아웃3 58"]
chart = bars(groups, [[28.3, 30.1, 27.2, 10.3], [74.1, 63.0, 63.0, 60.3]], ["빈손(검색 없음)", "최종 구성"],
             W * 0.55, 108 * mm, 100)
tbl = T([["문항", "빈손 위험한 오답", "최종 구성 위험한 오답"],
         ["개발 293", "154", "3 (nam)"], ["홀드아웃 1회차 73", "39", "4 (abs)"],
         ["홀드아웃 2회차 92", "52", "10 (hdr)"], ["홀드아웃 3회차 58", "40", "5 (nam)"]],
        [W * 0.17, W * 0.12, W * 0.12], center=(1, 2))
right = [Paragraph("위험한 오답 수(개). 왼쪽 그림은 정답률(%), 같은 qwen2.5:14b", note), Spacer(1, 2 * mm), tbl, Spacer(1, 4 * mm),
         *B(["빈손은 값을 지운 문항 대부분에서 값을 지어내 판정함(개발 40개 중 36개)",
             "홀드아웃 2·3회차는 <b>처음 보는 원본 부품</b>: 효과가 그대로 유지됨"], ParagraphStyle("b2", parent=bullet, fontSize=12))]
story.append(cols(chart, right, W * 0.57))

# ── 4. 틀린 적합 0 ─────────────────────────────────────
slide(4, "틀린 '적합' 0", "가장 위험한 오류(쓰면 안 되는 부품을 '적합')는 1회차 뒤 두 번 연속 0")
nums = Table([[Paragraph(v, num) for v in ["14 → 0", "4", "0", "0"]],
              [Paragraph(v, numl) for v in ["개발 293<br/>빈손 → nam", "홀드아웃 1회차<br/>(abs)", "홀드아웃 2회차<br/>(hdr, 새 부품)",
                                            "홀드아웃 3회차<br/>(nam, 새 부품)"]]], colWidths=[W / 4] * 4)
nums.setStyle(TableStyle([("LINEAFTER", (0, 0), (2, -1), 0.6, LIGHT), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
story.append(nums)
story.append(Spacer(1, 6 * mm))
story += B(["<b>어떻게:</b> 뽑은 값을 근거 원문과 대조해 의심스러운 값은 버림(지운 표 자리의 지어낸 값, 다른 단위, 절대 최대 정격, "
            "다른 표의 값). 값이 없으면 추측하지 않고 판정 불가",
            "1회차 틀린 '적합' 4개는 모두 값을 지운 문항(µs 값을 드롭아웃으로, 지어낸 표 칸 값) → 드롭아웃 단위·표 검사(unit·hdr)로 막았고 "
            "다시 나오지 않음",
            "2·3회차의 위험한 오답(10·5개)은 <b>모두 '판정 불가여야 하는데 부적합'</b>: 사용자를 '쓰지 말라' 쪽으로 잘못 이끄는 보수적 "
            "방향. 경계 → 적합도 두 회차 모두 0",
            "빈손은 홀드아웃에서도 틀린 '적합' 7 · 4 · 7개"])

# ── 5. 사전 등록과 세 번의 불합격 ─────────────────────────
slide(5, "사전 등록과 세 번의 불합격", "세 번의 불합격은 하나의 결과: 개발 74~76% → 새 부품 60~63%")
steps = Table([[Paragraph(t, cellc) for t in ["코드 동결(태그)", "새 부품 선정 · 정답 행 원문 대조", "합격선 등록(태그)",
                                              "1회 실행", "결과를 보고 다시 쓰지 않음"]]], colWidths=[W / 5] * 5)
steps.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, INK), ("INNERGRID", (0, 0), (-1, -1), 0.8, INK),
                           ("BACKGROUND", (0, 0), (-1, -1), OK_BG), ("TOPPADDING", (0, 0), (-1, -1), 6), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
story.append(steps)
story.append(Spacer(1, 4 * mm))
chart = bars(["1회차 (abs)", "2회차 (hdr)", "3회차 (nam)"], [[75.8, 74.4, 74.1], [63.0, 63.0, 60.3]],
             ["개발 정답률", "홀드아웃 정답률"], W * 0.42, 92 * mm, 100)
story.append(Paragraph("매번 11~14%p 손실(-12.8 · -11.4 · -13.8%p). 개발 숫자를 올려도 새 부품 숫자는 60~63%에 머묾", body))
tbl = T([["회차", "차이", "미달한 합격선"],
         ["1회차 · 같은 부품 새 조건", "-12.8%p", "정확도, 틀린 적합 4, 구간, 사내"],
         ["2회차 · 새 원본 부품 4개", "-11.4%p", "위험 10, 정확도, prow 대비, 사내"],
         ["3회차 · 또 다른 새 부품 4개", "-13.8%p", "위험 5, 정확도(35 vs 37), 사내"]],
        [W * 0.20, W * 0.08, W * 0.24], center=(1,))
right = [tbl, Spacer(1, 5 * mm),
         boxed(Paragraph("<b>핵심 숫자 — 실제 새 부품에서 기대할 성능</b><br/>정답 약 60%, 틀린 '적합' 0(최근 2회). "
                         "놓친 문항은 대부분 판정 불가(안전한 포기 10 · 16).", body), W * 0.52)]
story.append(cols(chart, right, W * 0.44))

# ── 6. C1과 구조 변경 ──────────────────────────────────
slide(6, "원인 C1과 다음 단계", "검사를 넓혀도 C1은 파라미터만 바꿔 다시 나옴 → 구조를 바꿔야 함")
tbl = T([["회차", "C1이 나온 파라미터", "무엇을 사양으로 읽었나"],
         ["1회차", "드롭아웃", "지운 표 자리에 다른 표 칸 숫자로 행을 지어냄"],
         ["2회차", "입력 전압 · 최소 on-time", "13쪽 설계 예시 '2.5~3.3 V', 최소 off-time·동작 on-time"],
         ["3회차", "입력 전압 · 출력 전압", "출력 전압 행·UVLO 행, 1쪽 그래프 조건 'VOUT = 5 V'"]],
        [W * 0.08, W * 0.17, W * 0.30])
left = [tbl, Spacer(1, 5 * mm),
        *B(["2회차 뒤 넣은 cel(사양 값은 표 칸에)·nam(값은 그 이름 행에)은 <b>3회차 58문항의 판정을 하나도 바꾸지 못함</b>",
            "원인 하나를 파라미터 하나씩 막는 방식은 끝나지 않음"])]
cmp_ = T([["지금", "제안(구조 변경)"],
          ["LLM이 값만 냄", "LLM이 <b>모든 값에 근거 줄</b>(읽은 원문 한 줄)을 함께 냄"],
          ["파라미터마다 따로 만든 검사가 '어디서 왔는지' 짐작(hdr · cel · nam)",
           "<b>코드가 그 줄에 파라미터 이름</b>('Input voltage', 'Minimum on-time')이 있는지 확인, 없으면 버림"],
          ["새 파라미터에서 새 원인이 나오면 또 검사 추가", "모든 파라미터가 <b>같은 확인 하나</b>를 거침"]],
         [W * 0.18, W * 0.20])
right = [cmp_, Spacer(1, 4 * mm),
         Paragraph("홀드아웃을 모두 썼으므로 이번 범위에서는 하지 않음. 효과는 새 홀드아웃으로만 확인할 수 있음.", note)]
story.append(cols(left, right, W * 0.57))

# ── 7~9. 데모 ───────────────────────────────────────
slide(7, "데모", "먼저 밝힐 것: 이 화면은 저장된 추출 결과를 다시 보여주는 방식")
story.append(boxed(Paragraph("<b>저장된 추출 결과 + 실시간 판정.</b> 최종 구성 nam이 평가 때 데이터시트에서 뽑아 둔 행 목록을 읽고, "
                             "판정은 코드가 그 자리에서 다시 계산함. LLM을 새로 부르지 않으며, 평가 문항 483개의 화면 판정이 결과 파일과 모두 같음"
                             "(평가 숫자 그대로). <b>새 부품은 검색·추출 단계(Ollama)를 한 번 거쳐야 화면에 나타남</b>(이번 화면에는 그 경로를 "
                             "넣지 않음).", body), W))
story.append(Spacer(1, 4 * mm))
story.append(Paragraph("<b>시연 순서</b>", body))
story.append(T([["순서", "주소 · 조작", "보여 줄 것"],
                ["1", "?q=Q004 TLV755P(DYD), 4 → 1 V, 0.289 A, 40 °C",
                 "열 <b>경계</b>(TJ 120.2 °C, TJ max 125). 항목마다 데이터시트 값 · 근거 쪽 · 계산식 · 여유"],
                ["2", "같은 화면에서 IOUT만 0.289 → 0.32 A로 바꿈",
                 "<b>바로 다시 판정</b>: TJ 128.8 °C, 열 실패로 <b>부적합</b>(추출은 그대로, 계산만 다시)"],
                ["3", "?q=Q141 HBL795P(DYD), 값을 지운 가상 부품",
                 "<b>판정 불가</b>: 확인되지 않은 값(열저항 JEDEC)과 확인할 쪽(1·5·18·20쪽). 값을 추측해 채우지 않음"],
                ["4", "?q=S012 LP5907(YKM), 제품군 산업용",
                 "데이터시트 기준 <b>경계</b>(드롭아웃 여유 23 mV), 사내 기준(여유 100 mV 이상)으로는 <b>부적합</b>. 규칙 근거 쪽 표시"],
                ["5", "(말로) 새 부품", "새 부품은 검색·추출 단계(Ollama)를 거쳐야 함을 한 줄로 밝힘"]],
               [W * 0.06, W * 0.36, W * 0.58], center=(0,)))

slide(8, "데모", "조건만 바꾸면 바로 다시 판정 / 데이터시트와 사내 기준을 나눠 판정")
img = Image(str(IMG / "app_S012.png"), width=128 * mm * 1500 / 1340, height=128 * mm)
right = B(["이미 추출한 부품은 VIN · VOUT · IOUT · TA · 제품군을 바꾸면 판정표와 종합 판정이 <b>바로 다시 계산됨</b>",
           "항목마다 <b>데이터시트 값 · 근거 쪽 · 계산식 · 여유</b>",
           "예(그림): LP5907(YKM), 3.52 → 3.3 V, 125 mA, 70 °C. 드롭아웃 여유 23 mV로 데이터시트 기준 <b>경계</b>, "
           "산업용 사내 기준(여유 100 mV 이상)으로는 <b>부적합</b>",
           "사내 규칙은 현행 개정판 → 제품군 → 공통 순으로 코드가 고르고 근거 쪽을 함께 보여 줌"],
         ParagraphStyle("b3", parent=bullet, fontSize=12, leading=18))
story.append(cols(img, right, 128 * mm * 1500 / 1340 + 2 * mm))

slide(9, "데모", "판정 불가일 때: 확인되지 않은 값과 확인할 쪽을 보여 줌")
img = Image(str(IMG / "app_Q141.png"), width=128 * mm * 1500 / 1127, height=128 * mm)
right = B(["값을 지운 가상 부품 HBL795P(DYD): 열저항(JEDEC)을 확인하지 못함",
           "<b>값을 추측해 채우지 않고</b> 판정 불가. 정답도 판정 불가",
           "그 파라미터 이름이 나오는 쪽(1·5·18·20쪽)과 시스템이 실제로 읽은 쪽을 함께 보여 줘서, 사람이 어디를 열어 보면 되는지 알려 줌",
           "근거 쪽은 원문 그림으로 바로 열어 볼 수 있음"],
         ParagraphStyle("b4", parent=bullet, fontSize=12, leading=18))
story.append(cols(img, right, 128 * mm * 1500 / 1127 + 2 * mm))

# ── 9. 정리 ─────────────────────────────────────────
slide(10, "정리", "무엇을 보였고, 무엇이 남았나")
story += B(["<b>효과:</b> 같은 로컬 모델의 빈손 대비 정답 2배 이상, 위험한 오답 1/5 이하. 처음 보는 부품에서도 유지됨",
            "<b>안전:</b> 틀린 '적합' 0(최근 2회 홀드아웃). 남은 위험한 오답은 모두 '판정 불가 → 부적합'(보수적 방향)",
            "<b>정직한 숫자:</b> 합격선을 먼저 등록하고 세 번 한 번씩 실행해 세 번 모두 불합격. 개발 74~76% → 새 부품 60~63%. "
            "새 부품에서 기대할 성능은 <b>정답 약 60%</b>",
            "<b>다음 단계:</b> 검사를 넓히지 않고, 모든 값에 근거 줄을 내게 하고 코드가 파라미터 이름을 확인하는 구조로 바꿈",
            "<b>서비스:</b> 동결된 엔진 위의 Streamlit 화면(판정표·근거 쪽·판정 불가 안내). 저장된 추출 결과 + 실시간 판정이며, "
            "새 부품은 검색·추출 단계(Ollama)를 거쳐야 함"])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 9)
    canvas.setFillColor(GRAY)
    canvas.drawRightString(PAGE[0] - MARGIN, 8 * mm, "설계 검증 도우미 · 김승현")
    canvas.setStrokeColor(ACCENT)
    canvas.setLineWidth(3)
    canvas.line(0, PAGE[1] - 2, PAGE[0], PAGE[1] - 2)
    canvas.restoreState()


SimpleDocTemplate(OUT, pagesize=PAGE, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=12 * mm, bottomMargin=12 * mm,
                  title="설계 검증 도우미 발표 자료", author="김승현").build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
