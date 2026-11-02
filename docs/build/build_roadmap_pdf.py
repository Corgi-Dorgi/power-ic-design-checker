"""프로젝트 지도 PDF: 깃에 올린 작업을 전체 계획(제안서) 위에 놓고, 지금 어느 단계에 있고 무엇이 남았는지 정리
sys.argv[1]: 출력 PDF
  숫자는 docs/새홀드아웃_개발결과.md, docs/홀드아웃_결과.md, docs/홀드아웃2_사전등록.md, CLAUDE.md에서 옮겨 적음(2026-10-29, a22ff75)
"""
import sys

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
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
BOX_BG = colors.HexColor("#f6f6f6")
BAR = colors.HexColor("#3f6fb5")
BAR_REF = colors.HexColor("#b9b9b9")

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


def flow(steps):
    """가로 흐름도: steps = [(제목, 설명, 강조 여부)]"""
    n, gap, h = len(steps), 16, 62
    bw = (W - gap * (n - 1)) / n
    d = Drawing(W, h)
    for i, (head, sub, hot) in enumerate(steps):
        x = i * (bw + gap)
        d.add(Rect(x, 2, bw, h - 4, rx=4, ry=4, fillColor=NEW_BG if hot else BOX_BG, strokeColor=GRID,
                   strokeWidth=0.6))
        d.add(String(x + bw / 2, h - 20, head, fontName="MalgunBd", fontSize=9, fillColor=INK, textAnchor="middle"))
        for k, s in enumerate(sub.split("\n")):
            d.add(String(x + bw / 2, h - 36 - k * 12, s, fontName="Malgun", fontSize=7.6, fillColor=GRAY,
                         textAnchor="middle"))
        if i < n - 1:
            ax = x + bw + 3
            d.add(Polygon([ax, h / 2 + 4, ax + gap - 6, h / 2, ax, h / 2 - 4], fillColor=GRAY, strokeColor=None))
    story.append(d)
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




NOW_BG = colors.HexColor("#fff4d6")   # 지금 단계 강조

# ── 표지 ─────────────────────────────────────────────
P("프로젝트 지도 — 지금 어디에 있고, 다음에 무엇을 하나", title)
P("2026-11-02 기준(제안서 갱신 뒤). 10-26부터 노트북과 데스크탑을 오가며 커밋 30여 개, 보고서 PDF 11개가 쌓였다. "
  "이 문서는 그 전부를 처음 계획(제안서) 위에 다시 놓고 <b>지금 위치 하나와 다음 할 일</b>만 남긴 것이다.", note)

P("한눈에 보기", h1)
box(["<b>지금 위치:</b> 계획한 일은 <b>모두 끝났다</b>. 마지막 홀드아웃(holdout3)까지 세 번 모두 <b>불합격</b>했고"
     "(holdout3: 정답 35/58, 위험 5, 틀린 적합 0), 제안서 4절에 세 번의 결과를 넣었다. 남은 것은 <b>제안서를 검토하고 제출</b>하는 것이다. "
     "사전 등록대로 더 고치지 않고 네 번째 홀드아웃도 만들지 않는다.",
     "<b>길을 잃은 느낌이 드는 이유:</b> 피드백을 세 번 받으며 방향이 세 번 바뀌었다(아래 3절). 첫 홀드아웃이 <b>불합격</b>해서 "
     "새 홀드아웃을 다시 만들었다. 게다가 노트북 저장소는 데스크탑보다 18커밋 뒤처져 있었다. 그래서 노트북에서 본 상태와 실제 상태가 달랐다.",
     "<b>정리:</b> 이제부터 작업은 <b>데스크탑 한 곳</b>에서만 한다(6절). 노트북은 데스크탑에 접속하는 창으로만 쓴다."])

# ── 1. 도착지 ────────────────────────────────────────
P("1. 도착지: 무엇을 내면 끝나나", h1)
P("제출물은 <b>제안서 PDF 하나</b>다. 계획서였던 제안서에 표지 우선순위·결과 요약과 4절(구현과 평가 결과)을 더했다. "
  "제안서 범위 표의 필수 항목 4개는 다음과 같다.")
T([["필수 항목", "상태"],
   ["① 부품 사양 정답표와 판정 엔진(행 선택·값 없음 처리, 단위 테스트)", "<b>완료</b>"],
   ["② 가상 부품과 사내 설계 기준서", "<b>완료.</b> 가상 부품 41개(+ holdout2·holdout3용 12개씩), 사내 기준서 HB-PWR-001 Rev C(6쪽)와 문항 42개"],
   ["③ 빈손, RAG + 코드 계산, 개선을 하나씩 더한 단계별 측정", "<b>완료.</b> 완전 로컬 빈손 83 → prow 134 → abs 222 → hdr 218 → nam 217(개발 293문항)"],
   ["④ 로컬 모델로 최종 측정과 홀드아웃 1회", "<b>완료(세 번 모두 불합격).</b> 1차 46/73, 틀린 적합 4. holdout2 58/92, 위험 10. "
    "holdout3 35/58, 위험 5. 2·3차 틀린 적합 0"]],
  [0.5, 0.5])

# ── 2. 전체 지도 ─────────────────────────────────────
P("2. 전체 지도: 처음 계획한 8단계와 지금 위치", h1)
T([["단계", "실제로 한 것", "상태"],
   ["0. 사전 실험", "9문항 비교. 주제를 '설계 검증'으로 정함", "완료"],
   ["1. 판정 파일럿", "'AI는 행 목록만, 판정은 코드' 채택. 18/20", "완료"],
   ["2. 데이터시트 모으기", "개발용 12개 + holdout2·holdout3용 새 부품 4개씩(계획 30~50개에서 축소)", "완료(축소)"],
   ["3. 정답표", "src/parts.py. 값이 그 쪽에 있는지 테스트가 확인", "완료"],
   ["4. 시험지", "판정 문항 516개(개발 293 / 1차 홀드아웃 73 / holdout2 92 / holdout3 58), 사내 문항 60개", "완료"],
   ["5. 첫 버전", "base 구성", "완료"],
   ["6. 고치고 다시 재기", "바로잡기 단계를 쌓고 피드백 세 번 반영. 최종 구성 nam으로 동결", "완료(동결)"],
   ["7. 최종 시험", "1차 불합격(10-29) → holdout2 불합격(10-29) → 검사 cel·nam 뒤 holdout3 불합격(11-02, 마지막)", "완료(불합격)"],
   ["8. 정리·제안서 갱신", "결과 보고서 3개, 제안서에 우선순위·결과 요약·4절(세 홀드아웃). <b>검토 후 제출</b>", "<b>지금 여기</b>"]],
  [0.2, 0.66, 0.14], center=(2,), extra=[("BACKGROUND", (0, 9), (-1, 9), NOW_BG)])

# ── 3. 어떻게 여기까지 ───────────────────────────────
P("3. 어떻게 여기까지 왔나: 피드백 세 번", h1)
T([["날짜", "받은 피드백 / 계기", "그래서 한 일", "결과"],
   ["10-26", "(시작) 노트북에서 gpt-4o-mini로 개선", "부품 12개, 바로잡기 단계 prow까지", "대역 156/178"],
   ["10-27", "로컬 AI로 옮김", "qwen2.5:14b + bge-m3 완전 로컬. 단위 착오 바로잡기(mv~lim)", "완전 로컬 153/178"],
   ["10-27", "<b>1차 피드백</b>: 오답마다 패치하지 말 것, 결과를 위험도로 나눌 것, 값삭제 늘릴 것, 같은 모델로 빈손",
    "가상 부품 41개, 문항 366개, 결과 5분류, 빈손, {값, 단위} 시도(vu·vu2, 기각), vtg·abs", "abs 225/293"],
   ["10-28", "<b>2차 피드백</b>: 사내 기준서·문항 먼저, 출력 상한, 합격선은 열기 전에, 동결 뒤 1회",
    "사내 기준서와 문항, 출력 상한 3072, 반복 측정 3회, 동결 태그 holdout-freeze-v1", "abs 222/293, 사내 25/32"],
   ["10-29", "1차 홀드아웃 1회 실행", "합격선 5개 중 4개 미달", "<b>불합격</b> 46/73, 틀린 적합 4"],
   ["10-29", "<b>3차 피드백</b>: 정확도보다 안전, 지표는 행 정밀도, 원인별로 묶기, 새 부품은 코드 동결 뒤에",
    "위험 오답 원인 분류, 형식 검사 2개(unit·hdr), 코드 동결 → 새 부품 4개로 holdout2, 합격선 사전 등록",
    "hdr 218/293, 위험 7, 틀린 적합 0"],
   ["10-29", "holdout2 1회 실행(새 원본 부품 4개)", "합격선 6개 중 4개 미달", "<b>불합격</b> 58/92, 위험 10, 틀린 적합 0"],
   ["11-02", "제안서 갱신(계획 2-I)", "표지 우선순위·결과 요약, 4절 구현과 평가 결과", "제안서 25쪽"],
   ["11-02", "holdout2 원인(C1) 막기, 마지막 홀드아웃", "검사 cel·nam(이미 채택한 규칙 넓힘), 동결 뒤 새 부품 4개로 holdout3 1회",
    "<b>불합격</b> 35/58, 위험 5, 틀린 적합 0"]],
  [0.09, 0.36, 0.38, 0.17], center=(0,))
P("1차 홀드아웃이 불합격한 이유: 값을 지운 가상 부품에서, 검색으로 더 끌려온 쪽의 µs 값과 다른 표의 숫자를 드롭아웃으로 "
  "읽어 '적합'이라고 했다. 이것을 원인 단위로 막은 것이 unit·hdr 검사다. 1차 홀드아웃은 이미 열었으므로 다시 쓰지 않고, "
  "처음 보는 부품으로 holdout2를 새로 만들었다.", note)
P("holdout2가 불합격한 이유: 틀린 적합은 0이 되었지만, 검색으로 함께 걸린 설계 예시 '2.5~3.3 V'를 입력 전압으로, 벅의 최소 "
  "off-time·동작 on-time을 최소 on-time으로 읽어 '판정 불가'여야 할 문항을 '부적합'으로 판정했다(위험 10개 모두, 원인 C1). "
  "개발 원인 분류에서 '남는 위험'으로 적어 둔 종류다.", note)

# ── 4. 지금 숫자 ─────────────────────────────────────
P("4. 지금 숫자 (개발 293문항, 완전 로컬 qwen2.5:14b + bge-m3)", h1)
T([["구성", "정답", "위험한 오답", "틀린 적합", "사내 32문항"],
   ["빈손(검색 없음)", "83", "154", "14 (경계 → 적합 12)", "8"],
   ["prow (바로잡기 없음)", "134 (45.7%)", "17", "11 (경계 → 적합 3)", "11"],
   ["abs (1차 홀드아웃 때 구성)", "222 (75.8%)", "10", "0 (경계 → 적합 4)", "25"],
   ["hdr (holdout2 때 구성)", "218 (74.4%)", "7", "0 (경계 → 적합 4)", "23"],
   ["<b>nam (최종, 동결)</b>", "<b>217 (74.1%)</b>", "<b>3</b>", "<b>0</b> (경계 → 적합 2)", "23"]],
  [0.34, 0.17, 0.15, 0.18, 0.16], center=(1, 2, 3, 4), extra=[("BACKGROUND", (0, 5), (-1, 5), NEW_BG)])
P("'위험한 오답'은 실제보다 관대하게 답했거나 판정 불가여야 하는데 판정한 것이다. '틀린 적합'은 정답이 부적합·판정 불가인데 "
  "'적합'이라고 한 것이다. hdr는 abs보다 정답이 4개 적지만, 위험을 줄이는 쪽(안전 우선)을 택했다.", note)

P("holdout2 합격선과 결과 (합격선은 열기 전에 등록함, docs/홀드아웃2_사전등록.md)", h2)
T([["#", "항목", "합격선", "hdr 결과"],
   ["H1", "정답이 부적합·판정 불가인데 '적합'", "0", "0 (통과)"],
   ["H1b", "정답이 경계인데 '적합'", "3개 이하", "0 (통과)"],
   ["H2", "위험한 오답", "5개 이하", "10 (미달)"],
   ["H3", "정확도 (92문항)", "61개 이상", "58 (미달)"],
   ["H4", "hdr가 prow보다 덜 위험하고 정답이 많거나 같음", "둘 다", "위험 10 > 6 (미달)"],
   ["H5", "사내 기준 10문항", "정답 5개 이상, 위험 0, 구판 값 0", "4, 위험 1 (미달)"]],
  [0.08, 0.44, 0.26, 0.22], center=(0, 3))

# ── 5. 다음 순서 ─────────────────────────────────────
P("5. 다음 순서", h1)
T([["순서", "할 일", "어떻게"],
   ["①", "(끝남) holdout2 1회 실행과 결과 보고서", "docs/홀드아웃2_결과.md, docs/홀드아웃2결과_보고서_김승현.pdf"],
   ["②", "(끝남) 제안서 갱신(계획 2-I)",
    "표지에 '정확도보다 안전' 우선순위와 결과 요약, 4절에 계획 대비 실제·개선 단계·개발 결과·시도하고 버린 것·두 홀드아웃·빈손 대비 효과·"
    "남은 위험"],
   ["③", "(끝남) C1 막기(cel·nam)와 마지막 홀드아웃(holdout3)", "docs/세번째홀드아웃_계획.md, docs/홀드아웃3_결과.md, "
    "docs/홀드아웃3결과_보고서_김승현.pdf. 불합격(H2·H3·H5), 제안서 4절에 덧붙임"],
   ["④", "<b>제안서 검토와 제출</b>", "docs/2차_개인프로젝트_제안서_설계검증도우미_김승현.pdf. 1~3절과 부록은 10-26 계획 그대로이고, "
    "결과는 표지와 4절(13~17쪽)에 있다"]],
  [0.08, 0.27, 0.65], center=(0,))
P("하지 않는 것(계획 3절): 새 바로잡기나 검색어 보강 추가, 측정 뒤 규칙 수정, 쓴 홀드아웃을 일반화 근거로 쓰기, 프롬프트 문장 변경.",
  note)

# ── 6. 작업 장소 ─────────────────────────────────────
P("6. 작업 장소: 이제부터 데스크탑 한 곳", h1)
B([r"<b>모든 실행·수정·커밋·푸시는 데스크탑의 C:\Users\joker\Project2에서 한다.</b> 로컬 모델(Ollama의 qwen2.5:14b, bge-m3)이 "
   "데스크탑에만 있고, 실행은 모두 API 비용 없이 데스크탑에서 된다.",
   "노트북에서는 VS Code Remote-SSH(Tailscale)로 데스크탑에 접속해, 그 창의 터미널에서 claude를 실행한다. "
   r"노트북의 C:\Project2는 쓰지 않는다(열어도 옛 상태일 수 있다).",
   r"시작할 때: git pull → src\cache_sync.py unpack. 끝낼 때: (캐시가 바뀌었으면) src\cache_sync.py pack → 커밋 → 푸시.",
   "gpt-4o-mini(OpenAI)는 남은 계획에 필요 없다. 꼭 써야 하면 사용자가 직접 .env를 데스크탑 루트에 둔다(키는 Git에 올리지 않는다)."])

# ── 7. 문서 안내 ─────────────────────────────────────
P("7. 어떤 문서를 보면 되나", h1)
T([["궁금한 것", "문서"],
   ["지금 위치(이 문서)", "docs/프로젝트_지도_김승현.pdf"],
   ["제출물(갱신한 제안서)", "docs/2차_개인프로젝트_제안서_설계검증도우미_김승현.pdf (결과는 표지와 4절)"],
   ["holdout3 결과(마지막)", "docs/홀드아웃3결과_보고서_김승현.pdf, docs/홀드아웃3_결과.md, docs/홀드아웃3_사전등록.md"],
   ["holdout2 결과", "docs/홀드아웃2결과_보고서_김승현.pdf, docs/홀드아웃2_결과.md"],
   ["holdout2 열기 전 검토 자료", "docs/새홀드아웃_검토자료_김승현.pdf"],
   ["새 홀드아웃 계획·원칙", "docs/새홀드아웃_계획.md"],
   ["합격선과 실행 명령", "docs/홀드아웃2_사전등록.md"],
   ["1차 홀드아웃 결과", "docs/홀드아웃결과_보고서_김승현.pdf, docs/홀드아웃_결과.md"],
   ["쉬운 말로 된 경과", "docs/쉽게보는_진행상황(1·2·3)_김승현.pdf (10-27 · 10-28 순서)"],
   ["처음 무엇을 만드는지", "docs/설계검증도우미_쉬운설명_김승현.pdf"]],
  [0.3, 0.7])
P("이 문서의 빌드 스크립트: docs/build/build_roadmap_pdf.py", note)


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="프로젝트 지도")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
