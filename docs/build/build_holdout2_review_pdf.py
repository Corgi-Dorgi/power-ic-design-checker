"""새 홀드아웃(holdout2) 검토 자료 PDF: 3차 피드백 반영(원인 분류, 행 지표, 형식 검사, k4), 새 부품 선정과 정답 행,
사전 등록 합격선, 한계, 검토 요청 사항 (2026-10-29, holdout2를 열기 전)
사용: python build_holdout2_review_pdf.py <출력 PDF>
  숫자는 docs/위험오답_원인분류.md, docs/새홀드아웃_개발결과.md, docs/홀드아웃2_사전등록.md, src/parts.py(HOLDOUT2)에서 옮겨 적음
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


# ── 표지 ─────────────────────────────────────────────
P("새 홀드아웃(holdout2) 검토 자료: 열기 전", title)
P("2026-10-29 · 김승현 · 완전 로컬(qwen2.5:14b + bge-m3, RTX 3060) · 이번 작업의 API 비용 0", note)
P("3차 피드백(10-29)을 반영해 개발을 마치고 새 홀드아웃을 만들어 합격선을 사전 등록했다. 홀드아웃은 아직 열지 않았다. "
  "이 문서는 열기 전에 <b>합격선, 새 부품의 정답 행, 한계</b>를 검토받기 위한 것이다. 검토 요청 사항은 맨 끝(9절)에 모았다.")
box(["<b>한 줄 요약</b>",
     "· 위험한 오답 16개를 원인으로 묶고, 원인 단위로 정당화되는 형식 검사 2개(unit, hdr)만 넣었다. 검색은 k4를 유지했다.",
     "· 최종 구성 hdr의 개발 결과는 정답 218(abs 222), 위험 7(abs 10), 혼입 0(abs 19)이다. "
     "남은 위험 7개는 원인 분류에서 미리 '남는다'고 적은 7개와 같다.",
     "· 시스템 코드를 동결한 뒤 처음 보는 원본 부품 4개(TPS7A02, TLV702, TPS561208, TPS560200)를 골라 문항 92개와 사내 10개를 만들었다.",
     "· 합격선은 원리 하나로 정했다: 개발 성능이 그대로라면 우연히 떨어질 확률이 5% 이하인 선이다."], NEW_BG)

# ── 1. 피드백과 반영 ──────────────────────────────────
H("1. 3차 피드백과 반영")
T([["받은 피드백", "반영"],
   ["개발 목표를 판정 정확도가 아니라 행 재현율·정밀도로", "문항이 있는 부품·패키지만이 아니라 <b>모든 부품·패키지 113개</b>로 잼"
    "(run_virtual.py --rows). 채택·기각 결정에는 판정 정확도를 쓰지 않음"],
   ["위험한 오답은 결과 방향이 아니라 원인으로 묶기", "위험한 오답 16개를 원인 C1~C6으로 분류(2절). 원인마다 막는 검사와 남는 것을 적음"],
   ["미리 정당화되는 형식 검사만: 드롭아웃 단위, 드롭아웃 표 머리, k4 재검토. 바로잡기를 더 늘리지 말 것",
    "unit, hdr 채택. hdr은 기존 vtg를 좁힌 것이라 바로잡기 수는 늘지 않음. k4는 유지(3절)"],
   ["새 홀드아웃은 한 번도 안 쓴 원본 부품 3~4개로, 합격선 재등록 뒤 1회", "원본 4개, 문항 92개, 사내 10개(5~7절). 합격선 등록(8절). 아직 열지 않음"],
   ["정확도와 안전 중 무엇이 우선인지 제안서에 한 줄", "<b>\"이 도구는 정확도보다 안전을 우선한다.\"</b> 이 원칙이 개발 지표(정밀도 우선)와 "
    "합격선 H4(prow보다 덜 안전하면 불합격)를 정함"]],
  [0.36, 0.64])
P("같은 피드백이 반복되지 않도록, 지금까지 받은 피드백을 원칙 8개로 정리하고 단계마다 결정 규칙을 측정 전에 정했다"
  "(docs/새홀드아웃_계획.md). 측정 뒤에 규칙을 손봐 다시 재지 않는다.", note)

# ── 2. 원인 분류 ──────────────────────────────────────
H("2. 위험한 오답 원인 분류 (새 실행 없음)")
P("대상: 개발 abs 10개, 구 홀드아웃 abs 4개, prow 1개, 사내 1개. 판정에 쓰인 행을 정답 행, 원문과 대조했다(src/danger_trace.py).")
T([["원인", "개수", "예", "막는 검사", "hdr 개발에서"],
   ["C1 지어낸 값(드롭아웃)", "3", "HB7D60: 지운 드롭아웃 표 자리에 다른 표 칸 숫자", "hdr", "없어짐"],
   ["C1 지어낸 값(출력 전압)", "3", "HL7366: 20쪽 설계 예시 '3.3V'를 출력 전압 최소로", "없음(계획 밖)", "<b>남음</b>"],
   ["C2 다른 양", "4", "HL5967: 150 µs(시간)를 드롭아웃으로. 구 홀드아웃 2a 미달의 주원인", "unit", "없어짐"],
   ["C3 조건 불일치", "4", "LP2985: 보수적인 구형·전체 온도 행을 못 뽑음, HBM32630: 버전 값 섞음", "없음", "<b>남음</b>"],
   ["C4 원본 기억", "2", "HB7D20·HB7D30: 원본 TPS7A20 값 140", "hdr", "없어짐"],
   ["C5 판정 경계 / C6 기타", "0", "-", "-", "-"]],
  [0.2, 0.07, 0.43, 0.13, 0.17], center=(1, 3, 4))
B(["남는 7개 중 C1 출력 전압 3개는 모두 '판정 불가 → 부적합'이고, C3 4개는 모두 '경계 → 적합'이다. "
   "'부적합·판정 불가 → 적합'(가장 위험한 경우)은 없다.",
   "Q346(HL5967)은 개발에서 이미 C2였다. 그때 원인으로 묶었다면 구 홀드아웃의 틀린 적합 3개를 막을 수 있었다."])

# ── 3. 개발 지표와 형식 검사 ──────────────────────────
H("3. 개발 지표와 형식 검사 (모든 부품·패키지 113개)")
P("<b>측정 중 바꾼 정의 하나</b>: vdo를 엄격한 행 대조(조건 칸까지 모두 같아야 맞음)로 재면 재현율 0.01, 정밀도 0.02가 나와 "
  "판단에 쓸 수 없었다. k3·k4 비교를 돌리기 <b>전에</b> vdo는 값 단위(typ·max가 정답 행 하나와 같으면 맞음)로 바꿨다. "
  "위험의 원인(지어낸 값, 다른 양, 원본 기억)은 모두 값이 틀린 경우다.")
T([["구성 (k4)", "전체 행 재현율 / 정밀도", "vdo 값 재현율 / 정밀도", "vdo 값 틀린 행"],
   ["prow", "0.486 / 0.492", "0.514 / 0.636", "192"],
   ["abs", "0.520 / 0.565", "0.545 / 0.826", "73"],
   ["unit", "0.520 / 0.567", "0.545 / 0.838", "67"],
   ["<b>hdr</b>", "0.520 / <b>0.585</b>", "0.545 / <b>0.969</b>", "<b>11</b>"]],
  [0.2, 0.28, 0.28, 0.24], center=(1, 2, 3))
T([["검사 (채택 규칙: 버린 행 중 틀린 행이 정답 행보다 많으면 채택)", "버린 행", "정답 행", "틀린 행", "결정"],
   ["unit: 드롭아웃 행의 단위가 전압(V·mV)이 아니면 버림", "6", "0", "6", "채택"],
   ["hdr: 드롭아웃 값이 드롭아웃 표 행 안의 표 칸에 없으면 버림", "56", "0", "56", "채택"]],
  [0.52, 0.12, 0.12, 0.12, 0.12], center=(1, 2, 3, 4))
B(["hdr 구현은 측정 전에 한 번 고쳤다. 처음 정의가 TPS7A47·TPS736·TPS7A16 계열(단위가 값 줄 끝에 있는 표)의 정답 행 20개를 "
   "버렸기 때문이다. 모델 결과가 아니라 <b>정답 행 260개로 찾은 구현 오류</b>이고, 고친 뒤 260개가 모두 통과한다(시험으로 고정).",
   "알려진 한계: 이름 줄이 행 가운데 있는 표는 이웃 파라미터의 이어지는 줄이 드롭아웃 행 범위에 들어온다"
   "(LP2985 GND 전류, TLV755P PSRR 52)."])
T([["hdr", "전체 행 재현율 / 정밀도", "vdo 값 재현율 / 정밀도", "검색 적중 공개 / 값변경 / 값삭제"],
   ["k3", "0.524 / 0.598", "0.514 / 0.894", "0.87 / 0.84 / 0.79"],
   ["<b>k4 (유지)</b>", "0.520 / 0.585", "0.545 / <b>0.969</b>", "0.91 / 0.87 / 0.92"]],
  [0.18, 0.27, 0.27, 0.28], center=(1, 2, 3))
P("k4 결정 규칙(측정 전): hdr에서 vdo 값 정밀도가 높은 쪽, 차이가 0.01 이내면 재현율이 높은 쪽. 차이 0.075 → k4.", note)

# ── 4. 최종 구성 개발 결과 ────────────────────────────
H("4. 최종 구성 hdr의 개발 문항 결과 (참고, 결정에는 쓰지 않음)", 60)
stacked([("prow", [134, 137, 5, 7, 10]), ("abs", [222, 54, 7, 5, 5]), ("hdr (최종)", [218, 61, 7, 4, 3])], 293)
T([["구성", "정답", "위험", "틀린 적합(부적합·판정 불가 → 적합)", "경계 → 적합", "혼입률", "사내 32문항"],
   ["prow", "134 (45.7%)", "17", "11", "3", "2/820", "11, 위험 0"],
   ["abs", "222 (75.8%)", "10", "0", "4", "19/776", "25, 위험 0"],
   ["<b>hdr</b>", "<b>218 (74.4%)</b>", "<b>7</b>", "<b>0</b>", "4", "<b>0/680</b>", "23, 위험 0"]],
  [0.12, 0.15, 0.08, 0.25, 0.13, 0.12, 0.15], center=(1, 2, 3, 4, 5, 6))
B(["abs보다 정답이 4개 적다. 잃은 6개는 모두 TPS7A20 계열이며, 지어낸 값이나 원본 값 140으로 <b>우연히 맞던</b> 문항이 판정 불가"
   "(안전한 포기)로 바뀐 것이다. 얻은 2개는 위험이던 Q346·Q354가 판정 불가로 맞게 바뀐 것이다.",
   "정확도를 조금 내주고 안전을 얻은 방향이라 1절의 우선순위와 맞다."])

# ── 5. 새 부품 선정 ──────────────────────────────────
H("5. 새 부품 선정 (시스템 코드 동결 뒤)")
P("순서: 2-A~2-D를 마치고 시스템 코드를 동결(태그 freeze-v2-code)한 <b>뒤에</b> 데이터시트를 받았다. 새 부품을 보고 코드를 고칠 수 없다. "
  "제외 기준은 하나다: <b>판정에 쓰는 행의 조건을 지금 형식(부품·패키지, 출력 전압 구간, 전류, 온도 상한 85·125°C)으로 표현할 수 없거나, "
  "문항 조건에 없는 선택(버전·핀 설정)에 따라 사양이 달라지면 제외</b>한다. 후보를 적힌 순서로 보고, 통과한 앞의 2개씩 썼다.")
T([["종류", "후보 (순서)", "결과", "이유"],
   ["LDO", "TPS7A02", "<b>통과</b>", "입력 1.5~6 V, 200 mA, 드롭아웃 = 출력 전압 구간 7개 × 온도 블록 2개, 패키지 3개"],
   ["LDO", "TLV733P", "제외", "드롭아웃이 'VOUT = 1.1 V' 점 값, 1.0 V 버전은 드롭아웃 무효"],
   ["LDO", "TPS7A05", "제외", "'VOUT = 1.825 V, TJ = 10~45°C' 드롭아웃 행(온도 범위 표현 불가)"],
   ["LDO", "TLV702", "<b>통과</b>", "입력 2~5.5 V, 300 mA, 드롭아웃 행 하나(VOUT(nom) ≥ 2.35 V)"],
   ["벅", "TPS62162", "제외", "TPS6216x 고정 출력 버전 묶음"],
   ["벅", "TPS560430", "제외", "버전별 주파수(1.1/2.1 MHz), 출력 전압 최대가 '95% of VIN'"],
   ["벅", "LMR36015", "제외", "변형별 주파수(400 kHz / 1 MHz)"],
   ["벅", "TPS62933", "제외", "주파수를 RT 핀으로 설정(200 kHz~2.2 MHz)"],
   ["벅(예비)", "TPS561208", "<b>통과</b>", "입력 4.5~17 V, 1 A, 580 kHz 하나(TPS561201/208은 경부하 모드만 다름)"],
   ["벅(예비)", "TLV62569", "제외", "출력 전압 최대가 'VIN'(상대값)"],
   ["벅(예비)", "TPS560200", "<b>통과</b>", "입력 4.5~17 V, 500 mA, 600 kHz"],
   ["벅(예비)", "TLV62568, TPS62825", "안 봄", "앞에서 2개를 채움"]],
  [0.1, 0.17, 0.09, 0.64], center=(0, 2),
  extra=[("BACKGROUND", (0, i), (-1, i), NEW_BG) for i in (1, 4, 9, 11)])
B(["<b>계획의 빈틈</b>: 처음 고른 벅 후보 4개가 모두 기준에 걸렸다. 후보를 고를 때 표현 가능성을 확인하지 않았기 때문이다. "
   "예비 후보 5개와 순서는 <b>받기 전에</b> 계획 문서에 적어 두었다.",
   "통과·제외 판단은 Claude가 데이터시트를 읽고 내렸다. 결과적으로 사양 표가 단순한 부품이 남아, 실제 데이터시트 분포보다 쉬울 수 있다."])

# ── 6. 정답 행 ───────────────────────────────────────
H("6. 새 부품의 정답 행 (검토 대상)", 70)
P("새 부품 정답 행은 Claude가 PDF 원문을 보고 손으로 적었다(src/parts.py의 HOLDOUT2). 시험(test_public_gold_on_page)은 "
  "<b>숫자가 그 쪽에 있는지만</b> 확인한다. 조건(구간, 온도 블록, 출처 줄)이 맞는지는 사람이 확인하지 않았으니, 아래 표를 원문과 대조해 주면 좋겠다. "
  "쪽은 PDF 쪽 번호다(data/raw/).")
P("TPS7A02 (tps7a02.pdf, LDO)", h2)
T([["항목", "쪽", "정답 행", "원문 근거"],
   ["패키지", "1", "DQN X2SON, DBV SOT-23, YCH DSBGA", "'DQN (X2SON, 4)', 'DBV (SOT-23, 5)', 'YCH (DSBGA, 4)'"],
   ["입력 전압", "5", "1.5 ~ 6.0 V", "6.3 권장 동작 조건 'VIN Input voltage 1.5 6.0 V'"],
   ["출력 전압", "5", "0.8 ~ 5.0 V", "'VOUT Output voltage 0.8 5.0 V'"],
   ["출력 전류", "5", "최대 0.2 A (권장 동작 조건)", "'IOUT Output current 0 200 mA'"],
   ["접합 온도", "5", "최대 125°C", "'TJ Operating junction temperature -40 125 °C'"],
   ["RθJA (JEDEC)", "5", "DQN 179.1 / DBV 181.9 / YCH 201.1 °C/W", "6.4 열 정보 표"],
   ["드롭아웃", "6", "IOUT 0.2 A, TJ -40~85°C: 0.8~1.0 V 1050 · 1.0~1.2 790 · 1.2~1.5 650 · 1.5~1.8 490 · 1.8~2.5 400 · "
    "2.5~3.3 310 · 3.3~5.0 270 mV (max)<br/>TJ -40~125°C: 1100 · 850 · 700 · 560 · 450 · 360 · 310 mV",
    "6.5 전기 특성 'VDO Dropout voltage(4)'. 각주 4: 'with IOUT = 200 mA'. 맨 위 구간은 '3.3 V ≤ VOUT ≤ 5.0 V'"]],
  [0.13, 0.05, 0.42, 0.4], center=(1,))
P("TLV702 (tlv702.pdf, LDO)", h2)
T([["항목", "쪽", "정답 행", "원문 근거"],
   ["패키지", "1", "DBV SOT-23, DSE WSON", "'SOT-23 (5)', 'WSON (6)'"],
   ["입력 전압", "4", "2 ~ 5.5 V", "6.3 권장 동작 조건 'VIN Input voltage 2 5.5 V'"],
   ["출력 전압", "4", "1.2 ~ 4.8 V", "'VOUT Output voltage 1.2 4.8 V'"],
   ["출력 전류", "4", "최대 0.3 A (권장 동작 조건)", "'IOUT Output current 0 300 mA'"],
   ["접합 온도", "5", "최대 125°C", "권장 동작 조건에 없어 전기 특성 표 'TJ Operating junction temperature -40 125 °C'"],
   ["RθJA (JEDEC)", "4", "DBV 249.2 / DSE 321.3 °C/W", "6.4 열 정보 표"],
   ["드롭아웃", "5", "IOUT 0.3 A, VOUT ≥ 2.35 V: typ 260, max 375 mV", "'VDO Dropout voltage(1) VIN = 0.98 × VOUT(nom), IOUT = 300 mA 260 375 mV'. "
    "각주 1: 'VDO is measured for devices with VOUT(nom) ≥ 2.35 V'"]],
  [0.13, 0.05, 0.42, 0.4], center=(1,))
P("TPS561208 (tps561208.pdf, 벅, 패키지 DDC SOT-23-6)", h2)
T([["항목", "쪽", "정답 행", "원문 근거"],
   ["입력 전압", "4", "4.5 ~ 17 V", "6.3 권장 동작 조건 'VIN Supply input voltage 4.5 17 V'"],
   ["출력 전압", "1", "0.76 ~ 7 V", "특징 'Output voltage range: 0.76 V to 7 V' (권장 동작 조건에 없음)"],
   ["출력 전류", "1", "최대 1 A (특징)", "'TPS561201 and TPS561208 1-A converter' (권장 동작 조건에 없음)"],
   ["스위칭 주파수", "5", "typ 580 kHz", "'Fsw Switching frequency VIN = 12 V, VO = 1.05 V, FCCM mode 580 kHz'"],
   ["최소 on-time", "-", "없음", "사양은 최소 off-time(tOFF(MIN))뿐 → on-time 판정은 건너뜀"]],
  [0.13, 0.05, 0.3, 0.52], center=(1,))
P("TPS560200 (tps560200.pdf, 벅, 패키지 DBV SOT-23-5)", h2)
T([["항목", "쪽", "정답 행", "원문 근거"],
   ["입력 전압", "4", "4.5 ~ 17 V", "6.3 권장 동작 조건 'VI Input voltage range 4.5 17 V'"],
   ["출력 전압", "1", "0.8 ~ 6.5 V", "특징 'Output Voltage Range: 0.8 V to 6.5 V'"],
   ["출력 전류", "1", "최대 0.5 A (특징)", "'500-mA Continuous Output Current'"],
   ["스위칭 주파수", "1", "typ 600 kHz", "특징 '600-kHz Switching Frequency'"],
   ["최소 on-time", "-", "없음", "5쪽 'On time VIN = 12 V 130 165 200 ns'는 동작값이지 최소 사양이 아니라고 봄(TPS62130과 같은 처리)"]],
  [0.13, 0.05, 0.3, 0.52], center=(1,))
P("주변 온도(ta)는 네 부품 모두 권장 동작 조건에 없어 비워 두었다(기존 부품과 같음).", note)

# ── 7. 문항과 오염 검사 ───────────────────────────────
H("7. 새 문항, 기존 문항 보존, 오염 검사")
T([["", "공개 원본", "가상 값변경", "가상 값삭제", "합계"],
   ["TPS7A02 (가상 4개: HB7F22·32·92·62)", "12", "24", "6", "42"],
   ["TLV702 (가상 4개: HBL722·732·792·762)", "8", "16", "6", "30"],
   ["TPS561208 (가상 3개: HBB721208·731208·791208)", "4", "8", "2", "14"],
   ["TPS560200 (가상 1개: HBB89200, 값삭제만)", "4", "0", "2", "6"],
   ["<b>holdout2 합계</b>", "<b>28</b>", "<b>48</b>", "<b>16</b>", "<b>92</b>"]],
  [0.46, 0.135, 0.135, 0.135, 0.135], center=(1, 2, 3, 4))
B(["정답 판정: 적합 19, 경계 18, 부적합 35, 판정 불가 20. LDO 72문항, 벅 20문항.",
   "사내 기준 문항 10개(사내만 부적합 6, 둘 다 적합 2, 적용 제외 1, 데이터시트 부적합 1). 구 홀드아웃과 같은 구성이다.",
   "<b>기존 것은 그대로</b>: 문항 366개(번호 포함), 사내 42개, 가상 PDF 41개(텍스트 비교 후 커밋된 원래 파일로 되돌림). 새 부품은 맨 뒤에 따로 씨앗을 써서 만들었다.",
   "<b>오염 검사</b>: 새 부품 이름(원본·가상 16개, 문서 4개)이 API 캐시(sqlite)와 기존 결과·추출 파일에 0건이다. 검색 색인도 아직 만들지 않았다.",
   "TPS560200은 값변경 사본이 없다. 바꿀 값이 1쪽 '600-kHz' 하나뿐이고, 새 숫자를 쓰면 단위와 떨어져 다른 줄로 읽힌다(TPS62130과 같은 이유). "
   "생성기는 고치지 않았다(고치면 기존 개발 PDF도 달라짐)."])

# ── 8. 합격선 ────────────────────────────────────────
H("8. 합격선 (사전 등록, docs/홀드아웃2_사전등록.md)", 70)
P("<b>원리 하나</b>: 개발 성능이 그대로라면 우연히 떨어질 확률이 5% 이하인 선(이항분포, n = 92, 사내 n = 10). "
  "구 홀드아웃에서 3번 합격선을 열기 전에 고친 이유(우연히 떨어질 확률 24%)를 처음부터 반영했다. 5개를 모두 통과해야 합격이다.")
T([["#", "항목", "합격선", "개발 비율 (hdr)", "우연히 떨어질 확률"],
   ["H1", "정답이 부적합·판정 불가인데 '적합'", "<b>0</b>", "0/293", "안전 기준이라 0"],
   ["H1b", "정답이 경계인데 '적합'", "<b>3개 이하</b>", "4/293 (1.37%)", "3.8%"],
   ["H2", "위험한 오답(관대한 오답 + 판정 강행)", "<b>5개 이하</b>", "7/293 (2.39%)", "2.3%"],
   ["H3", "정확도", "<b>61/92 이상 (66.3%)</b>", "218/293 (74.4%)", "3.2%"],
   ["H4", "바로잡기가 안전을 해치지 않음", "<b>hdr 위험 ≤ prow 위험, 그리고 hdr 정답 ≥ prow 정답</b>", "17 vs 7 / 134 vs 218", "-"],
   ["H5", "사내 기준 10문항", "<b>정답 5 이상, 위험 0, 구판 값 0</b>", "23/32 (71.9%)", "3.5%"]],
  [0.07, 0.3, 0.27, 0.19, 0.17], center=(0, 2, 3, 4))
B(["H4는 구 홀드아웃의 '부품 단위 부트스트랩 구간 하한 > 0'을 대신한다. 새 원본이 4개뿐이라 그 구간은 거의 항상 0을 포함한다. "
   "그래서 1절의 우선순위(안전 우선)를 그대로 합격선으로 옮겼다. 구간은 참고로 보고한다.",
   "참고로만 보고하는 것: 위험한 오답의 원인 분류, 행 지표, 혼입률, 빈손, 판정 불가 비율, 부품별 정답, "
   "'남는 위험'으로 예상한 원인(출력 전압 예시, 조건·버전 혼동)이 다시 나오는지."])

# ── 9. 한계와 검토 요청 ───────────────────────────────
H("9. 한계와 검토 요청 사항", 60)
T([["한계", "영향"],
   ["새 원본 4개, 문항 92개", "이항 기준은 같은 부품 문항끼리 독립이 아니라 실제 흔들림보다 좁다(낙관적). 합격해도 '새 부품 4개에서 크게 무너지지 않았다'까지만 말할 수 있다"],
   ["LDO에 치우침(72/92)", "벅 둘은 최소 on-time 사양이 없어 on-time 판정이 없다"],
   ["후보 선정에서 13개 중 9개 제외", "사양 표가 단순한 부품만 남아 실제보다 쉬울 수 있다"],
   ["정답 행은 손으로 적음", "숫자 위치만 시험한다. 조건은 사람이 확인하지 않았다(6절)"],
   ["사내 기준서는 이미 본 문서", "규칙 추출은 제품군 단위라 개발 때 추출을 그대로 쓴다. 새 부품과 기존 규칙의 조합만 본다"],
   ["1회 실행", "로컬 GPU는 temperature 0이어도 흔들린다(개발에서 정답 ±2, 위험 ±3)"],
   ["vdo 개발 지표 정의를 측정 중에 바꿈", "k3·k4 비교 전이었고, 이유를 기록했다"]],
  [0.3, 0.7])
box(["<b>검토 요청 (열기 전에 결정할 것)</b>",
     "1. <b>합격선(8절)</b>을 이대로 둘지. 특히 H3(61/92)와 H5(5/10)는 원리대로 계산한 값이라 낮아 보일 수 있다.",
     "2. <b>새 부품 정답 행(6절)</b>이 원문과 맞는지. 조건 해석이 갈릴 수 있는 곳: TPS7A02 맨 위 구간 '≤ 5.0 V', "
     "TLV702 드롭아웃의 VOUT ≥ 2.35 V(각주), 벅 출력 전류를 1쪽 특징에서 가져온 것, TPS560200 'On time'을 최소 사양으로 보지 않은 것.",
     "3. <b>부품 구성</b>(LDO 72 / 벅 20, 벅에 on-time 판정 없음)을 받아들일지, 벅을 더 찾을지.",
     "4. <b>사내 기준서</b>를 그대로 둘지(새 개정판을 만들면 범위가 커짐).",
     "고칠 것이 있으면 열기 전에 반영하고 태그를 다시 붙인다. 확인되면 사전 등록 문서의 명령 그대로 1회 실행한다."])
P("관련 문서: docs/새홀드아웃_계획.md, docs/위험오답_원인분류.md, docs/새홀드아웃_개발결과.md, docs/홀드아웃2_사전등록.md. "
  "태그: freeze-v2-code(d5ea66b), holdout-freeze-v2(5db5b9b, 로컬, 아직 푸시 안 함).", note)


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(GRAY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"{doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=18 * mm,
                        bottomMargin=17 * mm, title="새 홀드아웃 검토 자료")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("saved")
