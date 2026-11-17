"""발표 자료(16:9) — 기획 확인(문제가 분명한지, GPT와 무엇이 다른지) · 동작 확인(핵심 흐름이 끝까지 돌아가는지)
sys.argv[1]: 출력 PDF
  내용과 숫자는 docs/기획_동작_확인_김승현.pdf(build_check_pdf.py, 2026-11-17 실행 결과)와 같음. 양식은 build_presentation_pdf.py와 같음
"""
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
TAG_BG = {"분명함": "#e3edf9", "통과": "#e3edf9", "같음": "#e3edf9", "부분": "#fbf0dc", "확인 안 됨": "#f8e1e1",
          "GPT 우세": "#f8e1e1", "도구 우세": "#e3edf9"}

PAGE = (338.67 * mm, 190.5 * mm)   # 16:9
MARGIN = 16 * mm
W = PAGE[0] - 2 * MARGIN

base = ParagraphStyle("base", fontName="Malgun", fontSize=13, leading=20, textColor=INK, wordWrap="CJK")
kicker = ParagraphStyle("kicker", parent=base, fontSize=11, leading=15, textColor=ACCENT, fontName="MalgunBd")
title = ParagraphStyle("title", parent=base, fontName="MalgunBd", fontSize=22, leading=30, spaceAfter=10)
big = ParagraphStyle("big", parent=base, fontName="MalgunBd", fontSize=30, leading=40)
body = ParagraphStyle("body", parent=base, spaceAfter=6)
bullet = ParagraphStyle("bullet", parent=base, leftIndent=18, bulletIndent=4, spaceAfter=7)
small = ParagraphStyle("small", parent=bullet, fontSize=12, leading=18)
note = ParagraphStyle("note", parent=base, fontSize=10.5, leading=15, textColor=GRAY)
cell = ParagraphStyle("cell", parent=base, fontSize=11, leading=15)
cellc = ParagraphStyle("cellc", parent=cell, alignment=1)
cellcb = ParagraphStyle("cellcb", parent=cellc, fontName="MalgunBd")
headc = ParagraphStyle("headc", parent=cell, fontName="MalgunBd", alignment=1)

story = []
TOTAL = 9


def slide(n, part, head):
    if story:
        story.append(PageBreak())
    story.append(Paragraph(f"{n} / {TOTAL} · {part}", kicker))
    story.append(Paragraph(head, title))


def B(items, style=bullet):
    return [Paragraph(t, style, bulletText="·") for t in items]


def T(rows, widths, center=(), tag_col=None):
    data = [[Paragraph(c, headc) for c in rows[0]]]
    style = []
    for ri, r in enumerate(rows[1:], 1):
        data.append([Paragraph(c, cellcb if i == tag_col else (cellc if i in center else cell)) for i, c in enumerate(r)])
        if tag_col is not None and r[tag_col] in TAG_BG:
            style.append(("BACKGROUND", (tag_col, ri), (tag_col, ri), colors.HexColor(TAG_BG[r[tag_col]])))
    t = Table(data, colWidths=widths)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), HEAD_BG), ("GRID", (0, 0), (-1, -1), 0.5, GRID),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4), *style]))
    return t


def boxed(flow, width, bg=OK_BG, line=INK):
    t = Table([[flow]], colWidths=[width])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, line), ("BACKGROUND", (0, 0), (-1, -1), bg),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def cols(left, right, wl, gap=8 * mm):
    return Table([[left, right]], colWidths=[wl, W - wl - gap], style=[("VALIGN", (0, 0), (-1, -1), "TOP"),
                                                                       ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                                                       ("RIGHTPADDING", (0, 0), (0, 0), gap)])


def flow(steps, width=W):
    t = Table([[Paragraph(s, cellc) for s in steps]], colWidths=[width / len(steps)] * len(steps))
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, INK), ("INNERGRID", (0, 0), (-1, -1), 0.8, INK),
                           ("BACKGROUND", (1, 0), (2, 0), OK_BG), ("BACKGROUND", (3, 0), (4, 0), HEAD_BG),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 7),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return t


def bars(groups, series, names, width, height, top=100, fills=(LIGHT, ACCENT)):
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
    c.barLabelFormat = "%.1f"
    c.barLabels.fontName, c.barLabels.fontSize, c.barLabels.nudge = "MalgunBd", 9.5, 7
    d.add(c)
    x = 34
    for f, nm in zip(fills, names):   # 범례
        d.add(String(x + 14, height - 16, nm, fontName="Malgun", fontSize=10.5))
        d.add(Rect(x, height - 18, 10, 10, fillColor=f, strokeColor=None))
        x += 16 + pdfmetrics.stringWidth(nm, "Malgun", 10.5) + 18
    return d


# ── 1. 표지 ──────────────────────────────────────────
story.append(Spacer(1, 24 * mm))
story.append(Paragraph("사내용 전원 IC 설계 검증 도우미", big))
story.append(Spacer(1, 3 * mm))
story.append(Paragraph("기획 확인(문제가 분명한가, GPT와 무엇이 다른가) · 동작 확인(핵심 흐름이 끝까지 돌아가는가)",
                       ParagraphStyle("sub", parent=base, fontSize=15, leading=23, textColor=GRAY)))
story.append(Spacer(1, 12 * mm))
story.append(boxed(Paragraph("<b>한 줄 요약:</b> 공개 부품은 웹검색 GPT가 더 잘 맞힌다. 이 도구는 <b>GPT를 쓸 수 없는 곳</b>(사내 문서·사내 기준·"
                             "값이 없는 문서)에서 작은 로컬 모델을 믿을 수 있게 만든다. 핵심 흐름 7단계를 오늘 직접 실행했고 모두 통과했다.",
                             body), W * 0.84))
story.append(Spacer(1, 14 * mm))
story.append(Paragraph("김승현 · 부트캠프 2차 개인 프로젝트 · 2026-11-17 · qwen2.5:14b + bge-m3 (RTX 3060, 완전 로컬)", note))

# ── 2. 문제 ──────────────────────────────────────────
slide(2, "기획 확인 ① 문제", "'이 부품을 이 조건에서 써도 되나'를 확인하는 일은 어렵고 틀리기 쉬움")
left = B(["설계 조건(입력·출력 전압, 전류, 주변 온도, 패키지)에 맞는 값 4~6개를 데이터시트 30~50쪽의 <b>조건에 맞는 행</b>에서 찾아 계산해야 함",
          "값 하나만 틀려도 판정이 뒤집힘: TLV755P는 패키지만 바뀌어도 열저항 231.1 → 92.5 °C/W, 접합 온도 <b>174 °C(사용 불가) → 112 °C(사용 가능)</b>",
          "보안 때문에 사내 문서·개발 중인 설계 조건을 <b>외부 AI에 보낼 수 없는</b> 회사가 많음 → 사내 PC의 작은 모델을 써야 함",
          "회사는 데이터시트보다 엄격한 <b>사내 디레이팅 기준</b>으로 승인함. 이 기준은 사내 문서에만 있음"])
right = [boxed(Paragraph("<b>누가 쓰나</b><br/>부품 선정·설계 검토를 하는 회로 설계자<br/><br/><b>무엇을 내나</b><br/>적합 / 경계 / 부적합 / 판정 불가<br/>"
                         "+ 항목별 판정표(값 · 근거 쪽 · 계산식 · 여유)<br/>+ 데이터시트 기준과 사내 기준을 따로", body), W * 0.36)]
story.append(cols(left, right, W * 0.58))

# ── 3. 문제 정의 점검 ───────────────────────────────────
slide(3, "기획 확인 ② 문제 정의 점검", "문제·판정 규칙·성공 기준은 분명함. 실제 사용자 확인은 하지 않음")
story.append(T([["점검 항목", "이 프로젝트", "평가"],
                ["입력 · 출력", "부품 · 패키지 · VIN · VOUT · IOUT · TA(+ 제품군) → 4가지 판정 + 항목별 판정표", "분명함"],
                ["판단 기준", "판정 규칙을 공식으로 고정(드롭아웃 여유, 접합 온도, 최소 on-time, 최대 듀티, 경계 구간), 값이 없을 때의 처리도 표로 고정", "분명함"],
                ["범위", "LDO와 벅 컨버터. 벅의 열 판정은 제외(요청하면 판정 불가)", "분명함"],
                ["성공 기준", "정답을 코드가 계산 → 576문항 자동 채점. 홀드아웃 합격선을 열기 전에 등록", "분명함"],
                ["가장 위험한 실패", "쓰면 안 되는 부품을 '적합'이라고 하는 것 → 원칙: 정확도보다 안전", "분명함"],
                ["실제 사용자 확인", "설계자에게 써 보게 하거나 인터뷰한 기록은 없음", "확인 안 됨"],
                ["문서 범위", "공개 원본 20개가 모두 TI. 다른 제조사 표 형식은 모름", "부분"]],
               [W * 0.17, W * 0.68, W * 0.15], tag_col=2))

# ── 4. GPT 비교: 공개 부품 ──────────────────────────────
slide(4, "기획 확인 ③ GPT와 비교", "공개 부품이고 웹을 쓸 수 있으면, 웹검색 큰 GPT가 가장 잘 맞힘")
tbl = T([["구성 (공개 TI 부품 판정 10문항 × 2회)", "판정 일치", "실패 이유 일치"],
         ["GPT 빈손 (gpt-4o-mini)", "12 / 20", "6 / 20"],
         ["GPT 빈손 (gpt-5.5)", "14 / 20", "14 / 20"],
         ["GPT 웹검색 (gpt-4o-mini)", "5 / 20", "6 / 20"],
         ["GPT 웹검색 (gpt-5.5)", "<b>20 / 20</b>", "19 / 20"],
         ["RAG + LLM 계산 (gpt-4o-mini)", "7 / 20", "6 / 20"],
         ["RAG + 코드 계산 (같은 검색, gpt-4o-mini)", "14 / 20", "12 / 20"],
         ["<b>이 도구 방식</b>(RAG + 코드 판정, 같은 gpt-4o-mini)", "<b>18 / 20</b>", "<b>20 / 20</b>"]],
        [W * 0.34, W * 0.11, W * 0.12], center=(1, 2))
right = B(["처음 가설 '웹검색 GPT도 판정은 틀린다'는 <b>기각됨</b>",
           "그래서 대상을 <b>외부 AI를 쓸 수 없는 환경</b>으로 바꿈",
           "같은 검색·같은 작은 모델에서 계산만 코드로 넘겨도 7 → 14, 표 열 표시와 바로잡기를 더해 18: LLM은 값만, 계산·판정은 코드라는 설계의 근거",
           "오늘 파일럿을 다시 채점해 같은 숫자를 확인함"], small)
story.append(cols(tbl, right, W * 0.59))

# ── 5. GPT를 쓸 수 없는 환경 ─────────────────────────────
slide(5, "기획 확인 ④ GPT를 쓸 수 없는 환경", "근거와 코드 판정을 붙이면 정답 2배 이상, 지어낸 판정은 거의 사라짐")
chart = bars(["개발 293", "사내 기준 32", "새 부품 holdout2", "새 부품 holdout3"],
             [[28.3, 25.0, 27.2, 10.3], [74.1, 71.9, 63.0, 60.3]], ["빈손(같은 qwen2.5:14b, 검색 없음)", "이 도구"],
             W * 0.55, 108 * mm)
right = [Paragraph("정답률(%). 아래는 위험한 오답 수", note), Spacer(1, 2 * mm),
         T([["문항", "빈손", "이 도구"], ["개발 293", "154", "3"], ["사내 기준 32", "24", "0"],
            ["holdout2 92", "52", "10"], ["holdout3 58", "40", "5"]], [W * 0.14, W * 0.08, W * 0.08], center=(1, 2)),
         Spacer(1, 4 * mm),
         *B(["값을 지운 문서 40개: 빈손은 <b>36개를 지어내 판정</b>, 이 도구는 40개 모두 판정 불가로 정답",
             "사내 기준은 GPT가 알 수 없음(웹에 없음)"], small)]
story.append(cols(chart, right, W * 0.57))

# ── 6. 기능 비교 ─────────────────────────────────────
slide(6, "기획 확인 ⑤ 무엇이 다른가", "GPT를 쓸 수 없는 곳에서 작은 모델을 믿게 만드는 구조")
story.append(T([["비교 항목", "GPT", "이 도구", "평가"],
                ["공개 부품 정답률", "웹검색 큰 모델 20/20", "파일럿 18/20, 새 부품 약 60%", "GPT 우세"],
                ["미공개 문서 · 설계 조건", "외부 서버로 보내야 함", "모두 로컬 PC 안에서 처리", "도구 우세"],
                ["사내 디레이팅 기준", "모름(빈손 8/32, 위험 24)", "기준서 검색 + 코드 판정 23/32, 위험 0", "도구 우세"],
                ["값이 문서에 없을 때", "지어내 판정하는 경향", "판정 불가 + 확인할 쪽 안내", "도구 우세"],
                ["계산 · 근거", "모델이 계산, 출처가 틀릴 수 있음", "코드가 계산, 값 · 근거 쪽 · 계산식 · 여유 표시", "도구 우세"],
                ["품질 측정", "사람이 읽고 판단", "576문항 자동 채점, 설정마다 재측정", "도구 우세"],
                ["대화 · 새 부품 대응", "자연어, 문서 올리면 바로", "조건 칸 입력, 새 부품은 추출 단계를 거쳐야 함", "GPT 우세"]],
               [W * 0.19, W * 0.27, W * 0.42, W * 0.12], tag_col=3))

# ── 7. 동작 확인 ─────────────────────────────────────
slide(7, "동작 확인 ① 핵심 흐름 7단계", "오늘 데스크탑에서 직접 실행: 7단계 모두 통과")
story.append(flow(["설계 조건", "검색<br/>(bge-m3)", "행 목록 추출<br/>(qwen2.5:14b)", "근거 대조 검사<br/>(코드)", "행 선택·계산·판정<br/>(코드)",
                   "판정표 · 화면"]))
story.append(Spacer(1, 3 * mm))
story.append(T([["#", "확인한 것", "결과", "판정"],
                ["1·2", "판정 엔진 단위 테스트, 데이터·생성기 시험", "모든 테스트 통과", "통과"],
                ["3", "파일럿 재채점", "18/20 (기대값과 같음)", "통과"],
                ["4", "개발 293 + 사내 32 전체 경로 재채점(캐시)", "71초, 새 호출 0, 정답 217 · 위험 3 · 사내 23/32. 결과 파일 4개가 원본과 바이트 단위로 같음", "같음"],
                ["5", "화면 판정 = 평가 결과", "483문항 모두 같음", "통과"],
                ["6", "화면 시나리오", "Q004 경계 → IOUT 0.32 A로 부적합, Q141 판정 불가, S012 사내 부적합", "통과"],
                ["7", "<b>캐시 없이 Ollama 실시간</b>", "Q004 경계(68초), Q141 판정 불가(59초). 정답과 같음, 비용 0", "통과"]],
               [W * 0.05, W * 0.33, W * 0.52, W * 0.10], center=(0,), tag_col=3))

# ── 8. 실시간과 화면 ──────────────────────────────────
slide(8, "동작 확인 ② 실시간 실행과 화면", "새로 부른 모델도 정답과 같은 판정, 화면은 조건을 바꾸면 바로 다시 판정")
img = Image(str(IMG / "app_Q004.png"), width=W * 0.55, height=W * 0.55 * 829 / 1500)
right = [T([["실시간 1회", "Q004 TLV755P(DYD)", "Q141 HBL795P(DYD)"],
            ["판정", "<b>경계</b>(열, TJ 120.2 °C)", "<b>판정 불가</b>(열저항 없음)"],
            ["정답", "경계", "판정 불가"],
            ["호출", "임베딩 54 · 추출 3", "임베딩 54 · 추출 3"],
            ["시간", "68초", "59초"]], [W * 0.09, W * 0.14, W * 0.14], center=(1, 2)),
         Spacer(1, 4 * mm),
         *B(["화면(왼쪽)은 저장된 추출 결과를 다시 보여주고 <b>판정은 실시간 계산</b>. 같은 부품은 조건을 바꾸면 즉시",
             "로컬 GPU는 temperature 0이어도 조금씩 달라, 두 문항이 같았다고 모든 문항이 매번 같지는 않음"], small)]
story.append(cols(img, right, W * 0.55 + 2 * mm, gap=6 * mm))

# ── 9. 한계와 다음 ───────────────────────────────────
slide(9, "동작 확인 ③ 끝까지 가지 않는 곳", "알고 있는 한계와 다음 단계")
left = [Paragraph("<b>한계</b>", body),
        *B(["화면에서 새 PDF를 올려 바로 추출하는 경로 없음(실시간 경로는 평가 스크립트에만)",
            "자연어 질문 해석·되묻기 없음(조건 칸 입력)",
            "새 부품 정답률 약 60%(세 홀드아웃 모두 사전 등록 합격선 미달). 놓친 문항은 대부분 판정 불가로 물러섬",
            "새 부품을 처음 처리하는 데 약 1분(같은 부품의 조건 변경은 즉시)",
            "실제 설계자 사용 확인은 하지 않음"], small)]
right = [Paragraph("<b>다음 단계(개선 방안 문서)</b>", body),
         *B(["표 칸 파서 보강(각주 칸 '71.2(3)' 등): 비용이 가장 작음",
             "드롭아웃 표를 블록 단위로 추출: 개발 포기 66개 중 57개가 드롭아웃",
             "출처 확인은 이름이 아니라 <b>표 행의 첫 칸 기호</b>로(이름 사전 방식은 사전 확인에서 중단)",
             "화면에 새 부품 추출 경로(평가와 같은 함수)"], small)]
story.append(cols(left, right, W * 0.5))
story.append(Spacer(1, 6 * mm))
story.append(boxed(Paragraph("<b>정리:</b> 문제는 분명하고, GPT와의 차이는 '정답률'이 아니라 <b>쓸 수 있는 환경과 믿을 수 있는 구조</b>다. "
                             "핵심 흐름은 끝까지 돌고, 보고한 숫자는 그대로 재현된다.", body), W))


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 9)
    canvas.setFillColor(GRAY)
    canvas.drawRightString(PAGE[0] - MARGIN, 8 * mm, "설계 검증 도우미 · 기획·동작 확인 · 김승현")
    canvas.setStrokeColor(ACCENT)
    canvas.setLineWidth(3)
    canvas.line(0, PAGE[1] - 2, PAGE[0], PAGE[1] - 2)
    canvas.restoreState()


SimpleDocTemplate(OUT, pagesize=PAGE, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=12 * mm, bottomMargin=12 * mm,
                  title="설계 검증 도우미 기획·동작 확인", author="김승현").build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
