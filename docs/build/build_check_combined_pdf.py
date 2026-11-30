"""기획·동작 확인 통합 문서(A4): build_check_pdf.py(문서 5쪽)와 build_check_slides_pdf.py(발표 9장)를 하나로 합침
  문서 내용 전체 + 발표 자료에만 있던 것(표지 요약, 빈손 대비 정답률 그래프, 'RAG + 코드 계산' 행, 실시간 결과 표·화면 캡처,
  다음 단계, 마지막 정리). 두 원본 스크립트와 PDF는 그대로 둠
sys.argv[1]: 출력 PDF
  동작 확인 숫자는 2026-11-17 데스크탑(main 7e775a8)에서 직접 실행한 결과. GPT 비교는 run_pilot.py 재채점(부록 B 파일럿)과
  out/virtual_run 결과 파일(빈손 = 같은 qwen2.5:14b, 검색 없음)에서 옮김
"""
import sys
from pathlib import Path

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, Rect, String

from reportlab.lib import colors
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import CondPageBreak, Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = sys.argv[1]
IMG = Path(__file__).resolve().parent / "img"

pdfmetrics.registerFont(TTFont("Malgun", r"C:\Windows\Fonts\malgun.ttf"))
pdfmetrics.registerFont(TTFont("MalgunBd", r"C:\Windows\Fonts\malgunbd.ttf"))
for b, i in [(0, 0), (1, 0), (0, 1), (1, 1)]:
    addMapping("Malgun", b, i, "MalgunBd" if b else "Malgun")

INK = colors.HexColor("#111111")
GRAY = colors.HexColor("#555555")
HEAD_BG = colors.HexColor("#e7e7e7")
GRID = colors.HexColor("#8c8c8c")
BOX_BG = colors.HexColor("#f6f6f6")
LIGHT = colors.HexColor("#b9b9b9")
ACCENT = colors.HexColor("#2f5d8a")
TAG_BG = {"분명함": "#e3edf9", "통과": "#e3edf9", "같음": "#e3edf9", "부분": "#fbf0dc", "확인 안 됨": "#f8e1e1",
          "없음": "#f8e1e1", "GPT 우세": "#f8e1e1", "도구 우세": "#e3edf9", "비슷함": "#eeeeee"}

base = ParagraphStyle("base", fontName="Malgun", fontSize=9.6, leading=16.5, textColor=INK, wordWrap="CJK")
title = ParagraphStyle("title", parent=base, fontName="MalgunBd", fontSize=14, leading=21, spaceAfter=4)
h1 = ParagraphStyle("h1", parent=base, fontName="MalgunBd", fontSize=11.5, leading=18, spaceBefore=13, spaceAfter=5,
                    keepWithNext=1)
h2 = ParagraphStyle("h2", parent=base, fontName="MalgunBd", fontSize=10, leading=16, spaceBefore=7, spaceAfter=3,
                    keepWithNext=1)
body = ParagraphStyle("body", parent=base, spaceAfter=4)
bullet = ParagraphStyle("bullet", parent=base, leftIndent=24, bulletIndent=9, spaceAfter=2)
note = ParagraphStyle("note", parent=base, fontSize=8.6, leading=14, textColor=GRAY, spaceAfter=4)
cell = ParagraphStyle("cell", parent=base, fontSize=8.6, leading=13.3)
cellc = ParagraphStyle("cellc", parent=cell, alignment=1)
cellcb = ParagraphStyle("cellcb", parent=cellc, fontName="MalgunBd")
headc = ParagraphStyle("headc", parent=cell, fontName="MalgunBd", alignment=1)
mono = ParagraphStyle("mono", parent=cell, fontSize=7.8, leading=11.5)   # 경로에 한글이 있어 고정폭 글꼴(Courier)은 쓰지 않음

W = A4[0] - 2 * 22 * mm
story = []


def P(t, s=body):
    story.append(Paragraph(t, s))


def B(items):
    for t in items:
        story.append(Paragraph(t, bullet, bulletText="·"))


def T(rows, widths, center=(), tag_col=None, mono_col=None):
    data = [[Paragraph(c, headc) for c in rows[0]]]
    style = []
    for ri, r in enumerate(rows[1:], 1):
        data.append([Paragraph(c, cellcb if i == tag_col else mono if i == mono_col else (cellc if i in center else cell))
                     for i, c in enumerate(r)])
        if tag_col is not None and r[tag_col] in TAG_BG:
            style.append(("BACKGROUND", (tag_col, ri), (tag_col, ri), colors.HexColor(TAG_BG[r[tag_col]])))
    t = Table(data, colWidths=[W * w for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), HEAD_BG), ("GRID", (0, 0), (-1, -1), 0.5, GRID),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 4),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 4), *style]))
    story.append(t)
    story.append(Spacer(1, 5))


def box(lines):
    t = Table([[Paragraph(x, body)] for x in lines], colWidths=[W])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, INK), ("BACKGROUND", (0, 0), (-1, -1), BOX_BG),
                           ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.append(t)
    story.append(Spacer(1, 6))


def flow(steps):
    """처리 흐름 상자 한 줄"""
    t = Table([[Paragraph(s, cellc) for s in steps]], colWidths=[W / len(steps)] * len(steps))
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, INK), ("INNERGRID", (0, 0), (-1, -1), 0.8, INK),
                           ("BACKGROUND", (0, 0), (-1, -1), BOX_BG), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.append(t)
    story.append(Spacer(1, 6))


def bars(groups, series, names, width, height, top=100, fills=(LIGHT, ACCENT)):
    d = Drawing(width, height)
    c = VerticalBarChart()
    c.x, c.y, c.width, c.height = 30, 22, width - 40, height - 50
    c.data = series
    c.categoryAxis.categoryNames = groups
    c.categoryAxis.labels.fontName, c.categoryAxis.labels.fontSize = "Malgun", 8.6
    c.valueAxis.valueMin, c.valueAxis.valueMax, c.valueAxis.valueStep = 0, top, top // 4
    c.valueAxis.labels.fontName, c.valueAxis.labels.fontSize = "Malgun", 8
    c.groupSpacing, c.barSpacing = 14, 2
    for i, f in enumerate(fills):
        c.bars[i].fillColor, c.bars[i].strokeColor = f, None
    c.barLabelFormat = "%.1f"
    c.barLabels.fontName, c.barLabels.fontSize, c.barLabels.nudge = "MalgunBd", 8, 6
    d.add(c)
    x = 30
    for f, nm in zip(fills, names):   # 범례
        d.add(String(x + 13, height - 13, nm, fontName="Malgun", fontSize=8.6))
        d.add(Rect(x, height - 14, 9, 9, fillColor=f, strokeColor=None))
        x += 15 + pdfmetrics.stringWidth(nm, "Malgun", 8.6) + 16
    return d


# ── 머리 ────────────────────────────────────────────
P("사내용 전원 IC 설계 검증 도우미 — 기획 확인 · 동작 확인 (통합본)", title)
P("2026-11-17 기준. ① <b>기획 확인</b>: 해결하려는 문제가 분명한지, 그리고 GPT(ChatGPT 같은 범용 모델)와 무엇이 다른지를 실제 비교 "
  "숫자로 본다. ② <b>동작 확인</b>: 조건 입력부터 판정표·화면까지 핵심 흐름이 끝까지 돌아가는지를 이날 데스크탑에서 직접 실행해 본 "
  "결과로 적는다(main 7e775a8, RTX 3060, qwen2.5:14b + bge-m3). 이 통합본은 같은 날 만든 확인 문서(5쪽)와 발표 자료(9장)를 "
  "하나로 합친 것이다.")
P("<b>한 줄 요약:</b> 공개 부품은 웹검색 GPT가 더 잘 맞힌다. 이 도구는 <b>GPT를 쓸 수 없는 곳</b>(사내 문서·사내 기준·값이 없는 문서)에서 "
  "작은 로컬 모델을 믿을 수 있게 만든다. 핵심 흐름 7단계를 직접 실행했고 모두 통과했다.")

P("한눈에 보기", h1)
box(["<b>기획:</b> 문제(조건에 맞는 데이터시트 행을 찾아 계산하는 일, 외부 AI를 못 쓰는 회사)와 판정 규칙·성공 기준은 분명하다. "
     "실제 설계자에게 써 보게 한 확인은 하지 않았다",
     "<b>GPT와의 차이:</b> 공개 부품은 웹검색 GPT가 더 잘 맞힌다(파일럿 20/20 vs 이 도구 18/20). 이 도구의 자리는 <b>외부로 보낼 수 없는 "
     "문서·사내 기준·값이 없는 문서</b>다. 같은 로컬 모델의 빈손 대비 개발 정답 83 → 217, 사내 기준 8 → 23/32, 처음 보는 부품 6 → 35. "
     "그리고 계산은 코드가 하고, 근거 쪽을 보여 주며, 값이 없으면 지어내지 않고 판정 불가로 물러선다",
     "<b>동작:</b> 7단계 모두 통과. 단위 테스트, 파일럿 18/20, 개발 293문항 재채점(새 호출 0, 정답 217, 결과 파일 4개가 원본과 바이트 단위로 "
     "같음), 화면 판정 483문항 일치, 화면 시나리오 4개, <b>캐시 없이 Ollama를 부른 실시간 2문항도 정답과 같음</b>(문항당 약 1분)",
     "<b>끝까지 안 가는 곳:</b> 화면에서 새 PDF를 올려 바로 추출하는 경로는 없다(실시간 경로는 평가 스크립트에만 있음). 새 부품 정답률은 약 60%"])

# ── 1. 기획 확인 ─────────────────────────────────────
P("1. 기획 확인 — 문제가 분명한가", h1)
P("해결하려는 문제", h2)
B(["회로 설계자는 부품을 고를 때 '이 조건(입력·출력 전압, 전류, 주변 온도, 패키지)에서 써도 되는가'를 확인해야 한다. 데이터시트 30~50쪽에 "
   "흩어진 값 4~6개(권장 동작 조건, 드롭아웃, 열저항, 최소 on-time 등)를 <b>조건에 맞는 행</b>에서 찾아 계산해야 한다",
   "값 하나만 틀려도 판정이 뒤집힌다. TLV755P는 패키지만 바뀌어도 열저항이 231.1 → 92.5 °C/W로 바뀌어 접합 온도가 174 °C(사용 불가) → "
   "112 °C(사용 가능)가 된다",
   "보안 때문에 사내 문서와 개발 중인 설계 조건을 외부 AI에 보낼 수 없는 회사가 많다. 그래서 사내 PC의 작은 모델을 써야 하는데, 작은 모델은 "
   "사양 값을 기억하지 못하고 표를 잘못 읽는다",
   "회사는 데이터시트 한계보다 엄격한 <b>사내 디레이팅 기준</b>으로 부품을 승인하며, 이 기준은 사내 문서에만 있다"])

P("문제 정의 점검", h2)
T([["점검 항목", "이 프로젝트", "평가"],
   ["누가 쓰나", "부품 선정·설계 검토를 하는 회로 설계자. LDO·벅의 개념은 아는 사람", "분명함"],
   ["입력", "부품 · 패키지 · VIN · VOUT · IOUT · TA (+ 사내 기준을 볼 제품군)", "분명함"],
   ["출력", "적합 / 경계 / 부적합 / 판정 불가 + 항목별 판정표(값 · 근거 쪽 · 계산식 · 여유)", "분명함"],
   ["판단 기준", "판정 규칙을 공식으로 고정(드롭아웃 여유, 접합 온도, 최소 on-time, 최대 듀티, 경계 구간). 값이 없을 때의 처리도 표로 고정(judge.POLICY)", "분명함"],
   ["범위", "LDO와 벅 컨버터. 벅의 열 판정은 효율 곡선이 필요해 제외(요청하면 판정 불가)", "분명함"],
   ["성공 기준", "정답을 코드가 계산하므로 사람 채점 없이 576문항 자동 채점. 홀드아웃 합격선을 열기 전에 등록", "분명함"],
   ["가장 위험한 실패", "쓰면 안 되는 부품을 '적합'이라고 하는 것. 원칙: 정확도보다 안전", "분명함"],
   ["실제 사용자 확인", "설계자에게 써 보게 하거나 인터뷰한 기록은 없음. 문제 설정은 데이터시트 분석과 공개 자료(설계 검토 도구 회사들)에 근거", "확인 안 됨"],
   ["문서 범위", "공개 원본 20개가 모두 TI. 다른 제조사 표 형식에서 같은 문제가 같은 정도로 생기는지는 모름", "부분"]],
  [0.17, 0.68, 0.15], tag_col=2)

# ── GPT와 무엇이 다른가 ─────────────────────────────────
story.append(CondPageBreak(60 * mm))
P("2. 기획 확인 — GPT와 무엇이 다른가", h1)
P("사전 파일럿: 공개 TI 부품 판정 10문항 × 2회 (2026-11-17 재채점으로 다시 확인)", h2)
T([["구성", "판정 일치", "실패 이유 일치", "뜻"],
   ["GPT 빈손 (gpt-4o-mini)", "12 / 20", "6 / 20", "판정은 우연히 맞아도 실패 이유를 지어냄"],
   ["GPT 빈손 (gpt-5.5)", "14 / 20", "14 / 20", "큰 모델도 패키지별 열저항·주변 온도 한계를 기억 못 함"],
   ["GPT 웹검색 (gpt-4o-mini)", "5 / 20", "6 / 20", "작은 모델은 웹검색을 켜도 나빠짐"],
   ["GPT 웹검색 (gpt-5.5)", "<b>20 / 20</b>", "19 / 20", "공개 부품이라 웹에서 원문을 찾음"],
   ["GPT 웹검색 (gpt-6.1-sol)", "16 / 16", "16 / 16", "거절한 문항 제외"],
   ["RAG + LLM 계산 (gpt-4o-mini)", "7 / 20", "6 / 20", "근거를 줘도 LLM이 계산하면 접합 온도를 지어냄"],
   ["RAG + 코드 계산 (같은 검색, gpt-4o-mini)", "14 / 20", "12 / 20", "같은 검색·같은 모델에서 계산만 코드로 넘겨도 7 → 14"],
   ["<b>이 도구 방식</b> (RAG + 코드 판정, gpt-4o-mini 대역)", "<b>18 / 20</b>", "<b>20 / 20</b>", "같은 작은 모델로 계산만 코드로 넘겨 크게 오름"]],
  [0.36, 0.13, 0.15, 0.36], center=(1, 2))
P("결론: <b>공개된 부품이고 외부 웹을 쓸 수 있다면 웹검색 큰 GPT가 가장 잘 맞힌다.</b> 처음 세운 가설('웹검색 GPT도 판정은 틀린다')은 "
  "이 파일럿에서 기각됐고, 그래서 대상을 외부 AI를 쓸 수 없는 환경으로 바꿨다. 계산만 코드로 넘겨 7 → 14, 표 열 표시와 "
  "바로잡기를 더해 18이 된 것이 'LLM은 값만, 계산·판정은 코드'라는 설계의 근거다.", note)

P("외부 AI를 쓸 수 없는 환경에서 (같은 로컬 모델 qwen2.5:14b, 빈손 = 검색 없음)", h2)
T([["문항", "빈손 정답", "이 도구(최종 구성) 정답", "빈손 위험한 오답", "이 도구 위험한 오답"],
   ["개발 293", "83 (28.3%)", "217 (74.1%)", "154", "3"],
   ["사내 기준 개발 32", "8", "23", "24", "0"],
   ["값을 지운 문서(개발 40)", "36개를 지어내 판정", "40 / 40", "-", "-"],
   ["처음 보는 부품 holdout2 92", "25 (27.2%)", "58 (63.0%)", "52", "10"],
   ["처음 보는 부품 holdout3 58", "6 (10.3%)", "35 (60.3%)", "40", "5"]],
  [0.27, 0.17, 0.20, 0.18, 0.18], center=(1, 2, 3, 4))
story.append(KeepTogether([
    bars(["개발 293", "사내 기준 32", "새 부품 holdout2", "새 부품 holdout3"],
         [[28.3, 25.0, 27.2, 10.3], [74.1, 71.9, 63.0, 60.3]], ["빈손(같은 qwen2.5:14b, 검색 없음)", "이 도구"],
         W, 62 * mm),
    Paragraph("정답률(%). 근거와 코드 판정을 붙이면 정답이 2배 이상이 되고, 지어낸 판정(위험한 오답)은 거의 사라진다. "
              "사내 기준은 웹에 없어 GPT가 알 수 없다.", note)]))

story.append(CondPageBreak(35 * mm))
P("기능 비교", ParagraphStyle("h2s", parent=h2, keepWithNext=0))   # 표가 쪽을 넘어 나뉘게
T([["비교 항목", "GPT (ChatGPT 등)", "이 도구", "평가"],
   ["공개 부품 정답률", "웹검색 큰 모델 20/20", "파일럿 18/20, 개발 74%, 새 부품 약 60%", "GPT 우세"],
   ["미공개 부품 문서·설계 조건", "외부 서버로 보내야 함(보안 정책상 불가한 회사가 많음)", "모두 로컬 PC 안에서 처리, 외부 전송 없음", "도구 우세"],
   ["사내 디레이팅 기준", "모름(웹에 없음). 빈손 사내 8/32, 위험 24", "기준서를 검색해 규칙을 고르고(현행판 → 제품군 → 공통) 코드로 판정, 23/32, 위험 0", "도구 우세"],
   ["값이 문서에 없을 때", "지어내 판정하는 경향(빈손이 40개 중 36개)", "지어내지 않고 판정 불가 + 확인할 쪽 안내(40/40)", "도구 우세"],
   ["계산", "모델이 계산(근거를 받아도 7/20)", "계산·행 선택·판정은 코드. 같은 입력이면 같은 답", "도구 우세"],
   ["근거", "출처를 붙여도 쪽·조건이 틀릴 수 있음", "항목마다 데이터시트 값 · 근거 쪽 · 계산식 · 여유", "도구 우세"],
   ["품질 측정", "사람이 답을 읽고 판단", "576문항 자동 채점, 모델·설정을 바꿀 때마다 재측정", "도구 우세"],
   ["대화·질문 해석", "자연어로 자유롭게", "조건 칸 입력만(자연어·되묻기 없음)", "GPT 우세"],
   ["새 부품 대응", "문서를 올리면 바로", "검색·추출 단계를 거쳐야 함(평가 스크립트), 화면에는 경로 없음", "GPT 우세"],
   ["비용", "API 사용료", "로컬 GPU, API 비용 0", "도구 우세"]],
  [0.18, 0.30, 0.40, 0.12], tag_col=3)
B(["한 줄 정리: 이 도구는 'GPT보다 똑똑한 판정기'가 아니다. <b>GPT를 쓸 수 없는 곳에서, 작은 로컬 모델을 믿을 수 있게 만드는 구조</b>"
   "(LLM은 행 목록만, 계산·판정은 코드, 모르면 판정 불가)와 그 효과를 숫자로 잰 방법이 차별점이다"])

# ── 3. 동작 확인 ─────────────────────────────────────
story.append(CondPageBreak(70 * mm))
P("3. 동작 확인 — 핵심 흐름이 끝까지 돌아가는가", h1)
P("핵심 흐름", h2)
flow(["설계 조건<br/>(부품·패키지·VIN·VOUT·IOUT·TA)", "검색<br/>(bge-m3, 검색어 3개 × 4쪽)", "행 목록 추출<br/>(qwen2.5:14b)",
      "근거 대조 검사<br/>(코드, 단계 nam까지)", "행 선택·계산·판정<br/>(코드, 데이터시트·사내)", "판정표 · 화면"])

P("실행 결과 (2026-11-17, 데스크탑, 같은 날 직접 실행)", h2)
T([["#", "확인한 것", "실행", "결과", "판정"],
   ["1", "판정 엔진 단위 테스트(판정 규칙·행 선택·바로잡기 함수)", "test_judge.py", "모든 테스트 통과", "통과"],
   ["2", "데이터·생성기 시험(정답 행이 PDF 쪽에 있음, 가상 부품 값 변경·검사)", "test_synthetic.py", "모든 테스트 통과", "통과"],
   ["3", "파일럿 재채점(기대값 18/20)", "run_pilot.py … --only none", "판정 18/20, 실패 이유 20/20", "통과"],
   ["4", "본 평가 개발 293 + 사내 32를 캐시로 다시 채점: 검색 → 추출(캐시) → 검사 → 판정 → 채점 전체 경로",
    "run_virtual.py --llm q14 --emb bge --cfg prow,hdr,cel,nam --internal",
    "71초, 새 호출 0. nam 정답 217 · 위험 3, 사내 23/32. 결과 파일 4개가 커밋된 원본과 바이트 단위로 같음", "같음"],
   ["5", "화면 판정이 평가 결과와 같은지", "check_app.py", "개발·holdout2 참고·holdout3·사내 483문항 모두 같음", "통과"],
   ["6", "화면 시나리오(Streamlit 테스트 모드)", "app.py ?q=…",
    "Q004 경계 → IOUT 0.32 A로 바꾸면 부적합, Q141 판정 불가, S012 데이터시트 경계 · 사내(산업용) 부적합. 첫 화면 약 2초, 이후 0.4초", "통과"],
   ["7", "<b>실시간 1회</b>: 캐시 없이 Ollama로 색인·검색·추출, 같은 검사·판정", "확인용 스크립트(평가 코드와 같은 함수를 같은 순서로 호출)",
    "Q004: 경계, 접합 온도 120.2 °C(정답 경계, 68초). Q141: 판정 불가, 열저항 없음(정답 판정 불가, 59초). 문항당 임베딩 54건 · 추출 3건, 비용 0", "통과"]],
  [0.04, 0.29, 0.22, 0.35, 0.10], center=(0,), tag_col=4)
B(["4번은 저장된 응답을 다시 쓰는 재채점이라 모델을 부르지 않지만, 검색·검사·판정·채점 코드는 모두 다시 돈다. 보고한 숫자가 그대로 "
   "재현된다는 확인이다",
   "7번은 모델을 실제로 부른 확인이다. 로컬 GPU는 temperature 0이어도 결과가 조금씩 달라(반복 측정에서 293문항 중 20개가 회차마다 바뀜), "
   "이번 두 문항이 같았다고 모든 문항이 매번 같지는 않다",
   "실행 중 기존 결과 파일·캐시·동결 태그는 바뀌지 않았다(실행 전 복사본과 비교, git 작업 트리 확인)"])

P("실시간 실행과 화면", h2)
T([["실시간 1회", "Q004 TLV755P(DYD)", "Q141 HBL795P(DYD)"],
   ["판정", "<b>경계</b>(열, TJ 120.2 °C)", "<b>판정 불가</b>(열저항 없음)"],
   ["정답", "경계", "판정 불가"],
   ["호출", "임베딩 54 · 추출 3", "임베딩 54 · 추출 3"],
   ["시간", "68초", "59초"]], [0.20, 0.40, 0.40], center=(1, 2))
story.append(KeepTogether([
    Image(str(IMG / "app_Q004.png"), width=W, height=W * 829 / 1500),
    Spacer(1, 2),
    Paragraph("화면(Q004). 저장된 추출 결과를 다시 보여주고 <b>판정은 실시간으로 계산</b>한다. 같은 부품은 조건을 바꾸면 즉시 다시 "
              "판정한다(IOUT 0.289 → 0.32 A면 TJ 120.2 → 128.8 °C, 경계 → 부적합).", note)]))

P("끝까지 가지 않는 곳 (알고 있는 한계)", h2)
T([["한계", "내용", "영향"],
   ["새 부품 화면 경로", "화면은 저장된 추출 결과를 다시 보여주고 판정만 실시간으로 계산한다. 새 PDF를 화면에 올려 추출하는 경로는 없다(실시간 경로는 평가 스크립트와 7번 확인 스크립트에만 있음)",
    "데모에서 이 점을 먼저 밝힘"],
   ["자연어 입력", "질문 문장을 조건 칸으로 바꾸는 단계와 되묻기는 만들지 않았다", "조건을 칸에 직접 입력"],
   ["정확도", "새 부품 정답률 약 60%(세 홀드아웃 모두 사전 등록 합격선 미달). 놓친 문항은 대부분 판정 불가로 물러섬", "틀린 '적합' 0(최근 2회)"],
   ["처리 시간", "새 부품 하나를 처음 처리하는 데 약 1분(색인 6~9초 + 추출 3건)", "같은 부품의 조건 변경은 즉시"],
   ["실행 환경", "Ollama 트레이 앱은 'Unable to init instance'로 실패, ollama serve를 직접 띄워야 함. 컨텍스트 8,192 필요", "재부팅 뒤 수동 시작"]],
  [0.17, 0.60, 0.23])

P("다음 단계 (개선 방안 문서)", h2)
B(["표 칸 파서 보강(각주 칸 '71.2(3)' 등): 비용이 가장 작음",
   "드롭아웃 표를 블록 단위로 추출: 개발 포기 66개 중 57개가 드롭아웃",
   "출처 확인은 이름이 아니라 <b>표 행의 첫 칸 기호</b>로(이름 사전 방식은 사전 확인에서 중단)",
   "화면에 새 부품 추출 경로(평가와 같은 함수)",
   "실제 설계자에게 써 보게 하는 확인"])
box(["<b>정리:</b> 문제는 분명하고, GPT와의 차이는 '정답률'이 아니라 <b>쓸 수 있는 환경과 믿을 수 있는 구조</b>다. "
     "핵심 흐름은 끝까지 돌고, 보고한 숫자는 그대로 재현된다."])

P("다시 확인하는 방법 (저장소 루트, Windows)", h2)
T([["순서", "명령"],
   ["1", "set PYTHONIOENCODING=utf-8 &amp; .venv\\Scripts\\python src\\cache_sync.py unpack"],
   ["2", "cd docs\\사전테스트\\판정파일럿 &amp; ..\\..\\..\\.venv\\Scripts\\python test_judge.py &amp; ..\\..\\..\\.venv\\Scripts\\python run_pilot.py ..\\..\\..\\data\\raw out --only none"],
   ["3", "cd src &amp; ..\\.venv\\Scripts\\python test_synthetic.py &amp; ..\\.venv\\Scripts\\python run_virtual.py --llm q14 --emb bge --cfg prow,hdr,cel,nam --internal"],
   ["4", ".venv\\Scripts\\python src\\check_app.py &amp; .venv\\Scripts\\streamlit run src\\app.py   (주소에 ?q=Q004)"]],
  [0.08, 0.92], center=(0,), mono_col=1)
P("3번은 구성 네 개를 모두 넣어야 기존 결과 파일과 같은 내용이 다시 써진다(구성 하나만 넣으면 그 파일에서 나머지 구성이 빠짐).", note)

P("이 문서의 빌드 스크립트: docs/build/build_check_combined_pdf.py. 원본은 build_check_pdf.py(문서)와 "
  "build_check_slides_pdf.py(발표 자료).", note)


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 8)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, str(doc.page))
    canvas.restoreState()


SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
                  title="기획·동작 확인 (통합본)", author="김승현").build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
