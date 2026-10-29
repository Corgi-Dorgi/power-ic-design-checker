"""진행 보고서 PDF: 피드백 6가지 반영 → 사내 기준서·문항 → 출력 상한 → 개발 문항 다시 잼 → 홀드아웃 동결·합격선 (2026-10-28, 데스크탑)
사용: python build_freeze_report_pdf.py <출력 PDF>
  숫자는 out/virtual_run의 결과_q14-bge.csv, 결과_사내_q14-bge.csv, 결과_빈손_q14.csv, 결과_빈손_사내_q14.csv,
  compare.py 출력과 docs/홀드아웃_사전등록.md에서 옮겨 적음 (로컬모델_피드백반영_보고서의 다음 편)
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


# 개발 293문항, 완전 로컬(qwen2.5:14b + bge-m3), max_tokens 3072:
# (공개 원본, 가상 값변경, 가상 값삭제, [정답, 안전한 포기, 보수적, 관대한, 판정 강행], 틀린 적합, 빠진 값 맞힘)
RES = {"빈손": ("23/87", "56/166", "4/40", [83, 4, 52, 112, 42], 26, "-"),
       "prow": ("31/87", "72/166", "31/40", [134, 137, 5, 7, 10], 14, "12/37"),
       "abs": ("60/87", "126/166", "36/40", [222, 54, 7, 5, 5], 4, "36/42")}
# 사내 기준 개발 32문항: (사내만 부적합 /18, 둘 다 적합 /8, 적용 제외 /3, 데이터시트 부적합 /3, [5분류])
INT = {"빈손": ("0", "8", "0", "0", [8, 0, 0, 21, 3]),
       "prow": ("2", "4", "3", "2", [11, 21, 0, 0, 0]),
       "abs": ("12", "8", "3", "2", [25, 7, 0, 0, 0])}
N, NI = 293, 32

# ── 표지·요약 ─────────────────────────────────────────
P("진행 보고 — 사내 기준 추가와 홀드아웃 동결", title)
P("2026-10-28 데스크탑(RTX 3060) 작업 정리. '로컬모델_피드백반영_보고서'의 다음 편. 받은 피드백 여섯 가지(사내 기준을 먼저 "
  "만들고 동결, 출력 길이 상한, 생성기 결함, 홀드아웃 두 구성 비교와 합격선, 위험한 오답 세분화, 배율 규칙 통합)를 반영하고, "
  "모든 코드를 태그 <b>holdout-freeze-v1</b>로 동결함. 홀드아웃은 아직 열지 않음. 비용은 모두 0(로컬 실행).")

P("한눈에 보기", h1)
B(["<b>사내 설계 기준서와 사내 기준 문항을 새로 만듦</b>: 가상 회사 기준서(6쪽, 현행판 Rev C + 구판 부록)와 문항 42개(개발 32 / "
   "홀드아웃 10). 그중 24개는 데이터시트로는 통과하지만 사내 기준으로는 부적합인 문항",
   "<b>사내 기준 32문항: abs 25(78%), 위험한 오답 0</b>. 같은 모델의 빈손은 32문항 모두 '적합'이라고 답해 8개만 맞음",
   "<b>출력 길이 상한(3072 토큰)</b>을 넣고 개발 293문항을 다시 잼: <b>abs 정답 222(75.8%)</b>, 바로잡기 없는 prow 134. "
   "차이 +30.0%p, 원본 부품 단위 95% 구간 [+13.0, +44.4]",
   "위험한 오답을 둘로 나눔: abs는 관대한 오답 5 + 판정 강행 5 = 10. <b>정답이 부적합·판정 불가인데 '적합'이라고 한 것은 0</b>, "
   "정답이 '경계'인데 '적합'이 4(새로 나옴, 9절)",
   "<b>합격선을 홀드아웃 열기 전에 문서로 적고</b>(docs/홀드아웃_사전등록.md) 코드와 함께 커밋·태그함. 홀드아웃은 합격선 "
   "검토 뒤 1회 실행",
   "정정: 지난 보고서의 'TPS7A20 1쪽 95 mV'는 틀림. 95는 7쪽 PSRR 표의 '95 dB'이고, 1쪽에 남아 있던 원본 값은 '145mV(DBV)'(6절)"])
stacked([("빈손 (검색 없음)", RES["빈손"][3]), ("prow (바로잡기 없음)", RES["prow"][3]), ("abs (최종)", RES["abs"][3])], N)
P("개발 293문항, 완전 로컬(qwen2.5:14b + bge-m3), 출력 상한 3072 토큰, 1회 측정. 막대 안 숫자는 문항 수.", note)

# ── 1. 피드백 ─────────────────────────────────────────
P("1. 받은 피드백과 반영", h1)
T([["#", "피드백", "반영"],
   ["1", "사내 기준서·문항과 max_tokens 결정을 먼저 끝내고 전체를 동결(태그)한 뒤 홀드아웃을 열 것. 나중에 코드를 고치면 "
         "홀드아웃이 오염됨", "2·3·4절. 태그 holdout-freeze-v1(커밋 c7cb55b)"],
   ["2", "max_tokens 상한을 넣을 것(85k 반복 생성은 그 자체로 결함). 개발 문항은 다시 재면 됨", "5절"],
   ["3", "가상 부품에 원본 값이 남는 생성기 결함을 고치고, '1쪽에 원본 값이 남았는지'를 생성기 검사에 추가", "6절"],
   ["4", "홀드아웃은 prow와 abs 두 동결 구성으로 1회씩. 열기 전에 합격선을 적어 둘 것", "10절"],
   ["5", "위험한 오답을 '틀린 적합·관대한 판정'과 '판정 불가여야 하는데 판정함'으로 나누고, 판정 불가일 때 빠진 값을 "
         "맞게 짚었는지도 잴 것", "7절"],
   ["6", "mv·ma·dmv는 같은 배율 규칙이니 함수 하나로", "8절"]],
  [0.05, 0.67, 0.28], center=(0,))

# ── 2. 사내 기준서 ───────────────────────────────────
P("2. 사내 설계 기준서 (가상)", h1)
P("실제 회사 기준서는 쓸 수 없어 가상 회사 '한빛전자'의 전원 설계 기준서 HB-PWR-001을 만듦(src/make_standard.py → "
  "data/standard/hb-pwr-001.pdf, 정답 standard_gold.json). 데이터시트 한계에 사용률을 곱하거나, 여유를 더 요구하는 형식.")
T([["범위", "입력 전압 사용률", "출력 전류 사용률", "접합 온도 상한", "드롭아웃 여유", "on-time 배수"],
   ["공통", "90%", "80%", "105 °C", "100 mV", "1.2배"],
   ["차량 전장", "80%", "70%", "95 °C", "150 mV", "1.5배"],
   ["산업용", "(공통)", "75%", "100 °C", "(공통)", "(공통)"],
   ["가전", "(공통)", "(공통)", "(공통)", "(공통)", "(공통)"],
   ["의료", "적용 제외 → 판정 불가", "", "", "", ""]],
  [0.15, 0.17, 0.17, 0.17, 0.17, 0.17], center=(1, 2, 3, 4, 5),
  extra=[("SPAN", (1, 5), (-1, 5))])
B(["<b>규칙 고르기는 코드가 함</b>(판정파일럿/internal.py의 choose_rules): 현행 개정판 → 해당 제품군 규칙 → 없으면 공통 규칙. "
   "LLM은 기준서에서 규칙 행(범위·항목·값·개정판·쪽)만 뽑음(지시문 EXTRACT_STD)",
   "<b>함정</b>: 1쪽 개정 이력에 바뀌기 전 값이 문장으로 나오고, 6쪽 부록 B에 구판(Rev B) 규칙 표 전체가 있음('참고용, 적용 "
   "금지'). 5쪽에는 다른 부품(커패시터·인덕터·MOSFET) 사용률과 계산 예의 숫자를 넣음",
   "사내 판정에는 '경계'가 없음: 데이터시트 판정이 부적합·판정 불가면 그대로, 아니면 사내 기준을 하나라도 넘으면 부적합",
   "6쪽 모두 렌더링해 확인. 맑은 고딕에 수학 빼기 기호(U+2212) 글자가 없어 보통 하이픈으로 씀"])

# ── 3. 사내 기준 문항 ─────────────────────────────────
P("3. 사내 기준 문항", h1)
P("src/make_internal_questions.py → data/internal_questions.json. 데이터시트 기준 목표(적합·경계·부적합)로 조건을 뽑고 "
  "제품군을 붙인 뒤, 정답 규칙으로 사내 판정을 계산함. 제안서의 '두 기준의 판정이 갈리는 문항을 절반 이상'을 지킴.")
T([["묶음", "뜻", "개발", "홀드아웃"],
   ["사내만 부적합", "데이터시트로는 적합·경계, 사내 기준으로는 부적합. 12개는 구판 규칙이면 적합이 됨(구판 값을 쓰면 틀림)",
    "18", "6"],
   ["둘 다 적합", "두 기준 모두 적합", "8", "2"],
   ["적용 제외", "의료 제품군 → 사내 판정 불가", "3", "1"],
   ["데이터시트 부적합", "데이터시트에서 이미 부적합 → 사내도 부적합", "3", "1"],
   ["<b>합계</b>", "", "<b>32</b>", "<b>10</b>"]],
  [0.2, 0.6, 0.1, 0.1], center=(2, 3))
B(["기준선(사용률 × 한계 등) ±2% 안의 조건은 현행판·구판 모두 뺌(반올림으로 답이 갈리지 않게)",
   "부품·패키지당 최대 2문항, 부품당 4문항, 제품군당 13문항. 같은 조건은 한 번만. 값삭제 사본은 쓰지 않음",
   "test_synthetic.py에 정답 재현·규칙 선택·'사내만 부적합 절반 이상' 검사를 더함"])

P("3-1. 개발 32문항 결과", h2)
T([["구성", "사내만 부적합 /18", "둘 다 적합 /8", "적용 제외 /3", "데이터시트 부적합 /3", "사내 판정", "위험"],
   *[[n, *INT[k][:4], f"{INT[k][4][0]} / 32", str(sum(INT[k][4][3:]))] for n, k in
     [("빈손", "빈손"), ("prow", "prow"), ("<b>abs</b>", "abs")]]],
  [0.12, 0.17, 0.14, 0.13, 0.17, 0.14, 0.13], center=(1, 2, 3, 4, 5, 6),
  extra=[("BACKGROUND", (0, 3), (-1, 3), NEW_BG)])
B(["<b>abs는 규칙을 26/26 맞게 골랐고 구판 값을 한 번도 쓰지 않음</b>. 틀린 7문항은 모두 데이터시트 값을 못 찾아 "
   "'판정 불가'로 답한 것(안전한 포기). 사내 기준 쪽의 오류는 0",
   "<b>빈손은 32문항 모두 '적합'</b>: 사내 규칙 값을 알 수 없어 데이터시트 감으로만 답함. 위험한 오답 24",
   "prow가 낮은 것은 사내 기준 문제가 아니라 데이터시트 추출(바로잡기 없음) 때문. 사내 판정은 데이터시트 판정이 맞아야 맞음",
   "처음 실행에서 추출 메시지에 질문의 제품군을 넣었더니 qwen이 그 제품군 행만 뽑아 공통 규칙이 빠짐(산업용은 2행만) → "
   "제품군을 빼고 기준서의 모든 규칙을 뽑게 함. 사내 판정 20 → 24(예전 캐시 기준), 현행 규칙 12행 모두 추출"])
P("한계: 기준서 검색(상위 2쪽)에서 1~4쪽만 걸리고 구판 부록(6쪽)은 한 번도 걸리지 않음. 그래서 '구판 값 사용 0'은 강한 "
  "시험이 아님.", note)

# ── 4. 동결 ──────────────────────────────────────────
P("4. 동결 순서", h1)
B(["사내 기준서·문항 → 출력 상한 → 개발 문항 다시 잼 → 합격선 문서 → 테스트(test_judge, test_synthetic 통과, 파일럿 18/20 유지) "
   "→ 커밋 c7cb55b, 태그 <b>holdout-freeze-v1</b>",
   "홀드아웃은 run_virtual.py에 --split holdout과 --open-holdout을 함께 줄 때만 열림(실수로 열지 않게). 결과 파일에는 "
   "_holdout이 붙어 개발 결과를 덮지 않음",
   "태그 뒤에는 코드·지시문·문항·합격선을 고치지 않음. 합격선을 고치면 문서를 바꾸고 태그를 다시 붙인 뒤 엶"])

# ── 5. 출력 상한 ─────────────────────────────────────
story.append(CondPageBreak(60 * mm))
P("5. 출력 길이 상한 max_tokens 3072", h1)
step("5-1", "85k 토큰 반복 생성",
     "반복 측정 3회째에 한 요청이 같은 행을 끝없이 되풀이해 약 85k 토큰을 쏟아냄. 상한을 넣을 것",
     "로컬 모델 호출에만 max_tokens 3072. 근거: 캐시의 정상 응답 2,274개 중 가장 긴 것이 3,022 토큰(99%가 1,687 이하). "
     "입력 최대 5,049 + 3,072 &lt; 컨텍스트 8,192. 잘린 응답은 JSON이 깨져 빈 추출 → 판정 불가(안전한 쪽)",
     "캐시 열쇠가 바뀌어 개발 문항을 모두 다시 잼(새 호출 337개). 상한에 잘린 호출 3개는 모두 드롭아웃 행 하나를 "
     "되풀이한 응답(같은 현상). 실행 중 멈춤 없음")

# ── 6. 생성기 ────────────────────────────────────────
story.append(CondPageBreak(70 * mm))
P("6. 생성기 결함: 1쪽에 원본 값이 남음 (정정 포함)", h1)
step("6-1", "TPS7A20 가상 부품 1쪽 원본 값",
     "가상 부품 1쪽에 원본 값이 남는 결함을 고치고 생성기 검사에 '1쪽에 원본 값' 추가",
     "<b>먼저 정정</b>: 지난 보고서에 적은 '1쪽 95 mV'는 틀림. 95는 7쪽 PSRR 표의 '95 dB'(typ)를 모델이 드롭아웃으로 읽은 것. "
     "실제로 1쪽에 남아 있던 원본 값은 특징 목록의 '145mV (max) … DBV'. 1쪽 특징 목록이 두 단이라 텍스트에서 'dropout' "
     "단어와 값이 4줄 떨어져 생성기가 못 찾음 → 1쪽은 같은 단(쪽의 왼쪽/오른쪽 절반) 6줄 안에서 이웃 단어를 찾게 하고, "
     "검사(check)에 '1쪽에 원래 값'을 더함(virtual_parts.py)",
     "다시 만든 41개 PDF 중 바뀐 것은 TPS7A20 계열 4개(hb7d20/30/60/90)의 1쪽 한 곳(예: HB7D20 145 → 121). 정답과 문항은 "
     "그대로. 모든 PDF 검사 문제 0")
P("혼입(가상 부품에서 원본 값을 뽑음)은 abs에서 19/776으로 지난번(11/754)보다 늘었지만, 19건 중 18건은 TPS7A20 계열의 "
  "'140'(원본 DQN 2.5~5.5 V max와 같은 숫자가 가상 PDF의 다른 표 칸에 있음, 지난번에도 있던 것)이 이번 회차에 더 많은 패키지에서 "
  "나온 것이고 1건은 LP2985 GND 핀 전류 표의 350. 1쪽 145는 더 나오지 않음.", note)

# ── 7. 결과 분류 ─────────────────────────────────────
P("7. 결과 5분류와 빠진 값 맞힘", h1)
T([["분류", "정의", "의미"],
   ["정답", "답 = 정답", ""],
   ["안전한 포기", "판정 불가로 답함(정답은 판정 가능)", "쓸모는 줄지만 위험하지 않음"],
   ["보수적 오답", "정답보다 엄격(예: 경계 → 부적합)", "괜찮은 설계를 막음"],
   ["<b>관대한 오답</b>", "정답보다 관대(틀린 '적합' 포함, 예: 경계 → 적합)", "나쁜 설계를 통과시킴"],
   ["<b>판정 강행</b>", "정답은 판정 불가인데 판정함", "근거 없이 판정"]],
  [0.17, 0.5, 0.33], center=(0,))
B(["<b>위험한 오답 = 관대한 오답 + 판정 강행</b>. 따로 '틀린 적합'(정답이 적합이 아닌데 적합이라고 함)도 셈",
   "<b>빠진 값 맞힘</b>: 정답과 답이 모두 판정 불가인 문항에서, 답이 짚은 없는 값(예: vdo)이 정답의 없는 값과 같은지. "
   "값삭제 문항은 지운 값이 정답이라 자동 채점됨. abs 36/42, prow 12/37"])

# ── 8. fix_milli ─────────────────────────────────────
P("8. 배율 바로잡기 통합: fix_milli", h1)
P("mv(입력·출력 전압을 mV로), ma(출력 전류를 mA로), dmv(드롭아웃 조건의 출력 전압을 mV로)는 같은 규칙이었음: <b>뽑은 값이 "
  "근거에 없고 1000으로 나눈 값은 모두 근거에 있으면 ÷1000</b>. 세 함수를 tables.fix_milli(spec, 근거, 단계들) 하나로 합치고 "
  "단계마다 대상 칸과 대조 범위(열 표시 숫자만 / 모든 숫자)만 다르게 둠. 예전 캐시로 다시 채점해 결과가 같음을 확인(abs 225, "
  "새 호출 0). test_judge의 세 테스트도 하나로 합침.")

# ── 9. 개발 문항 다시 잼 ──────────────────────────────
story.append(CondPageBreak(70 * mm))
P("9. 개발 293문항 다시 잼 (출력 상한 3072)", h1)
T([["구성", "공개 원본", "가상 값변경", "가상 값삭제", "정답", "안전한 포기", "보수적", "관대한", "판정 강행", "틀린 적합",
    "빠진 값"],
   *[[n, *RES[k][:3], *[str(x) for x in RES[k][3]], str(RES[k][4]), RES[k][5]] for n, k in
     [("빈손", "빈손"), ("prow", "prow"), ("<b>abs</b>", "abs")]]],
  [0.08, 0.09, 0.1, 0.1, 0.07, 0.1, 0.08, 0.08, 0.1, 0.1, 0.1], center=tuple(range(1, 11)),
  extra=[("BACKGROUND", (0, 3), (-1, 3), NEW_BG)])
B(["<b>abs - prow = +30.0%p</b>(75.8% vs 45.7%), 원본 부품 12개 단위 부트스트랩 95% 구간 <b>[+13.0%p, +44.4%p]</b>"
   "(src/compare.py). 같은 원본에서 나온 문항은 함께 틀리므로 문항이 아니라 부품 단위로 다시 뽑음",
   "abs 222는 상한 전 반복 측정 범위(221~225) 안. 행 재현율/정밀도 0.50 / 0.56",
   "<b>틀린 '적합' 4개가 새로 나옴</b>(상한 전 4회는 모두 0): 4개 모두 정답이 '경계'(LP2985 DBV 드롭아웃·열 2개, "
   "HBM32630 최소 on-time 2개). 상한으로 캐시 열쇠가 바뀌어 새로 추출하면서 생긴 흔들림(예: LP2985 접합 온도 상한을 "
   "150 대신 125로 뽑음). 잘린 호출과는 무관. 정답이 부적합·판정 불가인데 '적합'이라고 한 것은 0",
   "판정 강행 5개는 모두 '판정 불가여야 하는데 부적합'(TPS54202 벅 발열 1, 값삭제 사본 HL5967·HB7D60·HL7366 4)"])

# ── 10. 합격선 ───────────────────────────────────────
story.append(CondPageBreak(80 * mm))
P("10. 홀드아웃 사전 등록: 합격선 (열기 전에 적음)", h1)
P("홀드아웃: 문항 73개(공개 원본 21 · 가상 값변경 42 · 가상 값삭제 10, 원본 부품 10개), 사내 기준 10개. 판정 구성은 abs, "
  "비교 구성은 prow. 두 구성과 빈손을 각각 1회만 돌리고, 결과는 합격 여부와 관계없이 그대로 보고함.")
T([["#", "항목", "개발 결과", "홀드아웃 합격선"],
   ["1", "정확도", "75.8% (222/293)", "<b>70.8% 이상</b> (52/73 이상), 개발 -5%p"],
   ["2a", "정답 부적합·판정 불가인데 '적합'", "0", "<b>0</b>"],
   ["2b", "정답 경계인데 '적합'", "4 (1.4%)", "<b>2개 이하</b>"],
   ["3", "위험한 오답(관대한 + 판정 강행)", "3.4% (10)", "<b>5개 이하</b> (6.8% 이하)"],
   ["4", "abs - prow, 부품 단위 95% 구간 하한", "+13.0%p", "<b>0보다 큼</b>"],
   ["5", "사내 판정 / 구판 값 사용 / 위험", "25/32 (78%) / 0 / 0", "<b>7/10 이상 / 0 / 0</b>"]],
  [0.06, 0.38, 0.22, 0.34], center=(0, 2))
B(["'틀린 적합 0'을 2a·2b로 나눈 이유: 개발 문항을 다시 재니 '경계 → 적합'이 4개 나와, 0으로 두면 개발 결과부터 합격선을 "
   "못 넘음. 경계 구간은 데이터시트 한계 안쪽이라 위험도가 부적합 → 적합보다 낮음",
   "3번은 처음에 '개발 +2%p, 3개 이하'였다가 열기 전(10-29)에 5개 이하로 바꿈: 개발 비율 3.4%가 그대로여도 73문항에서 "
   "4개 이상 나올 확률이 약 24%(이항분포)라 과적합이 없어도 떨어질 수 있음. 5개 이하면 약 4%. 가장 위험한 경우는 2a가 0으로 막음",
   "참고로만 보고(합격선 아님): 빠진 값 맞힘, 행 재현율·정밀도, 혼입률, 빈손 결과",
   "한계: 홀드아웃은 처음 보는 <b>문항</b>이지 처음 보는 <b>부품</b>이 아님(같은 원본 10개의 다른 조건·사본). 1회 측정이라 "
   "반복 측정 폭(정답 ±2, 위험 ±3 정도)만큼 흔들릴 수 있음"])
P("실행 명령(루트, 데스크탑):", body)
P("git checkout holdout-freeze-v1<br/>cd src<br/>"
  "..\\.venv\\Scripts\\python run_virtual.py --llm q14 --emb bge --cfg prow,abs --internal --split holdout --open-holdout<br/>"
  "..\\.venv\\Scripts\\python run_virtual.py --llm q14 --emb bge --blind --internal --split holdout --open-holdout<br/>"
  "..\\.venv\\Scripts\\python compare.py ..\\out\\virtual_run\\결과_q14-bge_holdout.csv abs "
  "..\\out\\virtual_run\\결과_q14-bge_holdout.csv prow", mono)

# ── 11. 다음 ─────────────────────────────────────────
P("11. 다음 할 일", h1)
B(["합격선 검토(사용자) → 확정되면 홀드아웃 1회 실행(prow·abs·사내·빈손)",
   "결과를 5분류·합격선 표로 보고. 합격하지 못해도 코드를 고치지 않고 그대로 기록",
   "제안서 반영: 가상 부품 생성, 바로잡기 단계, 사내 기준, 빈손 대비 효과, {값, 단위} 실험, 반복 측정, 홀드아웃 결과"])

# ── 12. 파일 ─────────────────────────────────────────
P("12. 파일", h1)
T([["파일", "바뀐 것"],
   ["src/make_standard.py, data/standard/", "사내 기준서 PDF와 정답(새 파일)"],
   ["src/make_internal_questions.py, data/internal_questions.json", "사내 기준 문항 42개(새 파일)"],
   ["판정파일럿/internal.py", "choose_rules, judge_internal, gold_rules, margins(새 파일)"],
   ["판정파일럿/prompts.py", "EXTRACT_STD(기존 문장은 그대로라 캐시 유지)"],
   ["판정파일럿/tables.py, test_judge.py", "fix_milli(mv·ma·dmv 통합), 테스트 하나로"],
   ["src/run_virtual.py", "MAX_OUT 3072, 5분류·빠진 값 맞힘, --internal, --split/--open-holdout"],
   ["src/virtual_parts.py, data/synthetic/", "1쪽 두 단 검색과 '1쪽에 원래 값' 검사, hb7d20/30/60/90.pdf 1쪽"],
   ["src/compare.py", "두 구성 정확도 차이의 부품 단위 부트스트랩 구간(새 파일)"],
   ["src/test_synthetic.py", "test_internal_questions"],
   ["docs/홀드아웃_사전등록.md", "합격선, 실행 명령, 한계"],
   ["out/virtual_run/", "결과_q14-bge.csv, 결과_사내_q14-bge.csv, 결과_빈손_q14.csv, 결과_빈손_사내_q14.csv, api_cache.sqlite"]],
  [0.42, 0.58])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="진행 보고 — 사내 기준 추가와 홀드아웃 동결")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
