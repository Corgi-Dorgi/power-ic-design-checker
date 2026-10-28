"""진행 보고서 PDF: 로컬 모델 바로잡기 → 완전 로컬 → 평가셋 확대 → 피드백 반영 → 반복 측정 (2026-10-27 ~ 28, 데스크탑)
사용: python build_feedback_report_pdf.py <출력 PDF>
  숫자는 out/virtual_run의 결과_q14-oa.csv, 결과_q14-bge*.csv, 결과_빈손_q14.csv와 실행 출력에서 옮겨 적음
  (로컬모델_진행상황 문서의 다음 편)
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
# 4분류 색: 정답 / 안전한 포기 / 보수적 오답 / 위험한 오답
OC = [colors.HexColor("#3f6fb5"), colors.HexColor("#c4c4c4"), colors.HexColor("#e0b44c"), colors.HexColor("#c0392b")]
OUTCOMES = ["정답", "안전한 포기", "보수적 오답", "위험한 오답"]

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
    """4분류 누적 막대 (가로). items = [(이름, [정답, 안전한 포기, 보수적, 위험])]"""
    row_h, label_w = 19, 150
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
            if w > 16:
                d.add(String(x + w / 2, y + 5, str(v), fontName="Malgun", fontSize=7,
                             fillColor=colors.white if c in (OC[0], OC[3]) else INK, textAnchor="middle"))
            x += w
    lx = label_w
    for name, c in zip(OUTCOMES, OC):   # 범례
        d.add(Rect(lx, 2, 8, 8, fillColor=c, strokeColor=None))
        d.add(String(lx + 11, 3, name, fontName="Malgun", fontSize=7.4, fillColor=INK))
        lx += 80
    story.append(d)
    story.append(Spacer(1, 4))


def step(no, head, problem, did, result):
    """단계 하나: 문제 / 한 일 / 결과"""
    rows = [["문제", problem], ["한 일", did], ["결과", result]]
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


# 개발 293문항, 완전 로컬(qwen2.5:14b + bge-m3): (공개 원본, 가상 값변경, 가상 값삭제, [정답, 안전한 포기, 보수적, 위험])
RES = {"빈손": ("23/87", "56/166", "4/40", [83, 4, 52, 154]),
       "lim": ("66/87", "131/166", "27/40", [224, 48, 7, 14]),
       "vtg": ("60/87", "128/166", "33/40", [221, 57, 7, 8]),
       "abs": ("60/87", "128/166", "37/40", [225, 57, 7, 4]),
       "vu": ("57/87", "118/166", "31/40", [206, 57, 16, 14]),
       "vu2": ("56/87", "123/166", "34/40", [213, 61, 10, 9])}
# abs 반복 측정: 원래 + --rep 1..3 (temperature 0)
REPS = {"원래": ("60/87", "128/166", "37/40", [225, 57, 7, 4]),
        "1회": ("59/87", "127/166", "35/40", [221, 55, 11, 6]),
        "2회": ("59/87", "130/166", "34/40", [223, 51, 12, 7]),
        "3회": ("59/87", "131/166", "34/40", [224, 50, 12, 7])}
N = 293

# ── 표지·요약 ─────────────────────────────────────────
P("진행 보고 — 로컬 모델 개선과 피드백 반영", title)
P("2026-10-27 ~ 28 데스크탑(RTX 3060) 작업 정리. '로컬모델_진행상황' 문서의 다음 편. 로컬 모델(qwen2.5:14b)의 형식 오류를 "
  "바로잡고, 검색까지 로컬(bge-m3)로 바꾼 뒤, 받은 피드백 다섯 가지(평가 지표, 값삭제 문항, 빈손 기준선, {값, 단위} "
  "추출, 반복 측정)를 반영함. 비용은 모두 0(로컬 실행).")

P("한눈에 보기", h1)
B(["<b>최종 후보: 완전 로컬 abs 구성</b>(qwen2.5:14b + bge-m3, 외부 접속 없음). 개발 293문항에서 4회 반복 측정 "
   "<b>정답 평균 223.2(76%), 범위 221~225</b>. 위험한 오답 평균 6.0이고, 4회 모두 <b>틀렸는데 '적합'이라고 한 경우는 0</b>",
   "<b>같은 모델의 빈손(검색 없음)은 정답 83(28%), 위험한 오답 154(53%)</b>. 값이 지워진 40문항 중 36개에서 값을 "
   "지어내 판정함 → RAG + 코드 판정의 효과가 분명함",
   "<b>평가셋 확대</b>: 새 공개 부품 6개의 가상 부품과 두 번째 값삭제 사본을 만들어 문항 222 → 366(개발 293 / "
   "홀드아웃 73), 값삭제 24 → 50. 기존 문항의 개발/홀드아웃 분할은 그대로 둠(홀드아웃 오염 방지)",
   "<b>{값, 단위} 추출은 채택하지 않음</b>: 행 재현율은 0.50 → 0.59로 올랐지만 판정 정답이 206·213으로 abs(225)보다 "
   "낮음. qwen2.5:14b가 드롭아웃 조건 칸을 비워 둔 것이 원인",
   "홀드아웃은 아직 한 번도 풀지 않음. 다음 단계에서 최종 구성으로 1회 실행"])
stacked([("빈손 (검색 없음)", RES["빈손"][3]), ("lim (어제 채택 후보)", RES["lim"][3]),
         ("abs (최종 후보)", RES["abs"][3]), ("vu ({값, 단위})", RES["vu"][3]), ("vu2 (조건 칸 평평하게)", RES["vu2"][3])], N)
P("개발 293문항, 완전 로컬(qwen2.5:14b + bge-m3), 1회 측정. 막대 안 숫자는 문항 수.", note)

# ── 1. 평가 지표 ─────────────────────────────────────
P("1. 평가 지표: 판정 4분류 (피드백 반영)", h1)
P("정답률 하나로는 '모르겠다'고 답한 것과 틀린 판정을 낸 것이 구분되지 않음. 설계 검증 도구에서는 틀린 '적합'이 가장 "
  "위험하므로 오답을 위험도로 나눔(run_virtual.py의 outcome, 결과 CSV의 결과분류 칸). 엄격한 순서는 적합 &lt; 경계 &lt; 부적합.")
T([["분류", "정의", "의미"],
   ["정답", "답 = 정답", ""],
   ["안전한 포기", "판정 불가로 답함(정답은 판정 가능)", "쓸모는 줄지만 위험하지 않음"],
   ["보수적 오답", "정답보다 엄격하게 답함(예: 경계 → 부적합)", "괜찮은 설계를 막음. 위험하지 않음"],
   ["위험한 오답", "정답보다 관대하게 답함, 또는 판정 불가여야 하는데 판정함", "나쁜 설계를 통과시키거나 근거 없이 판정"]],
  [0.16, 0.50, 0.34], center=(0,))

# ── 2. 로컬 모델 바로잡기 ────────────────────────────
P("2. 로컬 모델 바로잡기 (예전 개발 178문항, 임베딩은 OpenAI 캐시)", h1)
P("모델 효과만 보려고 검색은 gpt-4o-mini 실행과 같게 둔 상태에서, qwen2.5:14b 오답을 열어 원인별로 코드 바로잡기를 하나씩 "
  "넣고 매번 잼. 지시문은 그대로라 추가 호출 없음.")
T([["단계", "무엇을 고쳤나", "정답 / 178"],
   ["prow", "(어제까지의 채택 구성)", "79"],
   ["mv", "입력·출력 전압을 mV로 적음(1.45 V → 1450). 근거 숫자와 대조해 V로", "120"],
   ["ma", "출력 전류를 단위 없이 mA로 적음(2 A → 2000). 같은 방식으로 A로", "129"],
   ["dmv", "드롭아웃 행의 출력 전압 구간을 mV로 적음(0.6 → 600)", "133"],
   ["<b>brd</b>", "열저항 표의 보드(EVM ↔ JEDEC)를 뒤바꿔 붙임. 표에 적힌 보드 이름 순서와 RθJA 줄 순서를 짝지어 바로잡음",
    "<b>152</b>"]],
  [0.12, 0.74, 0.14], center=(0, 2), extra=[("BACKGROUND", (0, 5), (-1, 5), NEW_BG)])
P("gpt-4o-mini는 네 단계 모두 156 그대로(이 오류가 없음). brd 뒤 틀린 '적합' 0.", note)

# ── 3. 완전 로컬 ─────────────────────────────────────
P("3. 완전 로컬: 검색까지 bge-m3로 (예전 178문항)", h1)
T([["단계", "무엇", "정답 / 178", "틀린 '적합'"],
   ["brd (bge)", "임베딩만 로컬로 바꿈. 드롭아웃 표 쪽을 덜 찾음(공개 원본 상위 3쪽 적중 0.92 → 0.87)", "134", "5"],
   ["k4", "검색어당 4쪽. gpt-4o-mini에서는 버렸지만(155) 로컬에서는 +17", "151", "3"],
   ["tmp", "k4로 끌려온 응용 예시 문장('ambient temperature of 55°C')을 주변 온도 한계로 뽑음 → 표 칸에 없는 온도 값은 버림",
    "153", "3"],
   ["vio", "LP2985의 GND 핀 전류 표를 드롭아웃으로 읽음 → 근거에 없는 조건 전류의 드롭아웃 행을 버림", "153", "1"],
   ["<b>lim</b>", "전류 한계(TPS62130 4.9 A)를 출력 전류로 씀 → current limit 줄에만 있는 값은 버림", "<b>153</b>",
    "<b>0</b>"]],
  [0.13, 0.61, 0.13, 0.13], center=(0, 2, 3), extra=[("BACKGROUND", (0, 5), (-1, 5), NEW_BG)])
P("임베딩을 OpenAI로 두면 같은 단계가 152 → 142 → 144로 k4 효과가 반대. 최종은 완전 로컬이라 그 기준으로 고름.", note)

# ── 4. 평가셋 확대 ───────────────────────────────────
P("4. 평가셋 확대 (데이터 구축 마무리)", h1)
T([["항목", "전", "후", "내용"],
   ["가상 부품 사본", "15", "41", "새 공개 부품 6개 × (값변경 2 + 값삭제 1) = 18, 두 번째 값삭제 사본 8"],
   ["문항", "222", "366", "공개 원본 108, 가상 값변경 208, 가상 값삭제 50"],
   ["개발 / 홀드아웃", "178 / 44", "293 / 73", "기존 222문항은 번호·조건·분할 그대로, 새 문항만 종류 × 판정별 20%를 홀드아웃으로"],
   ["값삭제 문항", "24", "50", "지운 값: 드롭아웃 24, 열저항 14, 입력 전압 10, 주파수 2. 사본당 최대 4문항"]],
  [0.17, 0.11, 0.11, 0.61], center=(1, 2))
B(["<b>TPS62130은 제외</b>: 바꿀 수 있는 값이 1쪽 '2.5 MHz' 주파수 하나뿐(on-time·듀티 사양 없음)",
   "<b>LMR33630은 주파수를 안 바꿈</b>: 표가 MHz라 kHz 정답 행과 줄을 맞출 수 없음(SKIP)",
   "<b>두 번째 값삭제 사본</b>: LDO 7개는 드롭아웃 표 전체, TPS54331은 입력 전압. 나머지 벅 3개는 지워도 판정 불가가 되는 값이 "
   "없어 제외. 사본 번호는 6(8이면 LP2985 → HL2985로 원래 번호가 드러남)",
   "생성기 보완: 1 mV 같은 작은 정수는 기본 규칙으로 실패할 때만 소수 한 자리를 더 씀(기존 부품 결과는 같음), 입력 전압을 "
   "지울 때 시험 조건 문장('VIN = 4.5V to 28V')의 범위 값도 지움, 혼입률은 같은 조건의 행이 여럿(구형/신형 칩)일 때 모두 비교",
   "기존 가상 부품 15개는 정답이 그대로이고 PDF도 HBB692200 하나(입력 전압 지우기 보완)만 바뀜. 모든 PDF 검사 문제 0, "
   "test_synthetic 통과"])

# ── 5. 빈손 기준선 ───────────────────────────────────
P("5. 빈손 기준선: 같은 로컬 모델, 검색 없이 (피드백 반영)", h1)
P("파일럿의 빈손(B) 구성과 같은 지시문(판정 규칙 + 질문)으로 qwen2.5:14b가 직접 판정(run_virtual.py --blind). 새 호출 293개.")
T([["종류", "정답", "안전한 포기", "보수적 오답", "위험한 오답"],
   ["공개 원본", "23 / 87", "0", "18", "46"],
   ["가상 값변경", "56 / 166", "4", "34", "72"],
   ["가상 값삭제", "4 / 40", "0", "0", "<b>36</b>"],
   ["<b>합계</b>", "<b>83 / 293 (28%)</b>", "4", "52", "<b>154 (53%)</b>"]],
  [0.24, 0.22, 0.18, 0.18, 0.18], center=(1, 2, 3, 4))
P("빈손은 값이 없어도 거의 항상 판정함(안전한 포기 4). 같은 모델에 RAG + 코드 판정을 붙이면 위험한 오답이 154 → 4.", note)

# ── 6. 피드백 반영 결과 ──────────────────────────────
story.append(CondPageBreak(60 * mm))
P("6. 새 개발 문항(293개)에서 구성 비교", h1)
P("새 값삭제 사본에서 위험한 오답이 몰려 나와 원인을 보고 규칙 둘을 더함. 둘 다 특정 모델의 형식 문제가 아니라 일반 원칙.")
step("6-1", "vtg: 지운 드롭아웃 표의 빈 행에 값을 지어냄",
     "드롭아웃 표를 지운 사본(HBL765P, HB7C67 등)에서 'VDO Dropout voltage … mV' 빈 행을 보고 같은 쪽의 조건 숫자"
     "(IOUT = 500 mA의 500)를 값으로 채움. 근거 확인(gnd)은 숫자가 쪽 어딘가에 있으면 통과시켜 못 막음",
     "드롭아웃 typ·max가 근거의 표 칸(열 표시 숫자)에 없으면 행을 버림(tables.drop_untagged_dropout). 정답 드롭아웃 값이 "
     "모두 표 칸 값인지 먼저 확인함",
     "위험한 오답 14 → 8. TPS7A20 계열 9문항(공개 6, 가상 3)은 표 칸에 없는 엉뚱한 값으로 우연히 맞던 것이 안전한 포기로 "
     "바뀌어 정답 224 → 221")
step("6-2", "abs: 절대 최대 정격을 동작 범위로 씀",
     "입력 전압을 지운 HBM39630에서 절대 최대 정격 'VIN to PGND –0.3 38 V'를 입력 전압 범위로 뽑음. fix_sections는 권장 동작 "
     "조건 값이 있을 때만 바꿔서 그대로 남음",
     "범위 값(vin·vout·iout·ta·tj)이 절대 최대 정격 절에만 나오고 다른 절에는 없으면 행을 버림(tables.drop_abs_only). 줄에 "
     "파라미터 이름이 없는 경우가 많아 절 단위로 봄",
     "HBM39630 4문항이 '적합' → 판정 불가. 정답 221 → <b>225</b>, 위험한 오답 8 → <b>4</b>. 잃은 문항 없음")

T([["구성", "공개 원본", "가상 값변경", "가상 값삭제", "정답", "안전한 포기", "보수적", "위험"],
   *[[n, *RES[k][:3], *[str(x) for x in RES[k][3]]] for n, k in
     [("빈손", "빈손"), ("lim", "lim"), ("+ vtg", "vtg"), ("<b>+ abs</b>", "abs"), ("vu", "vu"), ("vu2", "vu2")]]],
  [0.14, 0.12, 0.13, 0.13, 0.1, 0.13, 0.1, 0.15], center=(1, 2, 3, 4, 5, 6, 7),
  extra=[("BACKGROUND", (0, 4), (-1, 4), NEW_BG)])
P("vu·vu2는 abs까지의 바로잡기를 모두 켠 위에서 추출 형식만 바꾼 것. 혼입률: lim 11/870, abs 11/754, vu 8/646.", note)

# ── 7. {값, 단위} ─────────────────────────────────────
P("7. {값, 단위} 추출 실험 (피드백 반영, 채택 안 함)", h1)
P("피드백: 형식 오류(mV, mA, 조건 칸)를 하나씩 패치하지 말고, 모델은 근거에 적힌 숫자와 단위를 그대로 적고 변환은 코드가 하게 "
  "할 것. 단위는 JSON 스키마의 허용 목록으로 묶고, 남는 배율 오류는 규칙 하나로.")
T([["구성", "설계", "결과"],
   ["vu", "지시문 EXTRACT_VU. 행마다 unit(허용 목록 enum), 드롭아웃 조건 칸도 {value, unit} 객체. Ollama response_format "
    "json_schema로 강제. 배율은 fix_scale 하나: 숫자가 근거에 없고 ×1000·÷1000 값은 있으면 그 값으로, 단위는 물리량이 맞게 따라감",
    "행 재현율 0.50 → <b>0.59</b>, 정답 206, 위험 14"],
   ["vu2", "드롭아웃 조건 칸을 객체 대신 숫자 칸 + 단위 칸(iout_unit, vout_unit)으로", "정답 213, 위험 9"]],
  [0.1, 0.62, 0.28], center=(0,))
B(["<b>진 이유</b>: qwen2.5:14b가 드롭아웃 행의 조건 객체(vout_min·vout_max·iout)를 대부분 null로 둠. 출력 전압 구간이 "
   "사라지면 모든 행이 질문에 해당해 가장 큰 드롭아웃 값이 골라지고, TLV755P 등에서 적합·경계가 부적합이 됨(보수적 오답 7 → 16)",
   "숫자를 그대로 받고 단위를 고르게 한 부분은 잘 작동함(행 재현율 상승). 스키마 강제도 확인함(Ollama 0.40.11)",
   "결론: 이 로컬 모델에서는 엄격한 구조가 조건 칸 추출을 해쳐 판정이 나빠짐 → abs 유지. 제안서에는 시도와 결과를 함께 기록",
   "코드(vu_schema, fix_scale, flatten_vu, nest_vu2)와 테스트는 남겨 둠. 모델을 바꾸면 다시 잴 수 있음"])

# ── 8. 반복 측정 ─────────────────────────────────────
story.append(CondPageBreak(70 * mm))
P("8. 반복 측정 (피드백 반영)", h1)
P("캐시를 끄는 대신 회차 번호를 캐시 열쇠에만 넣어(--rep N) 같은 요청도 회차마다 새로 호출하고 기록은 남김. abs 구성, "
  "temperature 0, 3회 + 원래 측정.")
T([["회차", "공개 원본", "가상 값변경", "가상 값삭제", "정답", "안전한 포기", "보수적", "위험"],
   *[[k, *v[:3], *[str(x) for x in v[3]]] for k, v in REPS.items()],
   ["<b>평균</b>", "", "", "", "<b>223.2</b>", "53.2", "10.5", "<b>6.0</b>"]],
  [0.12, 0.12, 0.13, 0.13, 0.1, 0.14, 0.11, 0.15], center=(1, 2, 3, 4, 5, 6, 7))
B(["<b>temperature 0이어도 결과가 조금씩 다름</b>(로컬 GPU 계산이 매번 같지 않음). 정답 범위 221~225(±2)",
   "293문항 중 <b>20개만</b> 회차마다 판정이 바뀜: TPS736 7, TPS7A20 7, TPS7A16 3, LP2985 2, LP5907 1(드롭아웃 표가 어지러운 "
   "부품). 4회 모두 정답 217",
   "위험한 오답(한 번이라도) 7문항은 모두 '판정 불가여야 하는데 부적합'. 4회 모두 나온 것은 TPS54202·HL5967·HL7366 각 1. "
   "<b>틀린 '적합'은 4회 모두 0</b>",
   "3회째에 한 요청이 출력 약 85k 토큰을 쏟아냄(반복 생성). Ollama는 요청을 하나씩 처리해서 동시에 보낸 나머지가 10분 대기 "
   "한도를 넘겨 실행이 두 번 멈춤 → 로컬 클라이언트 대기 한도를 1시간으로(캐시 열쇠는 그대로)"])

# ── 9. 혼입 ──────────────────────────────────────────
story.append(CondPageBreak(40 * mm))   # 제목과 첫 줄만 쪽 끝에 남지 않게
P("9. 혼입률이 0이 아닌 이유 (abs 11/754)", h1)
B(["가상 PDF의 드롭아웃 표는 깨끗이 지워지고 바뀐 것을 확인함",
   "TPS7A20 계열 9건 (95, 140): 95는 1쪽 특징 문장 '95 mV'(정답 행에 typ이 없어 생성기가 안 바꿈), 140은 원본 DQN max와 같은 "
   "숫자가 다른 표 칸에 있어 vtg를 통과(모델 기억일 수 있음)",
   "LP2985 계열 2건 (350, 600): GND 핀 전류 표를 드롭아웃으로 잘못 읽은 것. 350이 우연히 원래 드롭아웃 값과 같아 혼입으로 셈"])

# ── 10. 주의 ─────────────────────────────────────────
P("10. 주의할 점", h1)
B(["<b>바로잡기 규칙은 개발 문항의 오답을 보고 만듦</b>. 모두 근거와 대조하는 일반 원칙(표 칸 값만, 절대 최대 정격 제외 등)으로 "
   "만들었지만, 과적합 여부는 홀드아웃에서만 확인 가능",
   "<b>gpt-4o-mini는 새 293문항으로 아직 안 잼</b>(새 문서 임베딩·추출에 API 비용). 대역과의 비교는 예전 178문항 기준",
   "공개 원본 정답이 lim 66/87에서 vtg 뒤 60/87로 낮아짐: vtg가 TPS7A20의 우연한 정답 6개를 판정 불가로 바꾼 것(안전한 포기)",
   "반복 생성(85k 토큰) 대비로 출력 길이 상한(max_tokens)을 둘지 정해야 함. 넣으면 캐시 열쇠가 바뀌어 개발 문항을 다시 재야 함"])

# ── 11. 다음 ─────────────────────────────────────────
P("11. 다음 할 일", h1)
B(["최종 구성 확정: abs(완전 로컬). max_tokens 상한 여부 결정",
   "<b>홀드아웃 73문항 1회 실행</b>(사용자 확인 뒤). 4분류와 반복 측정 범위로 보고",
   "사내 설계 기준서 초안과 사내 기준 문항, 제안서 반영(빈손 대비 효과, 4분류, {값, 단위} 실험, 반복 측정)"])

# ── 12. 파일 ─────────────────────────────────────────
P("12. 파일", h1)
T([["파일", "바뀐 것"],
   ["판정파일럿/tables.py", "fix_milliamps, fix_dropout_vout, fix_boards, drop_untagged_temps, ground_dropout_current, "
    "drop_current_limit, drop_untagged_dropout, drop_abs_only, vu_schema, fix_scale, flatten_vu, nest_vu2"],
   ["판정파일럿/prompts.py", "EXTRACT_VU, EXTRACT_VU2 (기존 문장은 그대로라 캐시 유지)"],
   ["판정파일럿/llm_cache.py", "chat(rep=…): 회차를 캐시 열쇠에만 넣음"],
   ["src/run_virtual.py", "단계 ma·dmv·brd·tmp·vio·lim·vtg·abs·vu·vu2, 결과분류, --blind, --rep, --temp, 로컬 대기 한도 1시간"],
   ["src/virtual_parts.py", "새 부품 6개, DELETE2, SKIP, 작은 정수 소수 자리, 입력 전압 범위 문장"],
   ["src/make_questions.py, leakage.py", "이전 분할 유지, 값삭제 사본당 최대 4문항 / 같은 조건 여러 행 비교"],
   ["out/virtual_run/", "결과_q14-bge.csv(abs·vu·vu2), 결과_q14-bge_r1~r3.csv(반복), 결과_빈손_q14.csv, api_cache.sqlite"]],
  [0.3, 0.7])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="진행 보고 — 로컬 모델 개선과 피드백 반영")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
