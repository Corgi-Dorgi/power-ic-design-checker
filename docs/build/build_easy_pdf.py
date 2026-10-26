"""설계 검증 도우미 — 비전공자용 설명 PDF"""
import sys

from reportlab.lib import colors
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = sys.argv[1]

pdfmetrics.registerFont(TTFont("Malgun", r"C:\Windows\Fonts\malgun.ttf"))
pdfmetrics.registerFont(TTFont("MalgunBd", r"C:\Windows\Fonts\malgunbd.ttf"))
for b, i in [(0, 0), (1, 0), (0, 1), (1, 1)]:
    addMapping("Malgun", b, i, "MalgunBd" if b else "Malgun")

INK = colors.HexColor("#111111")
GRAY = colors.HexColor("#555555")
HEAD_BG = colors.HexColor("#e7e7e7")
GRID = colors.HexColor("#8c8c8c")
OK_BG = colors.HexColor("#f1f1f1")

base = ParagraphStyle("base", fontName="Malgun", fontSize=9.4, leading=16, textColor=INK, wordWrap="CJK")
title = ParagraphStyle("title", parent=base, fontName="MalgunBd", fontSize=11.5, leading=18, spaceAfter=6)
h1 = ParagraphStyle("h1", parent=base, fontName="MalgunBd", fontSize=10.5, leading=17, spaceBefore=12, spaceAfter=5,
                    keepWithNext=1)
h2 = ParagraphStyle("h2", parent=base, fontName="MalgunBd", fontSize=9.6, leading=16, spaceBefore=8, spaceAfter=4,
                    keepWithNext=1)
body = ParagraphStyle("body", parent=base, spaceAfter=4)
bullet = ParagraphStyle("bullet", parent=base, leftIndent=24, bulletIndent=9, spaceAfter=2)
note = ParagraphStyle("note", parent=base, fontSize=8.6, leading=14, textColor=GRAY, spaceAfter=4)
cell = ParagraphStyle("cell", parent=base, fontSize=8.4, leading=13)
cellc = ParagraphStyle("cellc", parent=cell, alignment=1)
cellcb = ParagraphStyle("cellcb", parent=cellc, fontName="MalgunBd")
headc = ParagraphStyle("headc", parent=cell, fontName="MalgunBd", alignment=1)

W = A4[0] - 2 * 22 * mm
story = []


def P(t, s=body):
    story.append(Paragraph(t, s))


def B(items):
    for t in items:
        story.append(Paragraph(t, bullet, bulletText="·"))


def T(rows, widths, center=(), bold_last_row=False, extra=()):
    data = [[Paragraph(c, headc) for c in rows[0]]]
    for ri, r in enumerate(rows[1:], 1):
        last = bold_last_row and ri == len(rows) - 1
        data.append([Paragraph(c, cellcb if last and i in center else (cellc if i in center else cell))
                     for i, c in enumerate(r)])
    t = Table(data, colWidths=[W * w for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, GRID),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        *extra,
    ]))
    story.append(t)
    story.append(Spacer(1, 5))


qa = ParagraphStyle("qa", parent=base, textColor=GRAY, spaceAfter=7)


def example(pairs):
    rows = []
    for q, a in pairs:
        rows.append([Paragraph(f"Q. {q}", qa)])
        rows.append([Paragraph(f"A. {a}", qa)])
    t = Table(rows, colWidths=[W - 8 * mm])
    t.setStyle(TableStyle([
        ("LINEBEFORE", (0, 0), (0, -1), 0.8, GRAY),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    t.hAlign = "RIGHT"
    story.append(t)
    story.append(Spacer(1, 4))


def flow(steps):
    """처리 흐름 상자: [(단계 이름, 설명, 담당)]"""
    rows = []
    for i, (name, desc, who) in enumerate(steps):
        rows.append([Paragraph(f"<b>{name}</b>", cellc), Paragraph(desc, cell), Paragraph(who, cellcb)])
        if i < len(steps) - 1:
            rows.append([Paragraph("↓", cellc), "", ""])
    t = Table(rows, colWidths=[W * 0.2, W * 0.62, W * 0.18])
    style = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    for r in range(0, len(rows), 2):
        style += [("BOX", (0, r), (-1, r), 0.6, GRID), ("BACKGROUND", (0, r), (0, r), HEAD_BG),
                  ("LINEAFTER", (0, r), (1, r), 0.4, GRID)]
    t.setStyle(TableStyle(style))
    story.append(t)
    story.append(Spacer(1, 6))


# ── 제목 ─────────────────────────────────────────────
P("전원 IC 설계 검증 도우미 — 쉽게 풀어 쓴 프로젝트 설명", title)
P("전자공학을 전공하지 않은 사람도 이 프로젝트가 무엇을 하고, 왜 필요하고, 어떤 순서로 만드는지 이해할 수 있게 쓴 "
  "설명서입니다. 전문 용어는 처음 나올 때 풀어 쓰고, 마지막 쪽에 용어 정리를 붙였습니다.")
B(["<b>한 줄 요약:</b> 전자 부품의 두꺼운 설명서를 AI가 대신 찾아 읽고, 계산은 프로그램이 맡아서 "
   "'이 부품을 이 조건에서 써도 되는가'를 근거와 함께 알려 주는 도구를 만들고, 그 판단이 얼마나 정확한지 숫자로 재는 프로젝트",
   "<b>핵심 기술:</b> RAG(검색 증강 생성). AI가 기억에 의존하지 않고, 질문할 때마다 설명서에서 필요한 쪽을 찾아 보고 답하게 하는 방식"])

# ── 1. 배경 ──────────────────────────────────────────
P("1. 어떤 문제를 푸나요?", h1)
P("전압을 바꾸는 부품", h2)
P("휴대폰 배터리는 약 3.7 V(볼트)를 내지만, 안의 칩들은 1.8 V나 1.2 V처럼 더 낮은 전압이 필요합니다. 그래서 거의 모든 전자 "
  "제품에는 전압을 원하는 값으로 바꿔 주는 작은 부품(전원 IC)이 들어갑니다. 이 프로젝트는 그중 많이 쓰는 두 종류를 다룹니다.")
T([["종류", "쉽게 말하면", "특징"],
   ["LDO", "남는 전압을 열로 버려서 낮추는 부품", "단순하고 깨끗하지만, 버리는 전압이 크면 뜨거워짐"],
   ["벅 컨버터", "전기를 아주 빠르게 켰다 껐다 해서 평균 전압을 낮추는 부품", "효율이 좋지만, 켜져 있는 시간을 너무 짧게 만들 수는 없음"]],
  [0.15, 0.45, 0.40], center=(0,))

P("부품마다 30~50쪽짜리 설명서가 있다", h2)
P("부품 회사는 부품마다 데이터시트라는 설명서를 냅니다. 회로를 설계하는 사람은 부품을 고를 때마다 이 설명서에서 숫자 여러 개를 "
  "찾아 '내 조건에서 써도 되는지' 확인해야 합니다. 대표적인 확인 항목은 다음과 같습니다.")
B(["<b>들어오는 전압이 충분한가:</b> LDO는 들어오는 전압이 나가는 전압보다 최소한 조금은 높아야 합니다. 그 최소 차이를 "
   "'드롭아웃 전압'이라고 합니다. 계단을 내려가려면 위 칸이 아래 칸보다 높아야 하는 것과 같습니다",
   "<b>너무 뜨거워지지 않는가:</b> LDO가 버리는 전압 × 전류만큼 열이 납니다. 부품 내부 온도가 125°C를 넘으면 안 됩니다. "
   "같은 부품이라도 겉을 싸는 껍데기(패키지)에 따라 열이 빠지는 정도가 크게 다릅니다",
   "<b>전류를 감당할 수 있는가, 허용 온도 안인가:</b> 부품마다 정해진 최대 전류와 사용 온도 범위가 있습니다"])

P("실제 예: 같은 부품인데 껍데기만 바꾸면 결과가 뒤집힘", h2)
P("TLV755P라는 LDO로 3.3 V를 1.8 V로 낮추고 0.3 A(암페어)를 쓰는데, 주변 온도가 70°C인 경우를 계산해 보면 이렇습니다.")
T([["단계", "계산", "결과"],
   ["버리는 전력", "버리는 전압 (3.3 - 1.8) V × 전류 0.3 A", "0.45 W"],
   ["껍데기 A (DBV)", "1 W당 231.1°C 오름 → 0.45 W면 104.0°C 오름 → 70 + 104.0", "<b>174.0°C → 사용 불가</b>"],
   ["껍데기 B (DYD)", "1 W당 92.5°C 오름 → 41.6°C 오름 → 70 + 41.6", "<b>111.6°C → 사용 가능</b>"]],
  [0.20, 0.55, 0.25], center=(0, 2))
P("두 껍데기는 이름도 둘 다 'SOT-23-5'로 비슷하지만, 설명서 5쪽의 열 정보 표를 정확한 줄에서 읽어야만 차이를 알 수 있습니다. "
  "숫자 하나를 잘못 읽으면 '써도 된다'와 '쓰면 안 된다'가 뒤바뀝니다.", note)

P("왜 사람에게도 어려운가", h2)
B(["같은 항목이 조건별로 여러 줄 있음: 껍데기 종류, 온도 범위, 출력 전압 구간마다 값이 다름",
   "'보통값(typ)'과 '최악값(max)'이 나란히 있음: 안전하게 판단하려면 최악값을 써야 하는데, 앞쪽 요약에는 보통값만 있는 경우가 많음",
   "앞쪽 요약과 뒤쪽 표의 숫자가 다르기도 함(반올림, 개정)",
   "PDF에서 표를 컴퓨터로 뽑으면 숫자가 쪼개지거나('684'가 '68 | 4'로) 띄어쓰기가 사라지는 문제가 실제로 있음"])

# ── 2. 그냥 AI에게 물으면? ────────────────────────────
P("2. 그냥 ChatGPT 같은 AI에게 물으면 안 되나요?", h1)
P("직접 실험해 봤습니다. 설명서에서 숫자 하나를 찾는 질문 9개를 만들어, 여러 AI 모델에게 조건을 바꿔 가며 물었습니다"
  "(2026년 10월 20일). 숫자를 묻는 8문항만 세고, 여러 번 실행한 경우 전체 답 중 맞힌 수입니다.")
T([["물은 방식", "작은 모델 (gpt-4o-mini)", "큰 모델 (gpt-5.5)"],
   ["아무 자료 없이 기억만으로", "8개 중 1개", "32개 중 24개"],
   ["웹검색을 켜고", "24개 중 9개 (검색을 시켜야 함)", "<b>24개 중 24개</b>"],
   ["정답이 있는 쪽만 보여 주고", "24개 중 20개", "24개 중 24개"],
   ["정답 쪽 + 헷갈리는 쪽을 섞어 보여 주고", "24개 중 16개", "24개 중 24개"]],
  [0.38, 0.32, 0.30], center=(1, 2))
B(["<b>기억만으로는 위험합니다.</b> 작은 모델은 거의 다 틀리면서도 '설명서의 전기적 특성 표에 있다'는 그럴듯한 출처를 붙였습니다. "
   "큰 모델도 표 깊숙한 조건이 붙은 질문은 네 번 모두 틀렸습니다",
   "<b>큰 모델 + 웹검색은 숫자 하나 찾기를 이미 잘합니다.</b> 그래서 이 프로젝트는 '숫자 하나 찾기'가 아니라, 숫자 여러 개를 "
   "찾아 계산하고 판단까지 해야 하는 '설계 검증'을 주제로 정했습니다",
   "<b>작은 모델은 맞는 쪽을 보여 줘도 잘못 읽습니다.</b> 보통값을 최악값으로 읽거나 같은 표의 다른 줄을 읽었습니다. 작은 모델은 "
   "훨씬 싸기 때문에, 작은 모델로도 정확하게 만드는 것이 실용적인 목표입니다"])
P("자세한 결과는 제안서(2차_개인프로젝트_제안서_설계검증도우미_김승현.pdf)의 부록 A에 있습니다.", note)

# ── 3. RAG ──────────────────────────────────────────
P("3. RAG가 뭔가요?", h1)
P("RAG(검색 증강 생성)는 AI에게 <b>오픈북 시험</b>을 보게 하는 방법입니다.")
T([["방식", "비유", "장단점"],
   ["기억만으로 답하기", "책 없이 시험 보기", "빠르지만, 기억이 흐리면 그럴듯하게 지어냄"],
   ["RAG", "질문마다 책에서 관련 쪽을 찾아 펴 놓고 시험 보기", "근거 쪽을 댈 수 있음. 단, 엉뚱한 쪽을 펴면 틀림"]],
  [0.22, 0.38, 0.40], center=(0,))
P("그래서 RAG의 성능은 두 가지로 나눠서 봐야 합니다. ① 맞는 쪽을 찾았는가(검색), ② 찾은 쪽을 맞게 읽었는가(읽기). 이 프로젝트는 "
  "틀린 답마다 둘 중 어디서 틀렸는지 나눠서 셉니다.")

# ── 4. 만들 도구 ─────────────────────────────────────
P("4. 무엇을 만드나요?", h1)
P("사용자가 '이 부품, 이 조건에서 써도 돼?'라고 물으면 다음 순서로 처리합니다. AI는 찾고 읽는 일만 하고, 계산은 계산기 역할의 "
  "프로그램이 합니다. AI는 긴 계산에서 실수를 할 수 있지만 프로그램은 같은 공식을 항상 똑같이 계산하기 때문입니다.")
flow([("① 질문 정리", "부품 이름, 들어오는/나가는 전압, 전류, 주변 온도, 껍데기 종류를 뽑아 정리. 빠진 게 있으면 되물음", "AI"),
      ("② 필요한 숫자 목록", "부품 종류에 따라 판단에 필요한 숫자 목록을 정함(예: 최소 전압 차이, 열 정보, 최대 온도)", "프로그램"),
      ("③ 설명서 검색", "숫자마다 설명서에서 그 숫자가 있을 만한 쪽을 찾음", "검색(RAG)"),
      ("④ 숫자 읽기", "찾은 쪽에서 조건에 맞는 줄의 숫자와 쪽 번호를 뽑음. 없으면 '없음'", "AI"),
      ("⑤ 계산과 판정", "공식으로 여유와 온도를 계산하고 적합 / 경계 / 부적합 / 판정 불가를 정함", "프로그램"),
      ("⑥ 설명", "항목별 표와 이유, 통과하는 다른 조건(예: 다른 껍데기)을 정리해 보여 줌", "AI")])
P("화면 예시: 'TLV755P(DBV)로 3.3 V → 1.8 V, 0.3 A, 70°C' → <b>부적합(열)</b>. 내부 온도 174.0°C로 최대 125°C 초과"
  "(근거: 설명서 4·5쪽). DYD 껍데기로 바꾸면 111.6°C로 사용 가능.", note)

# ── 5. 평가 ──────────────────────────────────────────
P("5. 잘 되는지 어떻게 재나요?", h1)
P("이 프로젝트에서 가장 중요한 부분입니다. 'AI가 대답을 잘하는 것 같다'가 아니라 <b>몇 문제 중 몇 문제를 맞혔는지</b>로 보여 줍니다.")
B(["<b>정답을 프로그램이 계산합니다.</b> 설명서의 숫자를 정리한 정답표와 공식이 있으면, 어떤 조건을 넣어도 정답 판정을 자동으로 "
   "계산할 수 있습니다. 그래서 사람이 일일이 채점하지 않아도 되고, 시험 문제를 약 160개까지 늘릴 수 있습니다",
   "<b>헷갈리는 문제를 일부러 많이 넣습니다.</b> 판정이 겨우 통과하거나 겨우 실패하는 아슬아슬한 조건을 40% 정도 섞어서, "
   "숫자를 조금만 잘못 읽어도 틀리게 만듭니다",
   "<b>여러 방식과 비교합니다.</b> 같은 시험지를 '기억만으로 답하는 AI', '웹검색을 켠 AI', '이 프로젝트의 여러 버전'에 똑같이 풀게 "
   "해서 점수를 나란히 놓습니다",
   "<b>마지막 시험지는 숨겨 둡니다.</b> 개발하면서 시험지에 맞춰 고치다 보면 점수가 부풀려집니다. 그래서 문제 일부(약 30개)는 "
   "개발이 끝날 때까지 보지 않고, 마지막에 한 번만 풉니다. 모의고사로 연습하고 수능은 한 번 보는 것과 같습니다"])
P("재는 점수", h2)
T([["점수", "뜻"],
   ["판정 정확도", "적합 / 경계 / 부적합 / 판정 불가를 맞힌 비율 (가장 중요)"],
   ["실패 이유 정확도", "'쓰면 안 된다'고 할 때, 그 이유(전압 부족, 열 등)까지 맞혔는지"],
   ["숫자 읽기 정확도", "설명서에서 맞는 줄의 맞는 숫자를 뽑았는지"],
   ["검색 적중률", "맞는 쪽이 검색 결과 상위 5개 안에 들었는지"],
   ["근거 쪽 정확도", "답에 적은 쪽 번호가 실제로 그 숫자가 있는 쪽인지"],
   ["모를 때 모른다고 하는지", "설명서에 없는 정보면 지어내지 않고 '판정 불가'라고 하는지"]],
  [0.27, 0.73])

# ── 6. 진행 과정 ─────────────────────────────────────
P("6. 어떤 순서로 진행하나요?", h1)
T([["단계", "하는 일", "상태"],
   ["0. 사전 실험", "AI가 설명서 숫자를 얼마나 맞히는지 9문항으로 측정. 이 결과로 주제를 '설계 검증'으로 정함", "완료"],
   ["1. 판정 파일럿", "설명서 7개로 판정 문제 10개를 만들어, 웹검색 AI도 판정에서는 틀리는지 먼저 확인", "다음 작업"],
   ["2. 설명서 모으기", "전압 바꾸는 부품 설명서 30~50개 수집. 사이트의 수집 규칙(robots.txt)을 지킴", "예정"],
   ["3. 정답표 만들기", "판정에 필요한 숫자를 사람이 설명서와 대조해 정리. 숫자마다 쪽 번호를 기록", "예정"],
   ["4. 시험지 만들기", "정답표와 공식으로 문제 약 160개를 자동 생성. 일부는 숨겨 둠", "예정"],
   ["5. 첫 버전 만들기", "검색 + 숫자 읽기 + 계산 + 판정이 이어지는 가장 단순한 버전을 만들고 점수를 잼", "예정"],
   ["6. 고치고 다시 재기", "틀린 문제를 '검색 실패 / 잘못 읽음 / 계산 실수'로 나누고, 원인별로 고친 뒤 같은 시험지로 다시 잼", "예정"],
   ["7. 최종 시험", "설정을 고정(동결)하고, 숨겨 둔 문제를 한 번만 풀어 최종 점수를 냄", "예정"],
   ["8. 데모와 발표", "웹 화면으로 시연하고, 방식별 점수표와 배운 점을 정리", "예정"]],
  [0.19, 0.66, 0.15], center=(2,))

# ── 7. 결과물과 한계 ─────────────────────────────────
P("7. 결과물과 한계", h1)
B(["<b>결과물:</b> 웹 데모(질문하면 판정표와 근거 쪽을 보여 줌), 방식별 점수표, 자동 채점 프로그램, 정답표와 시험지",
   "<b>한계:</b> 다루는 부품은 전압을 바꾸는 부품 두 종류로 한정함. 열 계산은 표준 시험 기판 기준이라 실제 제품 기판과는 다를 수 "
   "있음. 벅 컨버터의 열 계산은 그래프를 읽어야 해서 이번 범위에서 뺌",
   "<b>주의:</b> 이 도구는 설계자의 확인을 돕는 보조 도구이며, 최종 판단은 설계자가 근거 쪽을 보고 내림"])

# ── 용어 정리 ────────────────────────────────────────
P("용어 정리", h1)
T([["용어", "뜻"],
   ["전원 IC", "전압을 원하는 값으로 바꿔 주는 작은 칩"],
   ["LDO", "남는 전압을 열로 버려서 전압을 낮추는 전원 IC"],
   ["벅 컨버터", "전기를 빠르게 켰다 껐다 해서 전압을 낮추는 전원 IC"],
   ["데이터시트", "부품 회사가 만드는 부품 설명서. 성능 숫자가 표로 정리되어 있음"],
   ["드롭아웃 전압", "LDO가 제대로 동작하려면 필요한 '들어오는 전압 - 나가는 전압'의 최소값"],
   ["패키지", "칩을 감싸는 껍데기. 종류에 따라 크기와 열이 빠지는 정도가 다름"],
   ["열저항", "1 W의 열이 날 때 부품 온도가 몇 °C 오르는지. 클수록 잘 뜨거워짐"],
   ["typ / max", "보통값 / 최악의 경우 값. 안전 판단에는 max를 씀"],
   ["on-time", "벅 컨버터가 한 번 켜져 있는 시간. 너무 짧게 만들 수 없는 한계가 있음"],
   ["RAG", "AI가 답하기 전에 자료에서 관련 부분을 찾아 보고 답하게 하는 방식"],
   ["홀드아웃", "개발 중에는 보지 않고 마지막에 한 번만 푸는 시험 문제"],
   ["동결", "최종 시험 전에 프로그램 설정을 더 바꾸지 않도록 고정하는 것"]],
  [0.22, 0.78])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=22 * mm,
                        bottomMargin=20 * mm, title="전원 IC 설계 검증 도우미 — 쉽게 풀어 쓴 프로젝트 설명")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
